#!/usr/bin/env python3
"""Fix flaws in the Mindset BIOS or add a boot menu, using your own ROM dump.

  biospatch.py list boot.rom                      BIOS version, checksum and patches
  biospatch.py apply boot.rom joystick ports bootmenu -o new.rom
  biospatch.py checksum edited.rom -o new.rom     repair the checksum after your own changes
  biospatch.py split new.rom -d eproms            low (even) and high (odd) EPROM files

Works with a 38 KB or 70 KB boot.rom, or a bare 32 KB or 64 KB BIOS. The input file is never
changed. No ROMs are included here.
"""
import argparse
import os
import struct
import zlib

from disasm import bios_of
from mindset import ToolError, run

VERSIONS = {0x3D8445CE: "1.07 (M1001)", 0x82A211DB: "2.10 (Mindset II)"}
# Where logo.py puts another logo: numbers of letters, colors, tables and models. Address and length.
LOGO = {0x10000: [(0x1B32, 1), (0x1B5B, 1), (0x1B62, 2), (0x1BC9, 1), (0x1C48, 2), (0x1C58, 2),
                  (0x1C68, 2), (0x1C78, 2), (0x1D2F, 50), (0x2080, 1762)]}
LOGO[0x8000] = [(at + (0x30 if n == 1762 else 0x2C), n) for at, n in LOGO[0x10000]]
NO_LOGO = {0xCEC72FB1: "1.07 (M1001)", 0x93B5D2C2: "2.10 (Mindset II)"}      # checksums with zeros there


def word_sum(bios):
    """The self-test adds every 16-bit word; a good BIOS gives 0."""
    return sum(struct.unpack(f"<{len(bios) // 2}H", bios)) & 0xFFFF


def fix_checksum(bios):
    """Adjust the unused last word so the self-test passes."""
    out = bytearray(bios)
    last = struct.unpack_from("<H", out, len(out) - 2)[0]
    struct.pack_into("<H", out, len(out) - 2, (last - word_sum(out)) & 0xFFFF)
    return bytes(out)


class Code:
    """Machine code placed at a fixed offset in the BIOS segment."""

    def __init__(self, origin):
        self.origin, self.out, self.labels, self.jumps = origin, bytearray(), {}, []
        self.nears = []

    def b(self, text):
        self.out += bytes.fromhex(text)
        return self

    def call(self, target):
        self.out += b"\xE8" + struct.pack("<H", (target - self.origin - len(self.out) - 3) & 0xFFFF)
        return self

    def jump(self, target):
        self.call(target)
        self.out[-3] = 0xE9
        return self

    def short(self, opcode, label):
        self.jumps.append((len(self.out) + 1, label))
        return self.b(opcode + "00")

    def near(self, opcode, label):
        self.nears.append((len(self.out) + 1, label, 0))
        return self.b(opcode + "0000")

    def addr(self, opcode, label):
        self.nears.append((len(self.out) + 1, label, 1))
        return self.b(opcode + "0000")

    def text(self, label):
        return self.addr("BF", label).near("E8", "print")

    def label(self, name):
        self.labels[name] = len(self.out)
        return self

    def done(self):
        for pos, label in self.jumps:
            self.out[pos] = (self.labels[label] - pos - 1) & 0xFF
        for pos, label, absolute in self.nears:
            to = self.labels[label] + (self.origin if absolute else -pos - 2)
            struct.pack_into("<H", self.out, pos, to & 0xFFFF)
        return bytes(self.out)


def packets(isr, mcu_read, int09, free):
    """Keep joystick and mouse packets away from programs that take over INT 09h.

    The keyboard also sends joystick and mouse movement as a 6xh byte and four more, and the
    BIOS calls INT 09h for each byte. A PC program there takes them for keys, and the BIOS
    misses them. This hands packets straight to the BIOS; keys still go through INT 09h.
    """
    c = Code(free)
    # Replaces "int 9 / in al,dx" in the INT 0Fh handler. DS is the BIOS data segment.
    c.b("06 33C0 8EC0 26A12600 07")         # ax = segment of the INT 09h handler
    c.b("8CCA 3BC2").short("74", "key")     # still the BIOS's own? nothing to do
    c.b("803E483F00").short("75", "packet")         # in the middle of a packet?
    c.b("B08C").call(mcu_read)              # received byte -> AH
    c.b("80E4F0 80FC60").short("75", "key")         # 6xh starts a packet
    c.label("packet").b("9C 0E").call(int09).short("EB", "out")     # pushf / push cs / call
    c.label("key").b("CD09")
    c.label("out").b("BA8282 EC C3")        # al = System MCU status / ret
    code = c.done()
    # The jump that skips the keyboard part landed on that "in al,dx"; AL already holds the status.
    return [(isr + 0x0E, bytes.fromhex("7417"), bytes.fromhex("7418")),
            (isr + 0x25, bytes.fromhex("CD09EC"), Code(isr + 0x25).call(free).done()),
            (free, b"\xFF" * len(code), code)]


def ports(int0c, nmi_end, port_trap, free):
    """Let nothing interrupt the BIOS with another PC port while it imitates one.

    INT 0Ch imitates writes to PC ports, INT 02h reads. Both let other interrupts in meanwhile.
    If the timer or keyboard handler of a program uses a port just then, the BIOS looks for the
    request in the wrong place. Then INT 0Ch repeats forever, or PC ports stop working. So this holds back the timer, the
    keyboard and INT 0Ch itself (mask register FF28h, bits 0, 7 and 4) until the BIOS is done.
    It also reports INT 0Ch as finished at once (FF22h): BIOS 2.10 waits for a screen interrupt
    when a program changes the video mode, and that has a lower priority.
    """
    c = Code(free)
    c.b("52 50 BA28FF ED 50 0C91 EF")       # INT 0Ch: save the mask, add ours
    c.b("BA22FF B80C00 EF 9C 0E E80800")    # finished; pushf / push cs / call "start" below
    c.b("58 BA28FF EF 58 5A CF")            # the old mask / iret
    start = "FB 1E 50 52 B84000"            # what the jump to here replaced
    c.b(start).jump(int0c + 7)
    read = free + len(c.out)
    c.b("50 55 8BEC 52 50 BA28FF ED 894602 0C91 EF 58 5A FB")       # INT 02h: the same, but AX
    c.call(port_trap)                                               # belongs to the program
    c.b("FA 8BEC 52 50 BA28FF 8B4602 EF 58 5A 5D 83C402 CF")
    code = c.done()
    return [(int0c, bytes.fromhex(start), Code(int0c).jump(free).b("90909090").done()),
            (nmi_end, Code(nmi_end).b("FB").call(port_trap).b("CF").done(),
             Code(nmi_end).jump(read).b("9090").done()),
            (free, b"\xFF" * len(code), code)]


def boot_menu(config, print_string, free, hard_disk=0):
    """Press Esc before the system starts to choose what to start it from.

    The bootstrap (INT 19h) reads the order from the settings into BL: the round for cartridge 1
    in bits 0-1, for cartridge 2 in bits 2-3; the disk gets the third. The menu changes only BL,
    so the choice comes first, the rest is tried after it, and the settings stay as they are.
    """
    c = Code(free)
    read = "F6C320 7502 B304"               # settings not valid? the usual order. BH = 0
    c.b(read).b("53").text("prompt").b("33C9")
    c.label("wait").b("B401 CD16").short("75", "pressed").short("E2", "wait")       # 65536 times
    c.label("out").b("5B C3")
    c.label("pressed").b("3C1B").short("75", "out").b("32E4 CD16")  # other keys: do not wait
    c.text("title")
    c.b("B000").addr("BF", "cart1").near("E8", "cart")
    c.b("B001").addr("BF", "cart2").near("E8", "cart").text("disk")
    if hard_disk:
        c.b("1E B84000 8ED8 833E7600FF 1F").short("74", "key").text("hard")
    c.label("key").b("32E4 CD16 3C1B").short("74", "out")
    c.b("2C31 3C04" if hard_disk else "2C31 3C03").short("73", "key")
    if hard_disk:
        c.b("3C03").short("74", "start")
    c.addr("BB", "orders").b("2ED7 5B 8AD8 C3")
    if hard_disk:                           # as if the diskette had failed; returns if this does
        c.label("start").near("E8", "tries").short("EB", "key")
        c.label("tries").b("50 53 51 52 1E 06 B84000 8ED8 33D2 8EC2 BB007C").jump(hard_disk)
    # Print a cartridge's line if it is a ROM that starts by itself: what the bootstrap checks.
    c.label("cart").b("B414 CDEE 0AC0").short("74", "no").b("80E111 80F911").short("75", "no")
    c.label("print").b("0E 07").jump(print_string)
    c.label("no").b("C3")
    c.label("orders").b("04 01 09")
    for name, text in (("prompt", "\r\nPress Esc for boot menu"), ("title", "\r\nStart from:"),
                       ("cart1", "\r\n1 Cartridge 1"), ("cart2", "\r\n2 Cartridge 2"),
                       ("disk", "\r\n3 Floppy disk\r\n"), ("hard", "4 Hard disk\r\n")):
        if name != "hard" or hard_disk:
            c.label(name).b(text.encode().hex() + "00")
    code = c.done()
    return [(config, bytes.fromhex(read), Code(config).call(free).b("90909090").done()),
            (free, b"\xFF" * len(code), code)]


# BIOS 2.10 starts a cartridge that begins with "RB" before the self-test and calls one that
# begins with "XB" after it, both at offset 8. It pushes the two halves of the address in the
# wrong order and goes to 0008:8000 instead. The same two instructions, the other way round:
# push 8 / push es -> push es / push 8.
CARTSTART = [(at, bytes.fromhex("6A0806"), bytes.fromhex("066A08")) for at in (0x0083, 0x039F)]


# A PC keeps the number of columns as a word at 0040:004A. BIOS 1.07 has only a byte there and its
# own screen mode in the next one, so a program that reads the word gets 848 columns, not 80. These
# are all the instructions that use the mode. They get the byte 0040:006A instead, which nothing
# else in the BIOS uses, and 004B keeps the 0 that the memory test leaves. 2.10 has a 0 there too.
COLUMNS = [(at, bytes.fromhex(code.format("4B")), bytes.fromhex(code.format("6A"))) for at, code in (
    (0x29F5, "26A2{}00"), (0x2B87, "268A1E{}00"), (0x2BD2, "A0{}00"), (0x457C, "A2{}00"),
    (0x53AD, "268A1E{}00"), (0x53F6, "26803E{}0002"))]


# name: (description, {size of the BIOS it is for: edits})
PATCHES = {
    "joystick": ("joystick and mouse movement no longer reaches PC programs as key presses",
                 {0x8000: packets(0x14D0, 0x1450, 0x0645, 0x7E70),
                  0x10000: packets(0x1450, 0x13C9, 0x0610, 0x8780)}),
    "ports": ("PC programs whose interrupt handlers use PC ports no longer hang the machine",
              {0x8000: ports(0x0E64, 0x656F, 0x6574, 0x7EB0),
               0x10000: ports(0x0E76, 0x6CA3, 0x6CA8, 0x87C0)}),
    "bootmenu": ("press Esc at power-on to choose what to start from",
                 {0x8000: boot_menu(0x1044, 0x03C3, 0x7F01),
                  0x10000: boot_menu(0x103A, 0x04CF, 0x8820, hard_disk=0x7F73)}),
    "cartstart": ('cartridges marked "RB" or "XB" start early instead of hanging the machine',
                  {0x10000: CARTSTART}),
    "columns": ("PC programs that read the number of columns as a word get the right one",
                {0x8000: COLUMNS}),
}


def state(bios, name):
    """'applied', 'not applied', 'not needed' by this version, or 'does not fit' when the BIOS has
    something else there."""
    edits = PATCHES[name][1].get(len(bios))
    if not edits:
        return "not needed"
    for nth, answer in ((2, "applied"), (1, "not applied")):
        if all(bios[e[0]:e[0] + len(e[nth])] == e[nth] for e in edits):
            return answer
    return "does not fit"


def original(bios):
    """The BIOS with every known patch taken out again, for recognizing its version."""
    out = bytearray(bios)
    for name, (_, versions) in PATCHES.items():
        if state(bios, name) == "applied":
            for at, old, _ in versions[len(bios)]:
                out[at:at + len(old)] = old
    return fix_checksum(out)


def without_logo(bios):
    out = bytearray(bios)
    for at, n in LOGO.get(len(out), []) + [(len(out) - 2, 2)]:
        out[at:at + n] = bytes(n)
    return bytes(out)


def version(bios):
    """The version, also with patches or another logo."""
    plain = original(bios)
    return VERSIONS.get(zlib.crc32(plain)) or NO_LOGO.get(zlib.crc32(without_logo(plain)))


def apply(bios, names):
    if not version(bios):
        raise ToolError("this BIOS is not one the patches were made for (1.07 or 2.10)")
    out = bytearray(bios)
    for name in names:
        if name not in PATCHES:
            raise ToolError(f"no patch called {name}; there is: {', '.join(PATCHES)}")
        now = state(out, name)
        if now != "not applied":
            raise ToolError(f"{name}: " + {"applied": "already applied",
                                           "not needed": "this BIOS version does not need it"}
                            .get(now, now))
        for at, _, new in PATCHES[name][1][len(out)]:
            out[at:at + len(new)] = new
    return fix_checksum(out)


def write_new(path, data, source):
    if os.path.exists(path) and os.path.samefile(path, source):
        raise ToolError("choose an output file other than the input")
    with open(path, "wb") as f:
        f.write(data)
    print(f"wrote {path}")


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("list", "apply", "checksum", "split"):
        s = sub.add_parser(name)
        s.add_argument("rom")
        if name == "apply":
            s.add_argument("patches", nargs="+", metavar="patch")
        if name in ("apply", "checksum"):
            s.add_argument("-o", "--output", required=True)
        if name == "split":
            s.add_argument("-d", "--dir", default=".")
    a = p.parse_args()
    with open(a.rom, "rb") as f:
        rom = f.read()
    bios = bios_of(rom)
    if not bios:
        raise ToolError(f"{a.rom} is not a boot.rom or a complete 32 or 64 KB BIOS")
    if a.cmd == "list":
        print(f"BIOS:     {version(bios) or 'unknown version'}")
        print(f"checksum: {'ok' if word_sum(bios) == 0 else 'WRONG, the self-test will stop'}")
        for name, (what, _) in PATCHES.items():
            print(f"{name}: {state(bios, name) if version(bios) else 'does not fit'} - {what}")
    elif a.cmd == "split":
        if word_sum(bios):
            raise ToolError("the checksum is wrong; repair it first with: biospatch.py checksum")
        os.makedirs(a.dir, exist_ok=True)
        paths = [os.path.join(a.dir, n) for n in ("bios_lo.bin", "bios_hi.bin")]
        for path in paths:
            if os.path.exists(path):
                raise ToolError(f"{path} exists, nothing written")
        for i, path in enumerate(paths):
            write_new(path, bios[i::2], a.rom)
    else:
        new = apply(bios, a.patches) if a.cmd == "apply" else fix_checksum(bios)
        write_new(a.output, new + rom[len(bios):], a.rom)


if __name__ == "__main__":
    run(main)
