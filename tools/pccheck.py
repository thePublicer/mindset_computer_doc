#!/usr/bin/env python3
"""Look through PC programs for things that a Mindset cannot do.

  pccheck.py GAME.EXE EDIT.COM         check programs
  pccheck.py disk.img other.imd        check every program on a disk, or a disk that starts itself
  pccheck.py -v GAME.EXE               also list all the places in the program

It reads the code without running it. Code that is packed or built while the program runs stays
hidden, and code that is found may never be used, so take the answer as a hint. The reasons are
explained in docs/pc-compatibility.md.
"""
import argparse
import collections
import os
import re

import disasm
import imd
import makedisk
from mindset import ToolError, run

STOP, LIMIT, NOTE = "problem", "limit", "note"
HARDWARE = {0x0A: "the memory refresh", 0x0D: "the screen", 0x0E: "the screen"}
# name: (how bad, what to say). gameloader.py helps with the ones in LOADER.
RULES = {
    "keyboard": (STOP, "takes over interrupt 0Fh, which brings the Mindset's keyboard"),
    "hardware": (STOP, "takes over interrupts that the Mindset's own hardware uses"),
    "version": (STOP, "asks for one version of DOS, 3 or later; on 2.11 it stops or hangs"),
    "int2f": (STOP, "calls INT 2Fh, which DOS 2.11 leaves empty; such programs hang"),
    "rombasic": (STOP, "needs the BASIC in the IBM PC's ROM, which the Mindset does not have"),
    "serial": (LIMIT, "takes over interrupts 0Bh or 0Ch for a serial port; the Mindset needs these itself"),
    "timer": (LIMIT, "ends its own timer interrupt at port 20h; a disk read can then stop the timer"),
    "floppy": (STOP, "drives the PC's floppy or DMA controller directly"),
    "disk": (STOP, "drives a PC hard disk controller directly"),
    "clock": (LIMIT, "reads the PC's timer chip, which always gives 0"),
    "joystick": (LIMIT, "reads the PC joystick port; use the keyboard instead"),
    "crtc": (LIMIT, "sets up the CGA's screen controller; special modes and scrolling will not work"),
    "mode": (LIMIT, "sets a screen mode that the Mindset does not have"),
    "retrace": (NOTE, "watches port 3DAh; it may crawl, run too fast or, on BIOS 1.07, garble its text"),
    "mask": (NOTE, "uses the PC's interrupt mask, which has no effect"),
    "mono": (NOTE, "knows monochrome cards; choose CGA if it asks"),
    "ega": (NOTE, "knows EGA or VGA cards; choose CGA if it asks"),
    "sound": (NOTE, "knows sound cards; choose the PC speaker if it asks"),
    "dos3": (NOTE, "uses functions of DOS 3 or later"),
    "mouse": (NOTE, "can use a mouse, if a mouse driver is loaded"),
    "ems": (NOTE, "can use expanded memory, which the Mindset does not have"),
}
LOADER = {"keyboard", "hardware", "serial", "timer"}
PACKERS = [(b"Packed file is corrupt", "EXEPACK"), (b"LZ09", "LZEXE"), (b"LZ91", "LZEXE"),
           (b"PKLITE", "PKLITE"), (b"diet", "DIET")]
WIDE = {"ax": ("al", "ah"), "bx": ("bl", "bh"), "cx": ("cl", "ch"), "dx": ("dl", "dh")}
INDEX = ("si", "di", "bp", "sp")
CLOBBER = {"mul": "ax dx", "imul": "ax dx", "div": "ax dx", "idiv": "ax dx", "cbw": "ax", "cwd": "dx",
           "lodsb": "al si", "lodsw": "ax si", "stosb": "di", "stosw": "di", "xlatb": "al",
           "aam": "ax", "aad": "ax", "aaa": "ax", "aas": "ax", "daa": "al", "das": "al", "lahf": "ah",
           "popa": "ax bx cx dx si di bp", "loop": "cx", "movsb": "si di", "movsw": "si di"}


def late_dos(ax):
    """Is this a version 3 to 6 of DOS, as INT 21h gives it or with its bytes swapped?"""
    minors = (0, 1, 10, 20, 21, 22, 30, 31, 40)
    low, high = ax & 0xFF, ax >> 8
    return 3 <= low <= 6 and high in minors or 3 <= high <= 6 and low in minors


class State:
    """What is known about the registers while reading a stretch of code from top to bottom."""

    def __init__(self):
        self.r, self.pushed = {}, None

    def get(self, name):
        if name in WIDE:
            low, high = (self.r.get(p) for p in WIDE[name])
            return None if low is None or high is None else high << 8 | low
        return self.r.get(name)

    def set(self, name, value):
        if name in WIDE:
            for part, v in zip(WIDE[name], (None, None) if value is None else (value & 255, value >> 8)):
                self.set(part, v)
        elif value is None:
            self.r.pop(name, None)
        else:
            self.r[name] = value

    def known(self, name):
        return name in WIDE or name in INDEX or name in ("ds", "es", "ss") or name[1:] in ("l", "h")

    def step(self, n):
        name = n.name.split()[-1]
        args = n.args.split(",") if n.args else []
        dest = args[0] if args else ""
        pushed, self.pushed = self.pushed, None
        if name == "call":
            self.r = {}
        elif name == "int":
            self.r = {k: v for k, v in self.r.items() if k in ("ds", "es", "ss")}
        elif name == "push":
            self.pushed = n.imm if n.imm is not None else self.get(dest)
        elif name == "pop":
            self.set(dest, pushed) if self.known(dest) else None
        elif name in CLOBBER:
            for reg in CLOBBER[name].split():
                self.set(reg, None)
        elif name in ("lds", "les"):
            self.set(dest, None)
            self.set(name[1:], None)
        elif name == "xchg" and len(args) == 2:
            a, b = self.get(args[0]), self.get(args[1])
            for reg, v in ((args[0], b), (args[1], a)):
                if self.known(reg):
                    self.set(reg, v)
        elif name in ("cmp", "test", "out") or not self.known(dest):
            pass
        elif name == "mov":
            self.set(dest, n.imm if n.imm is not None else self.get(args[1]))
        elif name in ("xor", "sub") and len(args) == 2 and args[0] == args[1]:
            self.set(dest, 0)
        elif name in ("inc", "dec", "add", "sub") and self.get(dest) is not None \
                and (name in ("inc", "dec") or n.imm is not None):
            step = 1 if n.imm is None else n.imm
            size = 0xFFFF if dest in WIDE or dest in INDEX else 0xFF
            self.set(dest, self.get(dest) + (step if name in ("inc", "add") else -step) & size)
        else:
            self.set(dest, None)

    def written(self, n):
        """The linear address that an instruction writes to, if it is known."""
        name = n.name.split()[-1]
        if name in ("stosw", "stosb"):
            seg, off = self.get("es"), self.get("di")
        elif name in ("mov", "xchg", "pop"):
            m = re.match(r"(?:word |byte )?\[(?:(\w\w):)?(?:(bx|si|di)\+?)?(0x\w+|\d+)?\]", n.args)
            if not m:
                return None
            seg = self.get(m[1] or "ds")
            off = (self.get(m[2]) if m[2] else 0)
            off = None if off is None else off + int(m[3] or "0", 0)
        else:
            return None
        return None if seg is None or off is None else seg * 16 + off


class Scan:
    """Findings in one program: rule -> addresses, for followed code and for the rest."""

    def __init__(self):
        self.sure, self.maybe = collections.defaultdict(list), collections.defaultdict(list)
        self.vectors, self.eoi, self.latched = {False: {}, True: {}}, {False: [], True: []}, None
        self.asked, self.empty_2f, self.basic = 0, True, {False: [], True: []}
        self.dma, self.calls, self.packer = {False: {}, True: {}}, {False: 0, True: 0}, None

    def add(self, rule, at, sure):
        (self.sure if sure else self.maybe)[rule].append(at)

    def vector(self, number, at, sure):
        self.vectors[sure].setdefault(number, at)
        if number == 0x0F:
            self.add("keyboard", at, sure)
        elif number in HARDWARE:
            self.add("hardware", at, sure)
        elif number in (0x0B, 0x0C):
            self.add("serial", at, sure)

    def program(self, prog, everything=True, trust=False):
        """Read followed code first, then whatever else looks like code."""
        prog.trace()
        followed = set(prog.code)
        if everything:
            prog.trace(everything=True)
        for part in (True, False):
            state, end = State(), None
            for lin in sorted(prog.code):
                if (lin in followed) != part:
                    continue
                n = prog.code[lin][1]
                hows = {how for _, how in prog.refs.get(lin, ())}
                if lin != end or hows & {"call", "table"}:
                    state = State()
                    self.latched, self.asked = None, 0
                self.look(n, state, prog.addr(lin), part or trust, exact=part)
                state.step(n)
                end = lin + n.size
        if not self.empty_2f:
            self.sure.pop("int2f", None)
        for sure in (True, False):
            if len(self.basic[sure]) > 2:
                self.add("rombasic", self.basic[sure][0], sure)
            if 8 in self.vectors[sure] and self.eoi[sure]:
                self.add("timer", self.eoi[sure][0], sure)
            if len(self.dma[sure]) == 3:            # mask, mode and flip-flop: a real DMA setup
                self.add("floppy", self.dma[sure][0x0A], sure)

    def look(self, n, s, at, sure, exact):
        """exact: this is certainly code. Elsewhere, believe only what data rarely looks like."""
        name = n.name.split()[-1]
        ah, al = s.get("ah"), s.get("al")
        if self.asked:
            self.asked -= 1
            if name == "cmp" and n.args.startswith("ax,") and n.imm is not None and late_dos(n.imm):
                self.add("version", at, sure)
        if 0xF600 in (n.imm, n.far and n.target[0]) and name in ("mov", "jmp", "call"):
            self.basic[sure].append(at)
        if name == "int":
            if ah is None and not exact:
                return
            v = n.imm
            if v in (0xEE, 0xEF):
                self.calls[exact] += exact or ah < 0x40
            elif v == 0x21 and ah in (0x25, 0x35) and al is not None:
                if al == 0x2F:
                    self.empty_2f = False       # it looks first, or answers the calls itself
                elif ah == 0x25:
                    self.vector(al, at, sure)
            elif v == 0x21 and ah == 0x30:
                self.asked = 12                 # the version is looked at soon after
            elif v == 0x21 and ah is not None and 0x59 <= ah <= 0x6C:
                self.add("dos3", at, sure)
            elif v == 0x10 and ah == 0 and al is not None and al & 0x7F > 7:
                self.add("mode", at, sure)
            elif v == 0x10 and ah is not None and 0x10 <= ah <= 0x1C:
                self.add("ega", at, sure)
            elif exact and v in (0x2F, 0x33, 0x67):
                self.add({0x2F: "int2f", 0x33: "mouse", 0x67: "ems"}[v], at, sure)
        elif name in ("in", "out"):
            by_dx = "dx" in n.args.split(",")
            port = s.get("dx") if by_dx else n.imm
            if port is not None:
                self.port(port, name == "in", al, at, sure, exact or by_dx)
        else:
            where = s.written(n)
            if where is not None and 0 < where < 0x400 and not where & 1:
                self.vector(where >> 2, at, sure)

    def port(self, p, reading, al, at, sure, exact):
        rule = None
        if p == 0x20:
            if not reading and al == 0x20:
                self.eoi[sure].append(at)
        elif p == 0x43:
            self.latched = al
        elif p in (0x40, 0x41, 0x42) and reading:
            rule = "clock" if exact or self.latched is not None else None
        elif p == 0x3DA:
            rule = "retrace" if reading else None
        elif p == 0x201:
            rule = "joystick"
        elif p == 0x3D4 and not reading:
            rule = "crtc" if al is not None and (al < 0x0A or al in (0x0C, 0x0D)) else None
        elif 0x3B4 <= p <= 0x3BB:
            rule = "mono"
        elif 0x3C0 <= p <= 0x3CF:
            rule = "ega"
        elif 0x3F0 <= p <= 0x3F7:
            rule = "floppy"
        elif 0x0A <= p <= 0x0C and not reading:
            self.dma[sure].setdefault(p, at)
        elif 0x320 <= p <= 0x323 or 0x1F0 <= p <= 0x1F7:
            rule = "disk"
        elif p in (0x388, 0x389) or 0x220 <= p <= 0x22F:
            rule = "sound"
        elif p == 0x21 and exact:
            rule = "mask"
        elif 0x8000 <= p < 0x8400 and disasm.port_name(p):
            self.calls[exact] += 1
        if rule:
            self.add(rule, at, sure)

    @property
    def mindset(self):
        return self.calls[True] > 0 or self.calls[False] > 2    # stray bytes can look like one

    def verdict(self, own_disk=False):
        if self.mindset:
            return "made for the Mindset, or knows it"
        bad = {RULES[r][0] for r in self.sure}
        if own_disk:
            return ("starts from its own disk and needs help: "
                    + ("try gameloader.py" if set(r for r in self.sure if RULES[r][0] == STOP) <= LOADER
                       else "gameloader.py cannot solve everything below"))
        if STOP in bad:
            return "probably does not run"
        if STOP in {RULES[r][0] for r in self.maybe}:
            return "may not run"
        return "runs with limits" if LIMIT in bad else "nothing found against it"

    def lines(self, verbose=False):
        out = []
        for rule, (level, text) in RULES.items():
            found = self.sure.get(rule) or self.maybe.get(rule)
            if not found or (self.mindset and level != NOTE):
                continue
            if rule == "hardware":
                sure = bool(self.sure.get(rule))
                numbers = [v for v in sorted(self.vectors[sure]) if v in HARDWARE]
                text += " (" + ", ".join(f"{v:02X}h: {HARDWARE[v]}" for v in numbers) + ")"
            hint = "" if self.sure.get(rule) else " (perhaps: in bytes that may not be code)"
            shown = found if verbose else found[:1]
            more = f" and {len(found) - 1} more" if len(found) > len(shown) else ""
            out.append(f"  {level:<8} {text}{hint}\n{'':11}at {', '.join(shown)}{more}")
        if self.packer:
            out.append(f"  {NOTE:<8} packed with {self.packer}: most of the program cannot be seen")
        return out


def check_program(data, name):
    scan = Scan()
    if data[3:12] == b"Converted" and data[16:18] == b"MZ":
        data, name = data[16:], "inside " + name    # Microsoft made this .COM out of an .EXE
    prog = disasm.load(data, name)
    scan.packer = next((who for mark, who in PACKERS if mark in data[:0x400] or
                        (who == "EXEPACK" and mark in data)), None)
    scan.program(prog)
    return scan


def check_boot_disk(data):
    """A disk without MS-DOS files: the boot sector, then everything else on the disk."""
    scan, blob = Scan(), data
    if imd.is_imd(data):
        blob = b"".join(sectors[n] or b"" for _, _, _, sectors, _, _ in imd.tracks(data)
                        for n in sorted(sectors))
    if len(set(blob[:512])) < 8:
        raise ToolError("the first sector is empty, so nothing starts from this disk")
    size = 0xF000
    for at in range(0, len(blob), size):
        entries = [(0, 0x100)] if at == 0 else []
        scan.program(disasm.Program(blob[at:at + size], 0x100, 0, entries, "disk"), trust=True)
    return scan


def programs(data):
    """[(name, contents)] of the programs on an MS-DOS disk, or None if it is not one."""
    try:
        img = imd.decode(data)[0] if imd.is_imd(data) else data
        files = [(path, body) for path, _, is_dir, body in makedisk.read(img) if not is_dir]
    except ToolError:
        return None
    return [(p, b) for p, b in files if p.upper().endswith((".COM", ".EXE"))]


def report(name, scan, verbose, own_disk=False):
    print(f"{name}: {scan.verdict(own_disk)}")
    for line in scan.lines(verbose):
        print(line)


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("files", nargs="+", help=".com and .exe programs, .img and .imd disks")
    p.add_argument("-v", "--verbose", action="store_true", help="list every place that was found")
    a = p.parse_args()
    failed = False
    for path in a.files:
        with open(path, "rb") as f:
            data = f.read()
        name = os.path.basename(path)
        if name.lower().endswith((".com", ".exe")):
            todo = [(name, data)]
        elif not imd.is_imd(data) and len(data) not in imd.FORMATS:
            raise ToolError(f"{path} is not a .com, .exe, .img or .imd file")
        else:
            todo = programs(data)
            if todo is None:
                report(name, check_boot_disk(data), a.verbose, own_disk=True)
                continue
            print(f"{name}: an MS-DOS disk with {len(todo)} program(s)")
        for title, body in todo:
            try:
                report(title, check_program(body, title), a.verbose)
            except ToolError as e:
                print(f"{title}: cannot be checked ({e})")
                failed = True
    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    run(main)
