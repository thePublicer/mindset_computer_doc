#!/usr/bin/env python3
"""Disassemble Mindset programs and ROMs: 80186 code, with Mindset BIOS calls and ports named.

  disasm.py game.com                        a DOS program (.com or .exe)
  disasm.py boot.rom -o bios.lst            the BIOS from a boot.rom, or a 32/64 KB BIOS dump
  disasm.py boot.rom --at F800:14D0 --lines 40
  disasm.py boot.rom --refs F800:14D0       what jumps to, calls or mentions an address
  disasm.py cart.bin --base 8000:0 --entry 8000:0010

It follows the code from its entry points; bytes nothing reaches are listed as data. Use --entry
to add starting points, or --all to decode everything. For the known BIOS versions, names and
starting points come from bios_notes/.
"""
import argparse
import itertools
import os
import re
import struct
import zlib

from mindset import ToolError, run

R8 = "al cl dl bl ah ch dh bh".split()
R16 = "ax cx dx bx sp bp si di".split()
SEG = "es cs ss ds".split()
ALU = "add or adc sbb and sub xor cmp".split()
SHIFT = "rol ror rcl rcr shl shr ? sar".split()
JCC = "jo jno jb jae jz jnz jbe ja js jns jpe jpo jl jge jle jg".split()
EA = "bx+si bx+di bp+si bp+di si di bp bx".split()
PLAIN = {0x27: "daa", 0x2F: "das", 0x37: "aaa", 0x3F: "aas", 0x60: "pusha", 0x61: "popa",
         0x90: "nop", 0x98: "cbw", 0x99: "cwd", 0x9B: "wait", 0x9C: "pushf", 0x9D: "popf",
         0x9E: "sahf", 0x9F: "lahf", 0xC3: "ret", 0xC9: "leave", 0xCB: "retf", 0xCC: "int3",
         0xCE: "into", 0xCF: "iret", 0xD7: "xlatb", 0xF4: "hlt", 0xF5: "cmc", 0xF8: "clc",
         0xF9: "stc", 0xFA: "cli", 0xFB: "sti", 0xFC: "cld", 0xFD: "std"}
STRING = {0x6C: "ins", 0x6E: "outs", 0xA4: "movs", 0xA6: "cmps", 0xAA: "stos", 0xAC: "lods",
          0xAE: "scas"}
ENDS = {"ret", "retf", "iret", "jmp"}


class Insn:
    __slots__ = ("size", "name", "args", "target", "far", "mem", "imm")

    def __init__(self):
        self.size, self.name, self.args = 0, "", ""
        self.target = None    # offset, or (segment, offset) when far
        self.far = False
        self.mem = None       # (segment override or "", address) for a plain [address]
        self.imm = None

    @property
    def text(self):
        return f"{self.name} {self.args}".strip()


def num(v):
    return str(v) if v < 10 else f"0x{v:x}"


def signed(v, bits=8):
    return v - (1 << bits) if v >> (bits - 1) else v


def decode(data, pos, ip):
    """Decode one instruction at data[pos], whose offset is ip. None if it isn't an 80186 one."""
    n, start = Insn(), pos
    over, rep = "", ""

    def u8():
        nonlocal pos
        pos += 1
        return data[pos - 1]

    def u16():
        return u8() | u8() << 8

    def modrm(wide, size=""):
        """Return (reg field, operand text)."""
        m = u8()
        mod, reg, rm = m >> 6, m >> 3 & 7, m & 7
        if mod == 3:
            return reg, (R16 if wide else R8)[rm], True
        if mod == 0 and rm == 6:
            addr = u16()
            n.mem, inner = (over, addr), f"0x{addr:x}"
        else:
            inner = EA[rm]
            if mod == 1:
                d = signed(u8())
                inner += f"{'-' if d < 0 else '+'}{num(abs(d))}"
            elif mod == 2:
                d = signed(u16(), 16)
                inner += f"{'-' if d < 0 else '+'}{num(abs(d))}"
        return reg, f"{size}[{over + ':' if over else ''}{inner}]", False

    def done(name, args=""):
        n.name, n.args, n.size = rep + name, args, pos - start
        return n

    def near(name, offset):
        n.target = (ip + pos - start + offset) & 0xFFFF
        return done(name, f"0x{n.target:x}")

    try:
        op = u8()
        while op in (0x26, 0x2E, 0x36, 0x3E, 0xF0, 0xF2, 0xF3):
            if op < 0x40:
                if over:
                    return None
                over = SEG[op >> 3 & 3]
            else:
                if rep:
                    return None
                rep = {0xF0: "lock ", 0xF2: "repne ", 0xF3: "rep "}[op]
            op = u8()
        wide = op & 1
        size = "word " if wide else "byte "
        regs = R16 if wide else R8
        if op in PLAIN:
            if op == 0xD7 and over:
                return done("xlatb", over + ":")
            return done(PLAIN[op])
        if op & ~1 in STRING:
            name = STRING[op & ~1] + "bw"[wide]
            if rep == "rep " and op & ~1 in (0xA6, 0xAE):
                rep = "repe "
            return done(name, over + ":" if over else "")
        if op < 0x40:
            if op & 7 >= 6:
                return done("pop" if op & 1 else "push", SEG[op >> 3]) if op != 0x0F else None
            name = ALU[op >> 3]
            if op & 7 == 4:
                n.imm = u8()
                return done(name, f"al,{num(n.imm)}")
            if op & 7 == 5:
                n.imm = u16()
                return done(name, f"ax,{num(n.imm)}")
            reg, rm, _ = modrm(wide)
            return done(name, f"{regs[reg]},{rm}" if op & 2 else f"{rm},{regs[reg]}")
        if op < 0x60:
            return done(("inc", "dec", "push", "pop")[op >> 3 & 3], R16[op & 7])
        if op == 0x62:
            reg, rm, is_reg = modrm(1)
            return None if is_reg else done("bound", f"{R16[reg]},{rm}")
        if op == 0x68:
            n.imm = u16()
            return done("push", num(n.imm))
        if op == 0x6A:
            return done("push", f"byte {signed(u8())}")
        if op in (0x69, 0x6B):
            reg, rm, _ = modrm(1)
            v = signed(u16(), 16) if op == 0x69 else signed(u8())
            return done("imul", f"{R16[reg]},{rm},{v}")
        if 0x70 <= op < 0x80:
            return near(JCC[op & 15], signed(u8()))
        if 0x80 <= op < 0x84:
            reg, rm, _ = modrm(wide, size)
            n.imm = u16() if op == 0x81 else u8()
            shown = str(signed(n.imm)) if op == 0x83 else num(n.imm)
            return done(ALU[reg], f"{rm},{shown}")
        if 0x84 <= op < 0x8C:
            reg, rm, _ = modrm(wide)
            name = {0: "test", 2: "xchg"}.get(op & 6 if op < 0x88 else 8, "mov")
            if op in (0x84, 0x85):
                name = "test"
            elif op in (0x86, 0x87):
                name = "xchg"
            return done(name, f"{regs[reg]},{rm}" if op >= 0x8A else f"{rm},{regs[reg]}")
        if op in (0x8C, 0x8E):
            reg, rm, _ = modrm(1)
            if reg > 3 or (op == 0x8E and reg == 1):
                return None
            return done("mov", f"{SEG[reg]},{rm}" if op == 0x8E else f"{rm},{SEG[reg]}")
        if op in (0x8D, 0xC4, 0xC5):
            reg, rm, is_reg = modrm(1)
            name = {0x8D: "lea", 0xC4: "les", 0xC5: "lds"}[op]
            return None if is_reg else done(name, f"{R16[reg]},{rm}")
        if op == 0x8F:
            reg, rm, _ = modrm(1, "word ")
            return None if reg else done("pop", rm)
        if 0x91 <= op < 0x98:
            return done("xchg", f"ax,{R16[op & 7]}")
        if op in (0x9A, 0xEA):
            off, seg = u16(), u16()
            n.target, n.far = (seg, off), True
            return done("call" if op == 0x9A else "jmp", f"0x{seg:x}:0x{off:x}")
        if 0xA0 <= op < 0xA4:
            addr = u16()
            n.mem = (over, addr)
            m, r = f"[{over + ':' if over else ''}0x{addr:x}]", "ax" if wide else "al"
            return done("mov", f"{m},{r}" if op & 2 else f"{r},{m}")
        if op in (0xA8, 0xA9):
            n.imm = u16() if wide else u8()
            return done("test", f"{'ax' if wide else 'al'},{num(n.imm)}")
        if 0xB0 <= op < 0xC0:
            n.imm = u16() if op & 8 else u8()
            return done("mov", f"{(R16 if op & 8 else R8)[op & 7]},{num(n.imm)}")
        if op in (0xC0, 0xC1) or 0xD0 <= op < 0xD4:
            reg, rm, _ = modrm(wide, size)
            by = num(u8()) if op < 0xD0 else "cl" if op & 2 else "1"
            return None if reg == 6 else done(SHIFT[reg], f"{rm},{by}")
        if op in (0xC2, 0xCA):
            return done("ret" if op == 0xC2 else "retf", num(u16()))
        if op in (0xC6, 0xC7):
            reg, rm, _ = modrm(wide, size)
            n.imm = u16() if wide else u8()
            return None if reg else done("mov", f"{rm},{num(n.imm)}")
        if op == 0xC8:
            a, b = u16(), u8()
            return done("enter", f"{num(a)},{num(b)}")
        if op == 0xCD:
            n.imm = u8()
            return done("int", f"0x{n.imm:02x}")
        if op in (0xD4, 0xD5):
            v = u8()
            return done("aam" if op == 0xD4 else "aad", "" if v == 10 else num(v))
        if 0xD8 <= op < 0xE0:
            m = data[pos]
            _, rm, _ = modrm(1)
            return done("esc", f"{(op & 7) << 3 | m >> 3 & 7},{rm}")
        if 0xE0 <= op < 0xE4:
            return near(("loopne", "loope", "loop", "jcxz")[op & 3], signed(u8()))
        if 0xE4 <= op < 0xE8:
            n.imm = u8()
            r = "ax" if wide else "al"
            return done("out", f"0x{n.imm:x},{r}") if op & 2 else done("in", f"{r},0x{n.imm:x}")
        if op in (0xE8, 0xE9):
            return near("call" if op == 0xE8 else "jmp", signed(u16(), 16))
        if op == 0xEB:
            return near("jmp", signed(u8()))
        if 0xEC <= op < 0xF0:
            r = "ax" if wide else "al"
            return done("out", f"dx,{r}") if op & 2 else done("in", f"{r},dx")
        if op in (0xF6, 0xF7):
            reg, rm, _ = modrm(wide, size)
            if reg == 1:
                return None
            if reg == 0:
                n.imm = u16() if wide else u8()
                return done("test", f"{rm},{num(n.imm)}")
            return done(("", "", "not", "neg", "mul", "imul", "div", "idiv")[reg], rm)
        if op in (0xFE, 0xFF):
            reg, rm, is_reg = modrm(wide, size)
            if reg < 2:
                return done(("inc", "dec")[reg], rm)
            if op == 0xFE or reg == 7 or (reg in (3, 5) and is_reg):
                return None
            rm = rm.replace("word ", "far " if reg in (3, 5) else "word ")
            return done(("", "", "call", "call", "jmp", "jmp", "push")[reg], rm)
    except IndexError:
        pass
    return None


# ---------------------------------------------------------------- names

GRAPHICS = """Set Screen Mode|Get Screen Mode|Set Transfer Mode|Get Transfer Mode
Set Destination Buffer|Get Destination Buffer|Set Write Mask|Get Write Mask|BLT Copy|BLT Copy Word
Set Palette|Get Palette|BLT Polypoint|BLT Polyline|Get Buffer Info|Set Display Int Address
Get Display Int Address|Switch Active Buffer|Set Collision Pattern|Get Collision Pattern
Set Clip Rectangle|Get Clip Rectangle|Set Collision/Clip/Done Detect|Get Collision/Clip/Done Detect
GCP Wait|BLT Polygon|BLT Filled Ellipses|BLT Hollow Ellipses|Save GCP|Restore GCP|Fill Dest Buffer
Set Font Pointer|Get Font Pointer|BLT String|Set Param Block Mode|Get Param Block Mode
Get GCP Status|Get Char Bitmap Address|Get BLT Memory Bounds""".replace("\n", "|").split("|")
GENERAL = """Write TTY String|Write TTY String w/ Attributes|Set Display Device|Set Screen Position
Get Screen Position|Set Cursor Shape|Set Display Sync Features|Set Display Interrupt
Enable Wake-up/Alarm|Get Wake-up/Alarm Status|Set Clock Status|Get Clock Status|Read Time|Set Time
Read Date|Set Date|Read Alarm|Set Alarm|Set Alarm Int||ROM/RAM Cart Status|RAM Cart Format
RAM Cart Get Entry|RAM Cart Put Entry|RAM Cart Read|RAM Cart Write|RAM Cart Delete Block|||||
Joystick/Mouse I/O|Get Module ID Table|Set Power Off|Set LEDs|Print String|Set Sound Mode
Set Sound Registers|Sound Data|Stereo Module Check|RS-232 Send Character|RS-232 Get Character
RS-232 Send String|RS-232 Get Buffer Status|RS-232 Set Input Buffer|RS-232 Set Output Buffer
RS-232 Set Comm Control|RS-232 Get Comm Control|RS-232 Get Modem Status|RS-232 Set Comm Break
Set Auxiliary Output Port|Set Module Int|Set System Timer Rate|Get System Timer Rate
Enable/Disable Beeper|Get Beeper Enabled|Sound Beeper""".replace("|\n", "|").replace("\n", "|").split("|")
INTS = {0x05: "Print Screen", 0x10: "PC video", 0x11: "PC equipment list", 0x12: "PC memory size",
        0x13: "PC disk", 0x14: "PC serial", 0x15: "PC cassette", 0x16: "PC keyboard",
        0x17: "PC printer", 0x18: "PC ROM BASIC", 0x19: "PC bootstrap", 0x1A: "PC time of day",
        0x1B: "Ctrl-Break", 0x1C: "PC timer tick", 0x20: "DOS exit", 0x21: "DOS",
        0x27: "DOS stay resident", 0x33: "mouse driver"}
PORTS = [(0x8040, 0x8043, "I/O trap data"), (0x8044, 0x8047, "I/O trap enable"),
         (0x8048, 0x804B, "I/O trap interrupt clear"), (0x804C, 0x804F, "I/O trap disable"),
         (0x8050, 0x8053, "floppy control"),
         (0x8054, 0x8057, "floppy DMA data"), (0x8058, 0x805B, "floppy DMA count"),
         (0x805C, 0x805F, "floppy interrupt clear"),
         (0x8060, 0x8061, "floppy controller status"), (0x8062, 0x8063, "floppy controller data"),
         (0x8080, 0x81FF, "expansion modules"), (0x8280, 0x8283, "System MCU"),
         (0x82A0, 0x82A3, "sound chip"), (0x8300, 0x8301, "GCP go"),
         (0x8320, 0x8323, "VDP"), (0x8340, 0x8341, "GCP interrupt clear"),
         (0xFF20, 0xFF3F, "80186 interrupt controller"), (0xFF50, 0xFF67, "80186 timers"),
         (0xFFA0, 0xFFA9, "80186 chip selects"), (0xFFC0, 0xFFCB, "80186 DMA 0"),
         (0xFFD0, 0xFFDB, "80186 DMA 1"),
         (0x20, 0x21, "PC interrupt controller"), (0x40, 0x43, "PC timer"),
         (0x60, 0x60, "PC keyboard data"), (0x61, 0x61, "PC speaker/keyboard control"),
         (0x3D4, 0x3D5, "PC CGA CRTC"), (0x3D8, 0x3DA, "PC CGA"), (0x3F2, 0x3F7, "PC floppy"),
         (0x3F8, 0x3FF, "PC COM1"), (0x201, 0x201, "PC joystick")]


def port_name(p):
    return next((name for lo, hi, name in PORTS if lo <= p <= hi), "")


def int_name(vector, ah):
    table = {0xEF: ("Mindset graphics", GRAPHICS), 0xEE: ("Mindset", GENERAL)}.get(vector)
    if table:
        if ah is None:
            return table[0] + " BIOS"
        name = table[1][ah] if ah < len(table[1]) else ""
        return f"{table[0]} {ah:02X}h" + (f": {name}" if name else "")
    name = INTS.get(vector, "")
    return f"{name}, AH={ah:02X}h" if name and ah is not None and vector != 0x20 else name


# ---------------------------------------------------------------- program

class Program:
    """An image in memory: `start` is the linear address of data[0], `seg` its usual segment."""

    def __init__(self, data, start, seg, entries, kind=""):
        self.data, self.start, self.seg, self.kind = data, start, seg, kind
        self.entries = list(entries)              # (segment, offset)
        self.code, self.refs = {}, {}             # linear -> (segment, Insn); linear -> [(from, how)]
        self.names, self.comments = {}, {}
        self.tables, self.sizes = [], {}          # jump tables to follow; known entry counts
        self.followed = set()
        self.owner = {}                           # linear -> start of the instruction covering it

    def linear(self, seg, off):
        return (seg * 16 + (off & 0xFFFF)) & 0xFFFFF

    def inside(self, lin):
        return self.start <= lin < self.start + len(self.data)

    def addr(self, lin, seg=None):
        seg = self.seg if seg is None else seg
        off = lin - seg * 16
        if not 0 <= off < 0x10000:
            seg = lin >> 4 & 0xF000
            off = lin - seg * 16
        return f"{seg:04X}:{off:04X}"

    def ref(self, to, frm, how):
        if self.inside(to):
            self.refs.setdefault(to, []).append((frm, how))

    def trace(self, everything=False):
        """Follow the code from every entry point."""
        todo = [(s, o) for s, o in reversed(self.entries)]
        self.follow(todo)
        while self.tables:
            self.follow_table(*self.tables.pop(0))
        if everything:
            pos = 0
            while pos < len(self.data):
                lin = self.start + pos
                if lin not in self.owner:
                    self.follow([(self.seg, lin - self.seg * 16)])
                pos += 1

    def follow_table(self, seg, table):
        """Follow a list of code offsets used by jmp/call [cs:reg+table], as far as it seems to go."""
        if self.linear(seg, table) in self.followed:
            return
        self.followed.add(self.linear(seg, table))
        first = 0x10000                           # the list ends before any code it points to
        for i in range(self.sizes.get(self.linear(seg, table), 256)):
            at = self.linear(seg, table + i * 2)
            if at in self.owner or table + i * 2 >= first or not self.inside(at + 1) \
                    or (i and at in self.refs):
                break
            off = struct.unpack_from("<H", self.data, at - self.start)[0]
            to = self.linear(seg, off)
            if not off or not self.inside(to) or not decode(self.data, to - self.start, off):
                break
            if off > table:
                first = min(first, off)
            self.ref(to, at, "table")
            self.follow([(seg, off)])

    def follow(self, todo):
        while todo:
            seg, off = todo.pop()
            lin = self.linear(seg, off)
            while self.inside(lin) and lin not in self.owner:
                n = decode(self.data, lin - self.start, off)
                span = range(lin, lin + (n.size if n else 0))
                if not n or any(a in self.owner for a in span):
                    break
                self.code[lin] = (seg, n)
                for a in span:
                    self.owner[a] = lin
                if n.target is not None:
                    tseg, toff = n.target if n.far else (seg, n.target)
                    to = self.linear(tseg, toff)
                    how = n.name.split()[-1]
                    self.ref(to, lin, how if how in ("call", "jmp") else "jump")
                    if self.inside(to):
                        todo.append((tseg, toff))
                if n.mem and n.mem[0] == "cs":
                    self.ref(self.linear(seg, n.mem[1]), lin, "data")
                m = n.name in ("call", "jmp") and re.fullmatch(
                    r"word \[(?:cs:%s)\w\w(?:\+\w\w)?\+(0x\w+|\d)\]" % ("|" if self.kind == "com" else ""), n.args)
                if m and int(m[1], 0):
                    table = int(m[1], 0)
                    self.ref(self.linear(seg, table), lin, "data")
                    self.tables.append((seg, table))
                if n.name.split()[-1] in ENDS or self.exits(n, lin - self.start):
                    break
                off = (off + n.size) & 0xFFFF
                lin = self.linear(seg, off)

    def exits(self, n, pos):
        """Does INT 21h at this place end the program? (MOV AH,4Ch or MOV AX,4Cxxh right before it)"""
        before = self.data[max(0, pos - 3):pos]
        return n.name == "int" and n.imm == 0x21 and before[-1:] == b"\x4C" and (
            before[-2:-1] == b"\xB4" or before[:1] == b"\xB8")

    def name_of(self, lin):
        if lin in self.names:
            return self.names[lin]
        hows = {how for _, how in self.refs.get(lin, ())}
        if lin in self.code and hows:
            return ("sub_" if hows & {"call", "table"} else "loc_") + f"{(lin - self.seg * 16) & 0xFFFFF:04X}"
        return ""

    def listing(self, lo=None, hi=None):
        """Yield text lines for linear addresses lo..hi."""
        lo = self.start if lo is None else lo
        hi = self.start + len(self.data) if hi is None else hi
        lin, regs = self.owner.get(lo, lo), {}
        while lin < hi:
            name = self.name_of(lin)
            if name:
                regs = {}
                yield ""
                callers = [f for f, how in self.refs.get(lin, ()) if how in ("call", "jmp", "jump")]
                seen = ", ".join(self.addr(f) for f in callers[:4])
                more = f" and {len(callers) - 4} more" if len(callers) > 4 else ""
                yield f"{name}:" + (f"    ; from {seen}{more}" if seen else "")
            if lin in self.code:
                seg, n = self.code[lin]
                raw = self.data[lin - self.start:lin - self.start + n.size]
                args, note = n.args, self.explain(n, regs)
                if n.target is not None:
                    tseg, toff = n.target if n.far else (seg, n.target)
                    args = self.name_of(self.linear(tseg, toff)) or args
                note = "; ".join(t for t in (self.comments.get(lin, ""), note) if t)
                line = f"{self.addr(lin, seg)}  {raw.hex().upper():<14} {n.name:<6} {args}"
                yield f"{line:<56} ; {note}" if note else line.rstrip()
                self.learn(n, regs)
                lin += n.size
                continue
            end = lin + 1
            while end < hi and end not in self.code and not self.name_of(end) \
                    and end not in self.comments:
                end += 1
            if lin in self.comments:
                yield f"; {self.comments[lin]}"
            yield from self.data_lines(lin, end)
            lin, regs = end, {}

    def data_lines(self, lin, end):
        blob = self.data[lin - self.start:end - self.start]
        pos = 0
        for m in re.finditer(rb"([\x00\xff])\1{15,}|[ -~]{6,}", blob):
            yield from self.db(lin + pos, blob[pos:m.start()])
            chunk = m.group()
            if m.group(1):
                yield f"{self.addr(lin + m.start())}  times {len(chunk)} db 0x{chunk[0]:02x}"
            else:
                for i in range(0, len(chunk), 60):
                    part = chunk[i:i + 60].decode("ascii")
                    quote = "'" if '"' in part else '"'
                    if quote in part:
                        yield from self.db(lin + m.start() + i, chunk[i:i + 60])
                    else:
                        yield f"{self.addr(lin + m.start() + i)}  db {quote}{part}{quote}"
            pos = m.end()
        yield from self.db(lin + pos, blob[pos:])

    def db(self, lin, blob):
        for i in range(0, len(blob), 12):
            yield f"{self.addr(lin + i)}  db " + ",".join(f"0x{v:02x}" for v in blob[i:i + 12])

    def explain(self, n, regs):
        if n.name == "int":
            return int_name(n.imm, regs.get("ah"))
        if n.name in ("in", "out"):
            p = regs.get("dx") if "dx" in n.args.split(",") else n.imm
            if p is not None:
                name = port_name(p)
                return f"port 0x{p:x}" + (f": {name}" if name else "")
        return ""

    @staticmethod
    def learn(n, regs):
        """Remember constants loaded into AH and DX until something may change them."""
        dest = n.args.split(",")[0]
        name = n.name.split()[-1]
        if name in ("call", "int", "popa"):
            regs.clear()
        elif name == "mov" and n.imm is not None and dest in ("ax", "ah", "dx"):
            regs["dx" if dest == "dx" else "ah"] = n.imm >> 8 if dest == "ax" else n.imm
        elif name in ("cmp", "test", "push", "out"):
            pass
        elif name == "in" or name.startswith("lods"):
            if n.args.startswith("ax") or name == "lodsw":
                regs.pop("ah", None)
        elif name in ("inc", "dec") and dest == "dx" and "dx" in regs:
            regs["dx"] = (regs["dx"] + (1 if name == "inc" else -1)) & 0xFFFF
        elif name in ("add", "sub") and dest == "dx" and "dx" in regs and n.imm is not None:
            step = signed(n.imm) if n.size == 3 else n.imm
            regs["dx"] = (regs["dx"] + (step if name == "add" else -step)) & 0xFFFF
        else:
            both = n.args.split(",") if name == "xchg" else [dest]
            if {"ax", "ah"} & set(both) or name in ("mul", "imul", "div", "idiv", "cbw", "aam",
                                                    "aad", "aaa", "aas", "lahf"):
                regs.pop("ah", None)
            if {"dx", "dl", "dh"} & set(both) or name in ("mul", "imul", "div", "idiv", "cwd"):
                regs.pop("dx", None)


# ---------------------------------------------------------------- loading

NOTES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bios_notes")


def parse_addr(text, seg):
    m = re.fullmatch(r"(?:([0-9A-Fa-f]{1,4}):)?(?:0x)?([0-9A-Fa-f]{1,4})h?", text)
    if not m:
        raise ToolError(f"{text}: write addresses in hexadecimal, such as F800:14D0 or 14D0")
    return int(m[1], 16) if m[1] else seg, int(m[2], 16)


def bios_of(data):
    """The BIOS inside a boot.rom, or the data itself if it is a bare BIOS dump."""
    size = {0x9800: 0x8000, 0x11800: 0x10000, 0x8000: 0x8000, 0x10000: 0x10000}.get(len(data))
    if size and 0xEA in data[size - 16:size]:          # the reset code ends in a far jump
        return data[:size]
    return None


def load(data, name, base=None):
    if base:
        seg, off = base
        return Program(data, seg * 16 + off, seg, [], "raw")
    if data[:2] in (b"MZ", b"ZM"):
        if len(data) < 28:
            raise ToolError(f"{name}: damaged .EXE")
        last, pages, nrel, head, _, _, _, _, _, ip, cs, table = struct.unpack_from("<12H", data, 2)
        size = pages * 512 - (512 - last if last else 0)
        image, load_seg = bytearray(data[head * 16:size]), 0x1000
        for i in range(nrel):
            if table + i * 4 + 4 > len(data):
                raise ToolError(f"{name}: damaged .EXE")
            off, seg = struct.unpack_from("<HH", data, table + i * 4)
            at = (seg * 16 + off + (load_seg << 4) & 0xFFFFF) - (load_seg << 4)
            if not 0 <= at <= len(image) - 2:
                raise ToolError(f"{name}: damaged .EXE")
            struct.pack_into("<H", image, at, (struct.unpack_from("<H", image, at)[0]
                                              + load_seg) & 0xFFFF)
        entry = ((load_seg + cs) & 0xFFFF, ip)
        return Program(bytes(image), load_seg * 16, load_seg, [entry], "exe")
    bios = bios_of(data)
    if bios:
        start = 0x100000 - len(bios)
        prog = Program(bios, start, start >> 4, [(0xFFFF, 0)], "bios")
        prog.names[0xFFFF0] = "reset"
        notes = os.path.join(NOTES, f"{zlib.crc32(bios):08x}.txt")
        if os.path.exists(notes):
            read_notes(prog, notes)
        return prog
    if name.lower().endswith(".com"):
        if len(data) > 0xFF00:
            raise ToolError(f"{name} is too big for a .COM file")
        return Program(data, 0x100, 0, [(0, 0x100)], "com")
    raise ToolError(f"{name} is not a .com, .exe or complete BIOS; say where it loads with --base, "
                    "such as --base 8000:0")


def read_notes(prog, path):
    """Lines of `SEG:OFF [code|data|table N] name ; comment`. `code` marks a starting point and
    `table N` a list of N code offsets."""
    with open(path, encoding="utf-8") as f:
        for at, line in enumerate(f, 1):
            m = re.fullmatch(r"([0-9A-Fa-f]{1,4}:[0-9A-Fa-f]{1,4})(?:\s+(code|data|table \d+))?"
                             r"(?:\s+([\w.]+))?\s*(?:;\s*(.*))?", line.strip())
            if not m:
                if line.strip() and not line.lstrip().startswith((";", "#")):
                    raise ToolError(f"{path} line {at}: expected "
                                    "ADDRESS [code|data|table N] name ; comment")
                continue
            seg, off = parse_addr(m[1], prog.seg)
            lin = prog.linear(seg, off)
            if m[2] == "code":
                prog.entries.append((seg, off))
            elif m[2] and m[2].startswith("table"):
                prog.sizes[lin] = int(m[2].split()[1])
                prog.tables.append((seg, off))
            if m[3]:
                prog.names[lin] = m[3]
            if m[4]:
                prog.comments[lin] = m[4]


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("file")
    p.add_argument("-o", "--output", help="write the listing to a file")
    p.add_argument("--base", metavar="SEG:OFF", help="treat the file as raw memory loaded here")
    p.add_argument("--entry", metavar="ADDR", action="append", default=[],
                   help="another place where code starts (can be repeated)")
    p.add_argument("--all", action="store_true", help="decode everything as code")
    p.add_argument("--at", metavar="ADDR", help="start the listing here")
    p.add_argument("--lines", type=int, help="stop after this many lines")
    p.add_argument("--refs", metavar="ADDR", help="list what refers to an address")
    p.add_argument("--notes", metavar="FILE",
                   help="names and comments: ADDRESS [code|data|table N] name ; comment")
    a = p.parse_args()
    with open(a.file, "rb") as f:
        data = f.read()
    if not data:
        raise ToolError(f"{a.file} is empty")
    prog = load(data, a.file, parse_addr(a.base, 0) if a.base else None)
    if a.notes:
        read_notes(prog, a.notes)
    for text in a.entry:
        prog.entries.append(parse_addr(text, prog.seg))
    at = parse_addr(a.at, prog.seg) if a.at else None
    if at and not prog.inside(prog.linear(*at)):
        raise ToolError(f"{a.at} is outside this file")
    if prog.kind == "raw" and not prog.entries:
        prog.entries.append(at or (prog.seg, prog.start - prog.seg * 16))
    prog.trace(a.all)
    if at and prog.linear(*at) not in prog.owner:
        prog.follow([at])
    if a.refs:
        lin = prog.linear(*parse_addr(a.refs, prog.seg))
        lines = [f"{prog.addr(f)}  {how:<5} {prog.code[f][1].text if f in prog.code else ''}".rstrip()
                 for f, how in sorted(prog.refs.get(lin, ()))]
        word = struct.pack("<H", (lin - prog.seg * 16) & 0xFFFF)
        for m in re.finditer(b"(?=" + re.escape(word) + b")", prog.data):
            at = prog.start + m.start()
            own = prog.owner.get(at)
            if own is None and at not in {f for f, _ in prog.refs.get(lin, ())}:
                lines.append(f"{prog.addr(at)}  same number in data")
            elif own is not None and prog.code[own][1].target is None:
                lines.append(f"{prog.addr(own)}  same number in: {prog.code[own][1].text}")
        lines = lines or ["nothing found"]
    else:
        lines = itertools.islice(prog.listing(prog.linear(*at) if at else None), a.lines)
    if a.output:
        with open(a.output, "w", encoding="ascii", errors="replace") as f:
            f.writelines(line + "\n" for line in lines)
        print(f"wrote {a.output}: {len(prog.code)} instructions, "
              f"{len(prog.owner) * 100 // len(prog.data)}% of the bytes are code")
    else:
        for line in lines:
            print(line)


if __name__ == "__main__":
    try:
        run(main)
    except BrokenPipeError:
        os._exit(0)
