#!/usr/bin/env python3
"""Turn a .COM program into a Mindset cartridge that starts without a disk.

  makecart.py build game.com -o game.bin              a cartridge ROM image
  makecart.py build game.com -o game.bin --on-exit restart
  makecart.py pack "Catch=catch.com" ode.com -o games.bin     several programs and a menu
  makecart.py info game.bin                           check a cartridge image
  makecart.py split game.bin -d eproms                low and high EPROM files
  makecart.py join game_lo.bin game_hi.bin -o game.bin

There is no DOS on a cartridge. The image carries a small stand-in for the simple DOS calls
(keyboard, text, interrupt vectors, time, exit); build warns about calls it cannot do, such as
opening files.
"""
import argparse
import base64
import os
import struct
import zlib

from disasm import Program
from mindset import Com, ToolError, run

ROM, EXECUTABLE, MASTER, WAIT = 1, 4, 16, 32          # flag bits in the header
SIZES = {0x4000: "27C64", 0x8000: "27C128", 0x10000: "27C256"}     # two EPROMs of this type
DOS_CALLS = {0x00, 0x01, 0x02, 0x06, 0x07, 0x08, 0x09, 0x0B, 0x0C, 0x25, 0x2C, 0x30, 0x35, 0x4C}

# The program runs in RAM, where DOS would have put it: a 256-byte prefix, then the .COM at 100h.
# The loader keeps its own notes in a part of the prefix that DOS programs do not use.
SEG_BIG, SEG_SMALL, SP_SMALL = 0x0800, 0x0080, 0x6700    # with and without expansion RAM
OLD_SP, OLD_SS, OLD_DS, OLD_VECTORS, SCAN, LEAVE = 0x38, 0x3A, 0x3C, 0x3E, 0x46, 0x47

# examples/cartmenu.asm, compressed; tests assemble it to check that this is current
MENU = zlib.decompress(base64.b64decode(
    "eNqtUEtrE1EUvnfuNJP4SApK6qMkd5G2iKHmikQzTnyApS6kNi4sdaEEM9hYkpSZm9bgJqjItBH37tqIkIUrM9g0QoyOhCnt"
    "iEhx04UKWUwN1oWaVcg4+Q+exTnfefB955wO2X6qqR7j1/DKA/A8jHxcbRBV4NAbyyLrxm4FAqNfhWsAG/1VFtbOoTJnXoWh"
    "ddMHu+94dxRJf6twoLbJ2PXT0JyCxQhSoeGlkVDT8Ar76QkB0+PCUSrnO5fpRL4zSaeEuMQEvgaJ9EVwSY4gZ/tN3hFFcsN8"
    "DVoxFRhHeO8ZRFcV25ssXBqOIJu2vYW/lWB2T4nJHiyF6LPWyDKPunruwHLUDq19dnahRyMxobqZAjsLVsMxDqCB7YapgmrX"
    "eqJHgZMeroI7hUtMFJycd1dZb+1Pb/f7YGfcun6tgux7b9wsXGEKp3ycFQ6jlbOo7xic3HD73wL4+8XilsN/FzhmACR1sk0+"
    "kzaxyM+NJTePiraME/SQCYFW5ngbZZnynKKzRIjMMyxXPISUj/kGeoVqA71ZRTcHwcMGG1OZVVv35aM63au61no/775v/ZjW"
    "1KF2s+8WWmxoMdVv7CrfTRd4rJsscOrTWvtT4LzyId/05DueLBMIaRclKbMg43g6gcfSVJSCOCPhJJXxrJgbxWPybR4nkvIs"
    "mBDFhIzpjIjFe3PxtJzMpHE2naQjMk6JqYyUGwWYYAz+g/0D9sfPYg=="))
MENU_TEXT, MENU_MOST = 32, 18                       # characters in a title, programs in the list


def loader(payload, on_exit):
    """Header, loader, DOS stand-in and program. It works in either slot."""
    c = Com(origin=0)
    c.data(b"AD").w(ROM | EXECUTABLE | MASTER).w(0).w(0)        # size and flags: see finish()

    c.label("start").b(0xFC).call("ram")                        # cld; ds = program segment
    c.b(0x1E, 0x07, 0x8F, 0x06).w(OLD_DS)                       # es = ds; pop the BIOS's ds
    c.b(0x89, 0x26).w(OLD_SP).b(0x8C, 0x16).w(OLD_SS)           # and keep its stack
    c.b(0x0E, 0x1F, 0xBE).w("program").b(0xBF).w(0x100)         # copy the program to es:100h
    c.b(0xB9).w((len(payload) + 1) // 2)
    c.b(0xBA).w(0xFFFE)                                         # dx = top of its stack
    c.b(0x8C, 0xC0, 0x3D).w(SEG_BIG).b(0x74).rel("fits")        # cmp ax,SEG_BIG / je
    c.b(0xBA).w(SP_SMALL)
    if 0x100 + len(payload) > SP_SMALL - 0x200:                 # leave 512 bytes of stack
        c.b(0x0E, 0x1F, 0xBE).w("small")
        c.label("say").b(0xAC, 0x08, 0xC0, 0x74).rel("said").call("tty").b(0xEB).rel("say")
        c.label("said").b(0x31, 0xC0, 0xCD, 0x16, 0x06, 0x1F).jmp("leave")
    c.label("fits").b(0xF3, 0xA5)                               # rep movsw
    c.b(0x06, 0x1F, 0xC7, 0x06).w(0).w(0x20CD)                  # int 20h at the prefix's start
    c.b(0x31, 0xC0, 0xCD, 0x12, 0xC1, 0xE0, 0x06, 0xA3).w(2)    # end of memory, in paragraphs
    c.b(0xC7, 0x06).w(0x80).w(0x0D00).b(0xC7, 0x06).w(SCAN).w(0)    # no command line
    c.b(0x31, 0xC0, 0x8E, 0xC0, 0xFA)                           # es = 0: take over int 20h, 21h
    for i, name in enumerate(("int20", "int21")):
        at, keep = 0x80 + 4 * i, OLD_VECTORS + 4 * i
        c.b(0xB8).w(name).b(0x26, 0x87, 0x06).w(at).b(0xA3).w(keep)
        c.b(0x8C, 0xC8, 0x26, 0x87, 0x06).w(at + 2).b(0xA3).w(keep + 2)
    c.b(0x8C, 0xD8, 0x8E, 0xC0, 0x8E, 0xD0, 0x89, 0xD4, 0xFB)   # es = ss = ds, sp = dx, sti
    c.b(0x6A, 0x00, 0x50, 0x68).w(0x100)                        # a plain ret finds int 20h
    c.b(0x31, 0xC0, 0x31, 0xDB, 0x31, 0xC9, 0x31, 0xD2, 0x31, 0xF6, 0x31, 0xFF, 0xCB)

    # The program has ended: put back the vectors and the BIOS's stack.
    c.label("int20").b(0xFC, 0xFA).call("ram").b(0x31, 0xC0, 0x8E, 0xC0)
    c.b(0xBE).w(OLD_VECTORS).b(0xBF).w(0x80).b(0xB9).w(4).b(0xF3, 0xA5)
    c.label("leave").b(0xFA, 0x8E, 0x16).w(OLD_SS).b(0x8B, 0x26).w(OLD_SP).b(0xFB)
    if on_exit == "menu":
        c.b(0x80, 0x3E).w(LEAVE).b(0, 0x75, 0x07)               # cmp byte [LEAVE],0 / jne +7
    if on_exit != "next":
        c.b(0x8E, 0x1E).w(OLD_DS).jmp("start")
    if on_exit != "restart":
        # The BIOS jumped here from a near routine that had saved es si dx cx bx ax. Go back to
        # its caller, which tries the next item in Program Load Priority.
        c.b(0x89, 0xE5, 0x83, 0xC5, 0x04)                       # bp = sp + 4
        c.b(0x31, 0xC0, 0x8E, 0xC0, 0x26, 0xA1).w(0x19 * 4 + 2)  # ax = segment of int 19h
        c.b(0x8B, 0x5E, 0x08, 0x8B, 0x4E, 0x06, 0x8B, 0x56, 0x04, 0x8B, 0x76, 0x02)
        c.b(0x8E, 0x46, 0x00, 0x8D, 0x66, 0x0C)                 # es, and sp at the return address
        c.b(0x50, 0xFF, 0x76, 0x0C, 0x8E, 0x1E).w(OLD_DS)
        c.b(0xCA).w(2)                                          # retf 2

    # ds = the program segment: high up, clear of the BIOS's stack, unless RAM is only 32 KB
    c.label("ram").b(0x58, 0x1E, 0x50, 0xCD, 0x12, 0x3D).w(128)  # leaves the old ds on the stack
    c.b(0xB8).w(SEG_BIG).b(0x73, 0x03, 0xB8).w(SEG_SMALL).b(0x8E, 0xD8, 0xC3)

    c.label("tty").b(0x50, 0x53, 0xB4, 0x0E, 0xBB).w(7).b(0xCD, 0x10, 0x5B, 0x58, 0xC3)
    # Next key code. Cursor and function keys give 0 and then their scan code, as DOS does.
    c.label("key").b(0x1E, 0x53, 0x50).call("ram").b(0x31, 0xC0, 0x86, 0x06).w(SCAN)
    c.b(0x08, 0xC0, 0x75).rel("got").b(0xCD, 0x16, 0x08, 0xC0, 0x75).rel("got")
    c.b(0x88, 0x26).w(SCAN)
    c.label("got").b(0x1F, 0x5B, 0x88, 0xFC, 0x5B, 0x1F, 0xC3)  # al = code, ah and ds as before
    # Zero flag clear when a key is waiting.
    c.label("waiting").b(0x1E, 0x50).call("ram").b(0x80, 0x3E).w(SCAN).b(0, 0x75).rel("yes")
    c.b(0xB4, 0x01, 0xCD, 0x16)
    c.label("yes").b(0x1F, 0x58, 0x1F, 0xC3)

    c.label("int21").b(0xFB, 0xFC)
    for ah in sorted(DOS_CALLS):
        c.b(0x80, 0xFC, ah, 0x75, 0x03).jmp(f"dos{ah:02x}")     # cmp ah / jne +3 / jmp
    c.b(0xB8).w(1).b(0x55, 0x89, 0xE5, 0x80, 0x4E, 0x06, 0x01, 0x5D, 0xCF)  # error 1, carry set
    c.label("dos00").label("dos4c").jmp("int20")
    c.label("dos01").call("key").call("tty").b(0xCF)
    c.label("dos07").label("dos08").call("key").b(0xCF)
    c.label("dos06").b(0x80, 0xFA, 0xFF, 0x75).rel("dos02").call("waiting")
    c.b(0x75).rel("some")                                       # the answer is the zero flag
    c.b(0x55, 0x89, 0xE5, 0x80, 0x4E, 0x06, 0x40, 0x5D, 0xB0, 0x00, 0xCF)
    c.label("some").b(0x55, 0x89, 0xE5, 0x80, 0x66, 0x06, 0xBF, 0x5D).call("key").b(0xCF)
    c.label("dos02").b(0x88, 0xD0).call("tty").b(0xCF)
    c.label("dos09").b(0x56, 0x89, 0xD6)                        # text at ds:dx, up to a $
    c.label("next").b(0xAC, 0x3C, 0x24, 0x74).rel("end").call("tty").b(0xEB).rel("next")
    c.label("end").b(0x5E, 0xCF)
    c.label("dos0b").call("waiting").b(0xB0, 0x00, 0x74, 0x02, 0xB0, 0xFF, 0xCF)
    c.label("dos0c").b(0x50)                                    # empty the buffer, then call al
    c.label("flush").call("waiting").b(0x74).rel("empty").call("key").b(0xEB).rel("flush")
    c.label("empty").b(0x58, 0x88, 0xC4, 0x3C, 0x01, 0x74).rel("again")
    c.b(0x3C, 0x06, 0x72).rel("none").b(0x3C, 0x08, 0x77).rel("none")
    c.label("again").jmp("int21")
    c.label("none").b(0xCF)
    c.label("dos25").b(0x06, 0x53, 0x31, 0xDB, 0x8E, 0xC3, 0x88, 0xC3, 0xC1, 0xE3, 0x02, 0xFA)
    c.b(0x26, 0x89, 0x17, 0x26, 0x8C, 0x5F, 0x02, 0x5B, 0x07, 0xCF)
    c.label("dos35").b(0x31, 0xDB, 0x8E, 0xC3, 0x88, 0xC3, 0xC1, 0xE3, 0x02)
    c.b(0x26, 0xC4, 0x1F, 0xCF)                                 # les bx,[es:bx]
    c.label("dos2c").b(0x53, 0xB4, 0x0C, 0xCD, 0xEE)            # clock: bl sec, bh min, cl hour
    c.b(0x88, 0xCD, 0x88, 0xF9, 0x88, 0xDE, 0xB2, 0x00, 0x5B, 0xCF)
    c.label("dos30").b(0xB8).w(0x0B02).b(0x31, 0xDB, 0x31, 0xC9, 0xCF)      # version 2.11
    c.label("small").data(b"Needs the expansion unit's memory.\r\n\0")
    if len(c.code) & 1:
        c.b(0x90)
    return c.label("program").data(payload)


def finish(image, size, wait):
    """Pad to the EPROM size, fill in the header and make the 16-bit words add up to zero."""
    out = bytearray(image) + b"\xFF" * (size - len(image))
    flags, = struct.unpack_from("<H", out, 2)
    struct.pack_into("<HH", out, 2, flags | (WAIT if wait else 0), size // 4096)
    out[-2:] = bytes(2)
    struct.pack_into("<H", out, size - 2, -word_sum(out) & 0xFFFF)
    return bytes(out)


def word_sum(data):
    return sum(struct.unpack(f"<{len(data) // 2}H", data)) & 0xFFFF


def build(payload, on_exit="next", wait=False, size=0):
    """A complete cartridge image from the contents of a .COM file."""
    check(payload)
    c = loader(payload, on_exit)
    room = 0x10000 - 2                              # the last word balances the checksum
    if len(c.code) > room or len(payload) > Com.MAX:
        extra = max(len(c.code) - room, len(payload) - Com.MAX)
        raise ToolError(f"the program is {extra} bytes too big for a cartridge")
    c.MAX = 0x10000
    return fill(c.build(), wait, size)


def check(payload):
    if payload[:2] in (b"MZ", b"ZM"):
        raise ToolError("this is an .EXE program; only .COM programs fit the loader")
    if not payload:
        raise ToolError("the program is empty")


def fill(image, wait, size):
    """Use the smallest EPROMs that hold this, or the size asked for."""
    fit = [s for s in SIZES if s >= max(size, len(image) + 2)]
    if size and fit[0] != size:
        raise ToolError(f"the program needs a {fit[0] // 1024} KB cartridge")
    return finish(image, fit[0], wait)


def pack(programs, heading="", wait=False, size=0):
    """A cartridge image with a menu. programs: (title, contents of a .COM file) pairs."""
    if not 1 <= len(programs) <= MENU_MOST:
        raise ToolError(f"a cartridge menu holds 1 to {MENU_MOST} programs")

    def text(s):
        try:
            raw = s.encode("cp437")
        except UnicodeEncodeError:
            raw = b""
        if not 0 < len(raw) <= MENU_TEXT or min(raw) < 32:
            raise ToolError(f"{s!r}: a title has 1 to {MENU_TEXT} characters that a PC can show")
        return raw.ljust(MENU_TEXT + 1, b"\0")

    entry = 4 + MENU_TEXT + 1
    base = MENU[:-(2 + 1 + MENU_TEXT + 1)]              # the part that is filled in here
    length = len(MENU) + entry * len(programs)
    start = loader(bytes(length), "menu").labels["program"]
    at, table, body = start + length + (length & 1), b"", b"" if length % 2 == 0 else b"\0"
    for title, payload in programs:
        try:
            check(payload)
        except ToolError as e:
            raise ToolError(f"{title}: {e}") from None
        if len(payload) > Com.MAX:
            raise ToolError(f"{title}: the program is {len(payload) - Com.MAX} bytes too big")
        payload += b"\0" * (len(payload) & 1)
        table += struct.pack("<HH", at & 0xFFFF, len(payload) // 2) + text(title)
        body += payload
        at += len(payload)
    if at > 0x10000 - 2:                                # the last word balances the checksum
        raise ToolError(f"these programs are {at - 0x10000 + 2} bytes too big for one cartridge")
    menu = base + struct.pack("<HB", start, len(programs)) + text(heading or "Choose a program") + table
    c = loader(menu, "menu")
    c.MAX = 0x10000
    return fill(c.build() + body, wait, size)


def save_program(program, path, force, wait=False):
    """Write a ready-made program as a .com for MS-DOS or a .bin cartridge."""
    kind = os.path.splitext(path)[1].lower()
    if kind not in (".com", ".bin"):
        raise ToolError("output must end in .com for MS-DOS or .bin for a cartridge")
    if os.path.exists(path) and not force:
        raise ToolError(f"{path} exists; use --force to replace it")
    data = program if kind == ".com" else build(program, wait=wait)
    with open(path, "wb") as f:
        f.write(data)
    print(f"wrote {path} ({len(data)} bytes)")


def missing_calls(payload):
    """DOS functions the program seems to use that the stand-in lacks, and other DOS interrupts."""
    prog = Program(payload, 0x100, 0, [(0, 0x100)], "com")
    prog.trace()
    found, regs = set(), {}
    for lin in sorted(prog.code):
        n = prog.code[lin][1]
        if n.name == "int":
            ah = regs.get("ah")
            if n.imm == 0x21 and ah is not None and ah not in DOS_CALLS:
                found.add(f"INT 21h function {ah:02X}h")
            elif 0x22 <= n.imm <= 0x2F:
                found.add(f"INT {n.imm:02X}h")
        prog.learn(n, regs)
    return sorted(found)


def describe(image):
    """(lines of text, whether the BIOS would start it)"""
    if len(image) < 16 or image[:2] != b"AD":
        return ["not a cartridge program: it does not start with AD"], False
    flags, low, high = struct.unpack_from("<HBB", image, 2)
    kind = {0: "?", 1: "ROM", 2: "RAM", 3: "ROM and RAM"}[flags & 3]
    checked = (low & 0x3F) * 4096
    lines = [f"type:       {kind}{', file-structured' if flags & 0x100 else ''}",
             f"size:       {low * 4} KB" + (f" + {high * 4} KB" if high else "")
             + f" in the header, {len(image) // 1024} KB in the file",
             f"wait state: {'1' if flags & WAIT else '0'}"]
    good = bool(checked) and checked <= max(len(image), 0x10000)
    if not good:
        lines.append("checksum:   cannot be checked, the size in the header is wrong")
    else:
        # The BIOS adds up the first half only, and its 16-bit offset stays in the first 64 KB.
        half = image[:min(checked, 0x10000)]
        good = len(half) >= min(checked, 0x10000) and word_sum(half) == 0
        lines.append(f"checksum:   {'ok' if good else 'WRONG, the BIOS will say Bad Cartridge'}")
    starts = bool(flags & 1 and flags & MASTER)
    lines.append(f"starts:     {'yes' if starts else 'no, the BIOS will skip it'}")
    return lines, good and starts


def write(path, data, sources):
    for source in sources:
        if os.path.exists(path) and os.path.samefile(path, source):
            raise ToolError("choose an output file other than the input")
    with open(path, "wb") as f:
        f.write(data)
    print(f"wrote {path} ({len(data)} bytes)")


def read(path):
    with open(path, "rb") as f:
        return f.read()


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("build")
    s.add_argument("program", help="a .COM file")
    s.add_argument("-o", "--output", required=True)
    s.add_argument("--on-exit", choices=("next", "restart"), default="next",
                   help="when the program ends: start the next cartridge or disk (the default), "
                        "or start the program again")
    s.add_argument("--wait-state", action="store_true",
                   help="ask for one wait state, for slow EPROMs")
    s.add_argument("--size", type=int, choices=[n // 1024 for n in SIZES], default=0,
                   help="cartridge size in KB (default: the smallest that fits)")
    s = sub.add_parser("pack")
    s.add_argument("programs", nargs="+", metavar="[TITLE=]FILE",
                   help=f"up to {MENU_MOST} .COM files; without a title, the file's name is shown")
    s.add_argument("-o", "--output", required=True)
    s.add_argument("--heading", default="", help="the line above the menu")
    s.add_argument("--wait-state", action="store_true",
                   help="ask for one wait state, for slow EPROMs")
    s.add_argument("--size", type=int, choices=[n // 1024 for n in SIZES], default=0,
                   help="cartridge size in KB (default: the smallest that fits)")
    s = sub.add_parser("info")
    s.add_argument("image")
    s = sub.add_parser("split")
    s.add_argument("image")
    s.add_argument("-d", "--dir", default=".")
    s = sub.add_parser("join")
    s.add_argument("low")
    s.add_argument("high")
    s.add_argument("-o", "--output", required=True)
    a = p.parse_args()
    if a.cmd == "build":
        payload = read(a.program)
        image = build(payload, a.on_exit, a.wait_state, a.size * 1024)
        write(a.output, image, [a.program])
        print(f"{len(image) // 1024} KB: two {SIZES[len(image)]} EPROMs, "
              f"{len(payload)} bytes of program")
        for call in missing_calls(payload):
            print(f"warning: the program may use {call}, which needs DOS")
    elif a.cmd == "pack":
        programs, paths = [], []
        for word in a.programs:
            title, _, path = word.rpartition("=")
            title = title or os.path.splitext(os.path.basename(path))[0].capitalize()
            programs.append((title, read(path)))
            paths.append(path)
        image = pack(programs, a.heading, a.wait_state, a.size * 1024)
        write(a.output, image, paths)
        used = sum(len(payload) for _, payload in programs)
        print(f"{len(image) // 1024} KB: two {SIZES[len(image)]} EPROMs, {len(programs)} programs "
              f"with {used} bytes")
        for title, payload in programs:
            for call in missing_calls(payload):
                print(f"warning: {title} may use {call}, which needs DOS")
    elif a.cmd == "info":
        lines, good = describe(read(a.image))
        print("\n".join(lines))
        raise SystemExit(0 if good else 1)
    elif a.cmd == "split":
        image = read(a.image)
        if not describe(image)[1]:
            raise ToolError(f"{a.image} is not a working cartridge image; see: makecart.py info")
        os.makedirs(a.dir, exist_ok=True)
        name = os.path.splitext(os.path.basename(a.image))[0]
        paths = [os.path.join(a.dir, name + end) for end in ("_lo.bin", "_hi.bin")]
        for path in paths:
            if os.path.exists(path):
                raise ToolError(f"{path} exists, nothing written")
        for i, path in enumerate(paths):
            write(path, image[i::2], [a.image])
    else:
        low, high = read(a.low), read(a.high)
        if len(low) != len(high):
            raise ToolError("the two files must be the same size")
        write(a.output, bytes(b for pair in zip(low, high) for b in pair), [a.low, a.high])


if __name__ == "__main__":
    run(main)
