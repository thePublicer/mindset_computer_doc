#!/usr/bin/env python3
"""Debug a program that runs on a Mindset from this computer, over the RS-232 module.

  debugger.py com remote.com                  the Mindset's end; run it there: REMOTE
  debugger.py run PORT game.com [words...]    send a program there and stop at its beginning
  debugger.py run PORT game.com --map game.map
  debugger.py attach PORT                     go on with a program that is there already
  debugger.py screen PORT picture.png         save the picture on the Mindset's screen
  debugger.py quit PORT                       end REMOTE on the Mindset

PORT is a serial port, such as /dev/tty.usbserial-10 or COM3, or tcp:2323 for an emulator that was
started with --rs232 tcp:2323. Both ends must use the same --baud, 9600 unless you change it.
Type help at the prompt for the commands. Ctrl+C stops a running program.
"""
import argparse
import base64
import os
import re
import struct
import sys
import time
import zlib

import disasm
import transfer
from mindset import ToolError, run, word_rgb, write_png

# examples/remote.asm, compressed; tests assemble it to check that this is current
PROGRAM = zlib.decompress(base64.b64decode(
    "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"
    "VDOp"))

HELP = """\
g                  run until a breakpoint, Ctrl+C or the end       g ADDR   run to an address
run SECONDS        run for a while, then stop
s [COUNT]          step: one instruction; goes into calls
n [COUNT]          next: one instruction; calls run to their end
b                  list breakpoints       b ADDR   set one         bc ADDR  or  bc *   remove
r                  registers              r ax=12  change one
d [ADDR] [LINES]   disassemble            m [ADDR] [LENGTH]   show memory
e ADDR 12 34 "AB"  change memory          k [COUNT]           words on the stack
i PORT  iw PORT    read a port            o PORT VALUE  ow PORT VALUE   write one
save ADDR LENGTH FILE                     copy memory into a file
screen FILE.png                           save the picture on the Mindset's screen
restart            begin again            q        end the program, leave REMOTE waiting
detach             let the program run without the debugger; attach comes back to it
Ctrl+D             leave, even if the program cannot be ended
Numbers are hexadecimal; COUNT, LINES and SECONDS are decimal. ADDR: 1A0 (in CS; for m, e and save
in DS), B800:0, es:di, or a name from the map file, such as main or main+10. Enter repeats s and n."""

NAMES = "ax bx cx dx si di bp sp ds es ss cs ip flags".split()
WORDS, SEGMENTS = NAMES[:-1], ("cs", "ds", "es", "ss")
FLAGS = ((0x800, "OV"), (0x400, "DN"), (0x200, "EI"), (0x80, "NG"), (0x40, "ZR"), (0x10, "AC"),
         (4, "PE"), (1, "CY"))
CARRY, IF = 1, 0x200
STOPPED, BREAKPOINTS = 0x40, 16
BAD_BREAK, IN_DOS = 2, 4
REASONS = {"b": "breakpoint", "s": "", "d": "DIVIDE ERROR", "o": "INVALID INSTRUCTION",
           "k": "stopped"}
CHUNK = 1000


class Monitor(transfer.Link):
    """Requests to REMOTE.COM."""
    PROGRAM, TRIES = "REMOTE", 6
    QUIET = 2                                           # seconds until a message counts as damaged
    ERRORS = {1: "REMOTE.COM does not know this command; update it",
              BAD_BREAK: "cannot put a breakpoint there (is it ROM?)",
              3: "not enough free memory", IN_DOS: "the program is inside a DOS call. Use g ADDR to "
              "let it come back first, or reset the Mindset", 5: "no program is loaded",
              6: "a program is loaded; use attach"}

    def __init__(self, port):
        super().__init__(port, patience=2)
        self.event, self.reason, self.in_dos, self.psp, self.size, self.regs = (
            None, "", 0, 0, 0, dict.fromkeys(NAMES, 0))

    def ask(self, command, data=b"", what="Mindset", tries=None, patience=None):
        if self.number == 255:                          # 0 is for programs that stopped
            self.number = 0
        self.event = None
        return super().ask(command, data, what, tries, patience)

    def answer(self, limit):
        got = super().answer(limit)
        if got and got[1] == STOPPED:                   # keep it, whoever is asking
            self.event = got[2]
        return got

    def hello(self):
        """True if this has stopped a running program."""
        for _ in range(2):
            self.port.write(b"\x03")                    # stop what runs; harmless otherwise
            time.sleep(0.1)
        data = self.ask(b"H", tries=5, patience=2)
        if data[:2] != b"D\x01":
            raise ToolError("the Mindset runs another program than REMOTE, or another version of it")
        ran = bool(self.event)
        self.state()
        return ran

    def take(self, data):
        reason, self.in_dos, self.psp, self.size = struct.unpack_from("<cBHH", data)
        self.reason = reason.decode("latin-1").strip("\0")
        self.regs = dict(zip(NAMES, struct.unpack_from("<14H", data, 6)))

    def state(self):
        self.take(self.ask(b"S"))

    def set(self):
        self.ask(b"W", struct.pack("<14H", *(self.regs[n] for n in NAMES)))

    def read(self, seg, off, size):
        data = bytearray()
        while len(data) < size:
            at = (off + len(data)) & 0xFFFF
            part = min(CHUNK, size - len(data), 0x10000 - at)
            data += self.ask(b"M", struct.pack("<HHH", at, seg, part))
        return bytes(data)

    def in_word(self, port):
        return struct.unpack("<H", self.ask(b"I", struct.pack("<HB", port, 2)))[0]

    def write(self, seg, off, data, progress=lambda done: None):
        done = 0
        while done < len(data):
            at = (off + done) & 0xFFFF
            part = data[done:done + min(CHUNK, 0x10000 - at)]
            self.ask(b"P", struct.pack("<HH", at, seg) + part)
            done += len(part)
            progress(done)

    def go(self, step=False, breaks=(), seconds=None):
        """Run until it stops. Returns the reason."""
        self.set()
        data = bytes([step]) + b"".join(struct.pack("<HH", off, seg) for seg, off in breaks)
        repeats = self.repeats
        try:
            self.ask(b"G", data, tries=3, patience=2)
        except transfer.MindsetError:
            raise
        except ToolError:                               # it runs, but its answer got lost
            seconds = 0
        self.wait(seconds, self.repeats > repeats)
        return self.reason

    def wait(self, seconds=None, noise=False):
        """Wait for the message that the program has stopped. noise: it may have got lost."""
        start = heard = time.monotonic()
        stopping = 0
        while True:
            try:
                self.answer(time.monotonic())           # only looks at what is there already
                if self.event:
                    return self.take(self.event)
                new = self.port.read(0.2)
                now = time.monotonic()
                if new:
                    self.buffer, heard, noise = self.buffer + new, now, True
                elif noise and now - heard >= self.QUIET:
                    try:
                        return self.take(self.ask(b"S", tries=1, patience=1))
                    except ToolError:
                        heard = time.monotonic()        # it still runs, or that was damaged too
                if seconds is not None and now - start > seconds and not stopping:
                    stopping = now
                    self.port.write(b"\x03")
                if stopping and now - stopping > 5:
                    raise ToolError("the program does not stop. It has switched off interrupts, or "
                                    "taken over the timer. Only Alt+Reset helps now")
            except KeyboardInterrupt:
                stopping = time.monotonic()
                self.port.write(b"\x03")


# ---------------------------------------------------------------- the picture on the screen

DISPLAY_CONTROL = 0x8322
BIOS_FLAGS = 0x40, 0x15                                 # segment, offset
BIG_BUFFERS, SECOND_BUFFER = 0x80, 0x400                # in the flags: Mindset II, 32 KB for each
COLORS_SENT = 0xBBE8, 0x3E90                            # where the BIOS prepares the color table
VIDEO = 0x8000                                          # bytes the display can show


def layout(control):
    """(width, bits per pixel, their colors, offset of each line) from the display control register."""
    wide, half, lines400 = control & 0x100, control >> 9 & 3, control & 0x800
    start = 16000 if control & 0x4000 else 0
    if control & 0x2000:                                # as on a PC: even lines first, then odd ones
        lines = [start + (y & 1) * 0x2000 + (y >> 1) * 80 for y in range(200)]
        return (320, 2, (0, 1, 4, 5), lines) if wide else (640, 1, (0, 4), lines)
    kinds = {(1, 0, 0): (4, tuple(range(16))), (1, 0, 1): (2, (0, 1, 4, 5)), (1, 0, 2): (1, (0, 1)),
             (0, 0, 0): (2, (0, 4, 8, 12)), (0, 0, 1): (1, (0, 4)), (1, 1, 1): (2, (0, 1, 4, 5)),
             (0, 1, 1): (1, (0, 4))}
    kind = kinds.get((int(wide > 0), int(lines400 > 0), half))
    if not kind:
        raise ToolError(f"the display works in an unknown way ({control:04X})")
    width = 320 if wide else 640
    size = width * kind[0] // 8
    return width, *kind, [start + y * size for y in range(400 if lines400 else 200)]


def picture(link, progress=lambda done, size: None):
    """The Mindset's screen without its border: 400 lines of 640 colors."""
    width, bits, colors, lines = layout(link.in_word(DISPLAY_CONTROL))
    flags, = struct.unpack("<H", link.read(*BIOS_FLAGS, 2))
    seg = 0xB000 if flags & BIG_BUFFERS and flags & SECOND_BUFFER else 0xB800
    table = [word_rgb(w) for w in struct.unpack(">16H", link.read(*COLORS_SENT, 32))]
    size = width * bits // 8
    first, last = min(lines), min(max(lines) + size, VIDEO)
    data = b""
    while first + len(data) < last:
        progress(len(data), last - first)
        data += link.read(seg, first + len(data), min(CHUNK, last - first - len(data)))
    progress(1, 1)
    shown = [[table[colors[byte >> shift & (1 << bits) - 1]] for shift in range(8 - bits, -1, -bits)
              for _ in range(640 // width)] for byte in range(256)]
    rows = []
    for at in lines:
        row = [pixel for byte in data[at - first:at - first + size] for pixel in shown[byte]]
        rows += [row] * (400 // len(lines))
    return rows


def save_picture(link, path):
    def progress(done, size):
        if sys.stderr.isatty():
            print(f"\r{os.path.basename(path)}: {done * 100 // size}%", end="\n" * (done == size),
                  file=sys.stderr, flush=True)
    check_picture(path)
    write_png(path, picture(link, progress))
    return f"wrote {path} ({os.path.getsize(path)} bytes)"


def check_picture(path):
    if not path.lower().endswith(".png"):
        raise ToolError("the name of a picture must end in .png")
    if os.path.exists(path):
        raise ToolError(f"{path} exists already")


# ---------------------------------------------------------------- program files

def image_of(data, psp):
    """(bytes to put at PSP:100, their registers, paragraphs needed) of a .com or .exe file."""
    seg = psp + 16
    if data[:2] not in (b"MZ", b"ZM"):
        if not data or len(data) > 0xFE00:
            raise ToolError("a .com program has 1 to 65024 bytes")
        return data, dict(cs=psp, ss=psp, ip=0x100, sp=None), 16 + (len(data) + 256 + 15) // 16
    if len(data) < 28:
        raise ToolError("the .exe file is damaged")
    last, pages, count, header, least, _, ss, sp, _, ip, cs, table = struct.unpack_from("<12H", data, 2)
    size = pages * 512 - (512 - last if last else 0)
    image = bytearray(data[header * 16:size])
    if size > len(data) or header * 16 > size or table + count * 4 > len(data):
        raise ToolError("the .exe file is damaged")
    for i in range(count):
        off, at = struct.unpack_from("<HH", data, table + i * 4)
        at = at * 16 + off
        if at + 2 > len(image):
            raise ToolError("the .exe file is damaged")
        word, = struct.unpack_from("<H", image, at)
        struct.pack_into("<H", image, at, word + seg & 0xFFFF)
    regs = dict(cs=cs + seg & 0xFFFF, ss=ss + seg & 0xFFFF, ip=ip, sp=sp)
    return bytes(image), regs, 16 + (len(image) + 15) // 16 + least


def file_block(word):
    """What DOS makes of a file name on the command line, for PSP:5C and 6C."""
    m = re.fullmatch(r"(?:([A-Za-z]):)?([^.:\\/]{0,8})(?:\.([^.:\\/]{0,3}))?", word or "")
    drive, name, end = m.groups("") if m else ("", "", "")

    def pad(text, size):
        head, star, _ = text.upper().partition("*")
        return (head + "?" * size if star else head).ljust(size)[:size]
    return bytes([ord(drive.upper()) - 64 if drive else 0]) + (
        pad(name, 8) + pad(end, 3)).encode("cp437", "replace") + bytes(4)


def read_map(path):
    """Names and offsets from a map file of yasm, nasm or GNU ld, or from the output of nm."""
    names = {}
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            m = re.fullmatch(r"\s*(?:0x)?([0-9A-Fa-f]+)\s+(?:[0-9A-Fa-f]+\s+|[A-Za-z]\s+)?([A-Za-z_.$?@][\w.$?@]*)\s*",
                             line)
            if m and int(m[1], 16) < 0x10000:
                names[m[2]] = int(m[1], 16)
    if not names:
        raise ToolError(f"{path}: no names found. Yasm writes them with [map symbols] in the source "
                        "and --mapfile=FILE")
    return names


# ---------------------------------------------------------------- the prompt

class Debugger:
    def __init__(self, link, path=None, words=(), names=None, say=print):
        self.link, self.path, self.words, self.say = link, path, list(words), say
        self.names = names or {}
        self.by_offset = {}
        for name, off in self.names.items():            # prefer names without a dot
            if off not in self.by_offset or "." in self.by_offset[off]:
                self.by_offset[off] = name
        self.breaks, self.base = [], None               # base: segment the names belong to
        self.code_at = self.data_at = None

    @property
    def regs(self):
        return self.link.regs

    @property
    def here(self):
        return self.regs["cs"], self.regs["ip"]

    # -- starting

    def load(self):
        with open(self.path, "rb") as f:
            data = f.read()
        link = self.link
        image_of(data, 0)                               # complain before anything happens
        link.ask(b"L")
        link.state()
        psp, size = link.psp, link.size
        image, regs, need = image_of(data, psp)
        if need > size:
            link.ask(b"K")
            link.wait()
            raise ToolError(f"the program needs {need // 64 + 1} KB; {size // 64} KB are free")
        self.base = psp if regs["cs"] == psp else psp + 16
        tail = "".join(" " + w for w in self.words).encode("cp437", "replace")
        if len(tail) > 126:
            raise ToolError("the command line is too long")
        link.write(psp, 2, struct.pack("<H", psp + size & 0xFFFF))
        blocks = [file_block(w) for w in (self.words + ["", ""])[:2]]
        link.write(psp, 0x5C, blocks[0] + blocks[1])
        link.write(psp, 0x80, bytes([len(tail)]) + tail + b"\r")
        for at in range(0, len(image), 0x8000):         # one segment is not enough for all
            link.write(psp + 16 + at // 16, 0, image[at:at + 0x8000],
                       lambda n, at=at: self.progress(at + n, len(image)))
        if regs["sp"] is None:
            regs["sp"] = min(size * 16, 0x10000) - 2
            link.write(psp, regs["sp"], b"\0\0")
        link.regs = dict.fromkeys(NAMES, 0) | {"ds": psp, "es": psp, "flags": 0x7202} | regs
        link.set()
        self.code_at = self.data_at = None

    def progress(self, done, size):
        if sys.stderr.isatty():
            print(f"\r{os.path.basename(self.path)}: {done * 100 // size}%", end="\n" * (done == size),
                  file=sys.stderr, flush=True)

    def need_program(self):
        if self.link.reason in ("e", "x") or not self.link.psp:
            raise ToolError("the program has ended; use restart")

    # -- running

    def code(self, size=8):
        return self.link.read(*self.here, size)

    def pop(self, count):
        r = self.regs
        data = self.link.read(r["ss"], r["sp"], count * 2)
        r["sp"] = r["sp"] + count * 2 & 0xFFFF
        return struct.unpack(f"<{count}H", data)

    def push(self, *words):
        r = self.regs
        r["sp"] = r["sp"] - 2 * len(words) & 0xFFFF
        self.link.write(r["ss"], r["sp"], struct.pack(f"<{len(words)}H", *reversed(words)))

    def imitate(self, code):
        """Do an instruction here that cannot be single-stepped, because it handles the flags."""
        r, op = self.regs, code[0]
        after = r["ip"] + 1 & 0xFFFF
        if op == 0xFA:                                  # cli, sti
            r["flags"] &= ~IF
        elif op == 0xFB:
            r["flags"] |= IF
        elif op == 0x9C:                                # pushf, popf
            self.push(r["flags"])
        elif op == 0x9D:
            r["flags"], = self.pop(1)
        elif op == 0xCF:                                # iret
            after, r["cs"], r["flags"] = self.pop(3)
        elif op == 0xCD:                                # int: go into it
            vector = struct.unpack("<2H", self.link.read(0, code[1] * 4, 4))
            self.push(r["flags"], r["cs"], after + 1 & 0xFFFF)
            r["flags"] &= ~IF
            after, r["cs"] = vector
        elif op != 0xCC:                                # a breakpoint of the program itself
            return False
        r["flags"] = r["flags"] & ~0x100 | 0xF002
        r["ip"] = after
        self.link.reason = "s"
        self.link.set()
        return True

    def trap(self):
        """One instruction with the processor's own single step."""
        on = self.regs["flags"] & IF                    # an interrupt would get in between
        self.regs["flags"] &= ~IF
        reason = self.link.go(step=True)
        if reason not in ("e", "x"):
            self.regs["flags"] |= on
            self.link.set()
        return reason

    def until(self, address):
        """Run to an address. None if no breakpoint can be put there."""
        try:
            return self.go(also=[address])
        except transfer.MindsetError as e:
            if e.code != BAD_BREAK:
                raise

    def step(self, over=False):
        """Returns the reason it stopped."""
        code = self.code()
        seg, off = self.here
        insn = disasm.decode(code + bytes(8), 0, off)
        op = code[0]
        whole = op in (0xCD, 0xF4, 0xF2, 0xF3)          # int, hlt, repeated string instructions
        if insn and (whole or over and insn.name.split()[-1] == "call"):
            reason = self.until((seg, off + insn.size & 0xFFFF))
            if reason:
                return reason
        if self.imitate(code):
            return "s"
        reason = self.trap()
        for _ in range(0x10000):                        # rep in ROM stops after every round
            if op not in (0xF2, 0xF3) or reason != "s" or self.here != (seg, off):
                break
            reason = self.trap()
        return reason

    def go(self, also=(), seconds=None):
        """Run with all breakpoints. The one we stand on must not stop us at once."""
        linear = {self.linear(a) for a in self.breaks}
        if self.linear(self.here) in linear:
            if not self.imitate(self.code()):
                reason = self.trap()
                if reason != "s":
                    return reason
            stops = linear | {self.linear(a) for a in also}
            if self.linear(self.here) in stops:
                self.link.reason = "b" if self.linear(self.here) in linear else "s"
                return self.link.reason
        breaks = list(self.breaks)
        breaks += [a for a in also if self.linear(a) not in linear]
        reason = self.link.go(breaks=breaks, seconds=seconds)
        r = self.regs
        if reason == "b":                               # INT 3 has been executed
            before = r["cs"], r["ip"] - 1 & 0xFFFF
            if self.linear(before) in {self.linear(a) for a in breaks}:
                r["ip"] = before[1]
                self.link.set()
                if self.linear(before) not in linear:   # only a stop on the way
                    reason = self.link.reason = "s"
        return reason

    @staticmethod
    def linear(address):
        return (address[0] * 16 + address[1]) & 0xFFFFF

    # -- showing

    def label(self, seg, off):
        """The nearest name before an address, such as main+4."""
        if self.base is None:
            return ""
        off += (seg - self.base) * 16
        below = [o for o in self.by_offset if o <= off]
        if not below or off - max(below) > 0x400:
            return ""
        near = max(below)
        return self.by_offset[near] + (f"+{off - near:x}" if off > near else "")

    def show_registers(self):
        r = self.regs
        for row in (NAMES[:8], ["ds", "es", "ss", "cs", "ip"]):
            text = "  ".join(f"{n}={r[n]:04X}" for n in row)
            if "ip" in row:
                text += "  " + " ".join(name for bit, name in FLAGS if r["flags"] & bit)
            self.say(text.rstrip())

    def disassemble(self, seg, off, lines, now=None):
        """Returns the offset after the last line."""
        data = self.link.read(seg, off, min(lines * 7 + 8, 0x10000 - off)) + bytes(8)
        pos, known = 0, dict(now or {})
        for _ in range(lines):
            at = off + pos
            if at > 0xFFFF or pos + 8 > len(data):
                break
            insn = disasm.decode(data, pos, at)
            size = insn.size if insn else 1
            text = insn.text if insn else f"db 0x{data[pos]:02x}"
            notes = []
            if insn:
                if insn.target is not None:
                    where = insn.target if isinstance(insn.target, tuple) else (seg, insn.target)
                    notes.append(self.label(*where))
                elif insn.mem and insn.mem[0] in ("", "ds") and self.regs["ds"] == self.base:
                    notes.append(self.label(self.regs["ds"], insn.mem[1]))
                notes.append(disasm.Program.explain(None, insn, known))
                disasm.Program.learn(insn, known)
            name = self.label(seg, at)
            if name and "+" not in name:
                self.say(f"{name}:")
            mark = "*" if self.linear((seg, at)) in map(self.linear, self.breaks) else " "
            line = f"{seg:04X}:{at:04X}{mark} {data[pos:pos + size].hex().upper():<14} {text}"
            note = ", ".join(n for n in notes if n)
            self.say(f"{line:<54} ; {note}" if note else line)
            pos += size
        return off + pos & 0xFFFF

    def show(self, reason):
        """Where we are after stopping."""
        if reason in ("e", "x"):
            code, how = self.regs["ax"] & 0xFF, self.regs["ax"] >> 8
            self.say("The program was ended." if reason == "x" else
                     f"The program has ended, result {code}." + (
                         " It stays in memory." if how == 3 else ""))
            return
        text = REASONS.get(reason, "")
        notes = [n for n in (text, "inside DOS" if self.link.in_dos else "") if n]
        if notes:
            self.say(", ".join(notes))
        self.show_registers()
        self.code_at = None
        r = self.regs
        self.disassemble(*self.here, 1, {"ah": r["ax"] >> 8, "dx": r["dx"]})

    # -- commands

    def number(self, text, base=16):
        try:
            value = int(text, base)
        except ValueError:
            value = -1
        if not 0 <= value <= 0xFFFFF:
            raise ToolError(f"{text}: not a {'hexadecimal ' if base == 16 else ''}number")
        return value

    def count(self, words, default):
        return max(1, self.number(words[0], 10)) if words else default

    def offset(self, text):
        """(segment or None, offset) of a register, a name, or a hexadecimal number."""
        base, plus, more = text.partition("+")
        extra = self.number(more) if plus else 0
        if base in self.names and self.base is not None:
            return self.base, self.names[base] + extra & 0xFFFF
        if base.lower() in WORDS:
            return None, self.regs[base.lower()] + extra & 0xFFFF
        if not re.fullmatch(r"[0-9A-Fa-f]{1,4}", base):
            raise ToolError(f"{text}: no such name or hexadecimal address")
        return None, int(base, 16) + extra & 0xFFFF

    def address(self, text, seg="cs"):
        left, colon, right = text.partition(":")
        if colon:
            return self.offset(left)[1], self.offset(right)[1]
        base, off = self.offset(text)
        return self.regs[seg] if base is None else base, off

    def do(self, line):
        """Carry out one command. False = leave."""
        words = line.split()
        command, words = words[0].lower(), words[1:]
        action = {"?": self.do_help, "help": self.do_help, "q": self.do_q, "quit": self.do_q}.get(
            command) or getattr(self, "do_" + command, None)
        if not action:
            raise ToolError(f"{command}: no such command; type help")
        if command == "e":
            words = re.findall(r'"[^"]*"|\S+', line)[1:]
        try:
            return action(*words)
        except TypeError as e:
            if "positional argument" not in str(e):
                raise
            raise ToolError(f"{command}: too many or too few words; type help")

    def do_help(self):
        self.say(HELP)

    def do_g(self, where=None):
        self.need_program()
        also = [self.address(where)] if where else []
        self.show(self.go(also))

    def do_run(self, seconds):
        self.need_program()
        self.show(self.go(seconds=self.number(seconds, 10)))

    def do_s(self, *count, over=False):
        self.need_program()
        for i in range(self.count(count, 1)):
            reason = self.step(over)
            self.show(reason)
            if reason != "s":
                break

    def do_n(self, *count):
        self.do_s(*count, over=True)

    def do_b(self, where=None):
        if where:
            address = self.address(where)
            if len(self.breaks) >= BREAKPOINTS - 1:
                raise ToolError(f"no more than {BREAKPOINTS - 1} breakpoints")
            if self.linear(address) not in map(self.linear, self.breaks):
                old = self.link.read(*address, 1)       # find out now if it is ROM
                self.link.write(*address, b"\xCC")
                new = self.link.read(*address, 1)
                self.link.write(*address, old)
                if new != b"\xCC":
                    raise ToolError("no breakpoint possible there: it is ROM, or no memory")
                self.breaks.append(address)
        for seg, off in self.breaks:
            self.say(f"{seg:04X}:{off:04X}  {self.label(seg, off)}".rstrip())
        if not self.breaks:
            self.say("no breakpoints")

    def do_bc(self, where):
        if where == "*":
            self.breaks = []
            return
        gone = self.linear(self.address(where))
        left = [a for a in self.breaks if self.linear(a) != gone]
        if len(left) == len(self.breaks):
            raise ToolError("no breakpoint there")
        self.breaks = left

    def do_r(self, *changes):
        self.need_program()
        for change in " ".join(changes).replace(" =", "=").replace("= ", "=").split():
            name, _, value = change.lower().partition("=")
            half = {"l": (0xFF00, 0), "h": (0x00FF, 8)}.get(name[1:])
            if name in NAMES and value:
                self.regs[name] = self.offset(value)[1]
            elif len(name) == 2 and name[0] in "abcd" and half and value:
                byte = self.number(value)
                if byte > 255:
                    raise ToolError(f"{value} does not fit into {name}")
                full = name[0] + "x"
                self.regs[full] = self.regs[full] & half[0] | byte << half[1]
            else:
                raise ToolError(f"{change}: write it like ax=12")
        if changes:
            self.link.set()
        self.show_registers()

    def do_d(self, where=None, lines="12"):
        seg, off = self.address(where) if where else self.code_at or self.here
        self.code_at = seg, self.disassemble(seg, off, self.count([lines], 12))

    def do_m(self, where=None, size="80"):
        seg, off = self.address(where, "ds") if where else self.data_at or (self.regs["ds"], 0)
        size = min(self.number(size), 0x10000)
        data = self.link.read(seg, off, size)
        for i in range(0, len(data), 16):
            part = data[i:i + 16]
            text = "".join(chr(b) if 32 <= b < 127 else "." for b in part)
            self.say(f"{seg:04X}:{off + i & 0xFFFF:04X}  {part.hex(' ').upper():<47}  {text}")
        self.data_at = seg, off + size & 0xFFFF

    def do_e(self, where, *values):
        address, data = self.address(where, "ds"), b""
        for v in values:
            if v.startswith('"'):
                data += v.strip('"').encode("cp437", "replace")
            else:
                if len(v) > 2:
                    raise ToolError(f"{v}: write bytes, such as 12 34")
                data += bytes([self.number(v)])
        if not data:
            raise ToolError("which bytes?")
        self.link.write(*address, data)

    def do_k(self, *count):
        r, size = self.regs, self.count(count, 12) * 2
        size = min(size, 0x10000 - r["sp"])
        data = self.link.read(r["ss"], r["sp"], size)
        for i in range(0, len(data) - 1, 2):
            word, = struct.unpack_from("<H", data, i)
            name = self.label(r["cs"], word) if word >= 0x100 else ""
            self.say(f"{r['ss']:04X}:{r['sp'] + i:04X}  {word:04X}  {name}".rstrip())

    def port_in(self, port, size):
        data = self.link.ask(b"I", struct.pack("<HB", self.number(port) & 0xFFFF, size))
        value, = struct.unpack("<H", data)
        self.say(f"{value:0{size * 2}X}")

    def port_out(self, port, value, size):
        value = self.number(value)
        if value >> size * 8:
            raise ToolError("the value is too big")
        self.link.ask(b"O", struct.pack("<HBH", self.number(port) & 0xFFFF, size, value))

    def do_i(self, port):
        self.port_in(port, 1)

    def do_iw(self, port):
        self.port_in(port, 2)

    def do_o(self, port, value):
        self.port_out(port, value, 1)

    def do_ow(self, port, value):
        self.port_out(port, value, 2)

    def do_save(self, where, size, path):
        address, size = self.address(where, "ds"), self.number(size)
        if not 0 < size <= 0x10000:
            raise ToolError("the length must be 1 to 10000")
        if os.path.exists(path):
            raise ToolError(f"{path} exists already")
        data = self.link.read(*address, size)
        with open(path, "wb") as f:
            f.write(data)
        self.say(f"wrote {path} ({len(data)} bytes)")

    def do_screen(self, path):
        self.say(save_picture(self.link, path))

    def do_restart(self):
        if not self.path:
            raise ToolError("only after debugger.py run, which knows the file")
        self.end()
        old = self.base
        self.load()
        self.breaks = [(seg - old + self.base & 0xFFFF, off) for seg, off in self.breaks]
        self.show("")

    def end(self):
        if self.link.reason not in ("e", "x") and self.link.psp:
            self.link.ask(b"K", tries=3)
            self.link.wait()

    def do_q(self):
        self.end()
        return False

    def do_detach(self):
        self.need_program()
        if self.linear(self.here) in map(self.linear, self.breaks):
            self.breaks = []
        self.link.set()
        self.link.ask(b"G", b"\0")
        self.say("It runs on. debugger.py attach stops it again.")
        return False

    def prompt(self):
        last, leaving = "", False
        while not leaving:
            try:
                line = input("- ").strip()
            except EOFError:
                self.say("")
                line, leaving = "q", True               # also when it cannot end the program
            except KeyboardInterrupt:
                self.say("")
                continue
            if not sys.stdin.isatty():
                self.say(line)
            line = line or (last if last[:1] in ("s", "n") else "")
            last = line
            if not line or line[0] == "#":
                continue
            try:
                if self.do(line) is False:
                    return
            except (ToolError, FileNotFoundError, PermissionError) as e:
                self.say(f"error: {e}")


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)
    s = sub.add_parser("com", help="write the program for the Mindset")
    s.add_argument("output")
    s.add_argument("--force", action="store_true", help="replace an existing file")
    for name, text in (("run", "send a program to the Mindset and debug it"),
                       ("attach", "go on with a program that is there"),
                       ("screen", "save the picture on the Mindset's screen as a PNG"),
                       ("quit", "end REMOTE on the Mindset")):
        s = sub.add_parser(name, help=text)
        s.add_argument("--baud", type=int, default=9600, help="default 9600")
        if name in ("run", "attach"):
            s.add_argument("--map", help="names from yasm, nasm, ld or nm")
        s.add_argument("port")
        if name == "screen":
            s.add_argument("picture", help="the .png file to write")
        if name == "run":
            s.add_argument("file", help="a .com or .exe program")
            s.add_argument("words", nargs="*", help="its command line")
    a = p.parse_args()

    if a.command == "com":
        if os.path.exists(a.output) and not a.force:
            raise ToolError(f"{a.output} exists; use --force to replace it")
        with open(a.output, "wb") as f:
            f.write(PROGRAM)
        print(f"wrote {a.output} ({len(PROGRAM)} bytes)")
        return
    names = read_map(a.map) if getattr(a, "map", None) else {}
    if a.command == "run":
        with open(a.file, "rb") as f:
            image_of(f.read(), 0)
    if a.command == "screen":
        check_picture(a.picture)
    real = transfer.check_baud(a.baud)
    if real:
        print(f"note: the Mindset's nearest rate to {a.baud} baud is {real:.0f}")
    port = transfer.SerialPort(a.port, a.baud)
    try:
        link = Monitor(port)
        ran = link.hello()
        if a.command == "screen":
            try:
                print(save_picture(link, a.picture))
            finally:
                if ran:                                 # and go on as if nothing had happened
                    link.ask(b"G", b"\0")
            return
        here = link.reason not in ("e", "x") and link.psp
        if a.command == "quit":
            link.ask(b"Q")
            print("REMOTE has ended")
            return
        debugger = Debugger(link, getattr(a, "file", None), getattr(a, "words", ()), names)
        if a.command == "attach":
            if not here:
                raise ToolError("no program is loaded there; use run")
            debugger.base = link.psp
            debugger.show(link.reason)
        else:
            if here:
                raise ToolError("a program is loaded there already. Use attach, and q to end it")
            debugger.load()
            debugger.show("")
        debugger.prompt()
    finally:
        port.close()


if __name__ == "__main__":
    run(main)
