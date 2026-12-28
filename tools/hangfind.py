#!/usr/bin/env python3
"""Find out where a program hangs, and what it waits for.

  hangfind.py GAME.EXE --bios boot.rom --dos dos.imd              run it and explain what happens
  hangfind.py LIST.COM --args a.txt --with a.txt ...              with an argument and a file
  hangfind.py GEMVDI --disk gem.img ...                           a program on a disk image

It runs the program in Mindset_Rust, from a copy of your MS-DOS start-up disk and with no window.
A first run shows where the program ends up. If that is a hang, a second run writes down every
instruction from the start, to find the last step before it. Your disks are not changed.
"""
import argparse
import collections
import os
import re
import shutil
import subprocess
import tempfile
import time

import disasm
import makedisk
import unpack
from mindset import ToolError, run

START, END = 0x9000, 0x9002                 # ports without a chip, by which our helpers report
# wait for a key, then report the segment that the next program will get as well
HELPER_START = bytes.fromhex("B400 CD16 BA0090 8CC8 EF C3")
HELPER_END = bytes.fromhex("BA0290 EF EBFE")
TAIL = 8                                    # frames that show the final state
SETTLED = 200000                            # so many steps without anything new are enough
LINE = re.compile(rb"([0-9A-F]{5}) AX=(\w+) BX=(\w+) CX=(\w+) DX=(\w+) SP=(\w+) BP=(\w+) SI=(\w+) "
                  rb"DI=(\w+) DS=(\w+) ES=(\w+) SS=(\w+) CS:IP=(\w+):(\w+) F=(\w+)")
REGS = "ax bx cx dx sp bp si di ds es ss cs ip flags".split()
KNOWN = {0x417: "the shift keys", 0x41A: "the next key to read", 0x41C: "the place for the next key",
         0x449: "the screen mode", 0x46C: "the clock count", 0x46E: "the clock count"}


class Step:
    """One line of the emulator's log: the registers before an instruction."""

    def __init__(self, line):
        m = LINE.match(line)
        self.lin = int(m[1], 16)
        self.__dict__.update(zip(REGS, (int(v, 16) for v in m.groups()[1:])))

    @property
    def at(self):
        return f"{self.cs:04X}:{self.ip:04X}"


def value(step, name):
    """What a register holds, also half of one; None if it is no register."""
    if name in REGS:
        return getattr(step, name)
    if name in disasm.R8:
        return getattr(step, name[0] + "x") >> (8 if name[1] == "h" else 0) & 255
    return None


def address(step, args):
    """The (segment, offset) of the memory that an operand names, or None."""
    m = re.search(r"\[(?:(\w\w):)?([^\]]+)\]", args)
    if not m:
        return None
    off, base = 0, "ds"
    for sign, part in re.findall(r"([+-]?)(\w+)", m[2]):
        if part in REGS:
            off += getattr(step, part)
            base = "ss" if part == "bp" else base
        else:
            off += int(part, 0) * (-1 if sign == "-" else 1)
    return getattr(step, m[1] or base), off & 0xFFFF


# ---------------------------------------------------------------- the emulator

def find_emulator(path):
    for each in (path, os.environ.get("MINDSET_RUST"), shutil.which("mindset"),
                 "/Applications/Mindset.app/Contents/MacOS/mindset"):
        if each and os.path.isfile(each):
            return each
    raise ToolError("no Mindset_Rust found; say where it is with --emulator")


def start_disk(dos, command):
    """A copy of a start-up disk that runs one command on drive B: between our two helpers."""
    disk = makedisk.Disk(dos)
    names = {path.upper() for path, *_ in disk.walk()}
    if "COMMAND.COM" not in names:
        raise ToolError("the --dos disk has no COMMAND.COM; it must be one that starts MS-DOS")
    lines = ["echo off"]
    for tool in ("IBM80", "SETEQUIP"):      # as before any PC program
        lines += [f"a:{tool}" for ext in (".COM", ".EXE") if tool + ext in names]
    lines += ["b:", "a:hf1", command, "a:hf2"]
    for name, data in (("HF1.COM", HELPER_START), ("HF2.COM", HELPER_END),
                       ("AUTOEXEC.BAT", "\r\n".join(lines + [""]).encode("ascii"))):
        disk.add(name, data, time.time(), replace=True)
    return bytes(disk.image())


class Machine:
    def __init__(self, emulator, bios, folder, a):
        self.command = [emulator, "--headless", "--bios", bios, "--io-log",
                        "--floppy-a", os.path.join(folder, "a.img"),
                        "--floppy-b", os.path.join(folder, "b.img"), "--type", f"{a.start}: "]
        for keys in a.type:
            self.command += ["--type", keys]
        self.folder = folder

    def log(self, frames, trace_from, screenshot=None):
        """Yield the log's lines. Closing the generator stops the emulator."""
        more = ["--frames", str(frames), "--trace-from", str(trace_from)]
        if screenshot:
            more += ["--screenshot", screenshot]
        p = subprocess.Popen(self.command + more, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.PIPE, bufsize=1 << 20, cwd=self.folder)
        last = b""
        try:
            for last in p.stderr:
                yield last
            if p.wait():
                raise ToolError("the emulator stopped: " + last.decode("utf-8", "replace").strip())
        finally:
            p.kill()
            p.stderr.close()
            p.wait()


# ---------------------------------------------------------------- code behind the addresses

class Code:
    """Finds the instructions at addresses in memory. The log has no code bytes, so they come from
    the program's file, from other files on its disk, or from the BIOS."""

    def __init__(self, psp, name, files, bios):
        self.psp, self.name, self.files, self.bios = psp, name, files, bios
        self.pieces = []                    # (file name, linear address of its first byte, bytes)
        if bios:
            self.pieces.append(("BIOS", bios.start, bios.data))

    def images(self, name):
        """(bytes, where they load) of a file as it is and unpacked."""
        data = self.files[name]
        if data[:2] not in (b"MZ", b"ZM"):
            return [(data, self.psp * 16 + 256)]
        out = []
        for make in (bytes, unpack.unpack):
            try:
                out.append((unpack.Exe(make(data)).image, self.psp * 16 + 256))
            except ToolError:
                pass
        return out

    def locate(self, steps):
        """Learn which file the code of these consecutive steps comes from."""
        pairs = {(a.lin, b.lin) for a, b in zip(steps, steps[1:]) if abs(a.lin - b.lin) < 0x10000}
        pairs = {p for p in pairs if not self.at(p[0])}
        if not pairs:
            return
        for name in [self.name] * (self.name in self.files) + sorted(self.files):
            for data, base in self.images(name):
                own = {p for p in pairs if base <= p[0] < base + len(data)}
                if fits(data, base, own, 0.6):          # it may change its own code
                    self.pieces.append((name, base, data))
                    return
        for name, data in self.files.items():       # drivers and overlays can be loaded anywhere
            first = min(a for a, _ in pairs)
            hits = [pos for pos in range(len(data)) if fits(data, first - pos, pairs, least=3)]
            if len(hits) == 1:
                self.pieces.append((name, first - hits[0], data))
                return

    def at(self, lin):
        """(file name, offset in it, instruction) or None"""
        for name, base, data in self.pieces:
            if base <= lin < base + len(data):
                n = disasm.decode(data, lin - base, 0)
                if n:
                    return name, lin - base, n
        return None

    def text(self, step):
        found = self.at(step.lin)
        if not found:
            return "?"
        n = found[2]
        if n.target is None or n.far:
            return n.text
        to = re.sub(r"0x\w+$|\d$", "", n.text)      # decoded as if it were at 0
        return f"{to}0x{(step.ip + n.target) & 0xFFFF:x}"

    def routine(self, lin):
        """The named BIOS routine that an address belongs to."""
        names = [at for at in self.bios.names if at <= lin] if self.bios and self.bios.inside(lin) else []
        return self.bios.names[max(names)] if names else ""


def leads(n, a, b):
    """Can this instruction at address a be followed by one at b? None if it could be anywhere."""
    name = n.name.split()[-1]
    aims = {a + n.size}
    if n.target is not None and not n.far:
        aims.add(a + disasm.signed(n.target, 16))
        if name in ("jmp", "call"):
            aims.discard(a + n.size)
    if b in aims:
        return True
    if a == b:
        return None                                 # repeated, or logged again after an interrupt
    return None if name in ("ret", "retf", "iret", "int") or name in ("jmp", "call") and (
        n.far or n.target is None) else False


def fits(data, base, pairs, share=1.0, least=0):
    """Would this piece of a file, loaded at base, make the processor take these steps?"""
    good = bad = 0
    allowed = len(pairs) * (1 - share)
    for a, b in pairs:
        n = disasm.decode(data, a - base, 0) if 0 <= a - base < len(data) else None
        verdict = leads(n, a, b) if n else False
        good += verdict is True
        bad += verdict is False
        if bad > allowed:
            return False
    return bool(pairs) and good >= least and good * 2 >= sum(a != b for a, b in pairs)


# ---------------------------------------------------------------- what the log means

def strays(line):
    """Is this no place for a program: the interrupt table, screen memory or nothing at all?"""
    return line[:3] in (b"000", b"001", b"002", b"003", b"004") or line[:1] in b"89ABCDE" or \
        b"CS:IP=0000:" in line


class Tail:
    """The end of the first run."""

    def __init__(self, lines):
        self.psp, self.ended, self.steps, self.counts = None, False, [], collections.Counter()
        self.stray = False
        before = None
        for line in lines:
            if line[:4] == b"OUT ":
                port = int(line[4:8], 16)
                if port == START:
                    self.psp = int(line.split()[-1], 16)
                self.ended |= port == END and self.psp is not None
            elif line[5:9] == b" AX=":
                self.counts[line[:5]] += 1
                self.stray |= strays(line)
                if self.psp and self.mine(line):
                    self.steps.append(Step(line))
            before = line
        self.last = before

    def mine(self, line):
        """Is this instruction the program's own, and not one of MS-DOS or the BIOS?"""
        return self.psp * 16 <= int(line[:5], 16) < 0x80000 and not strays(line)


def approach(lines, tail):
    """Read the second run until nothing new happens. -> (the program's steps before the end,
    steps before it strayed, the first stray step)"""
    ring, every = collections.deque(maxlen=400), collections.deque(maxlen=12)
    own = {b"%05X" % s.lin for s in tail.steps}
    entered, stray, quiet, began = None, None, 0, False
    low, top = b"%05X" % (tail.psp * 16), b"80000"
    for line in lines:
        if line[:4] == b"OUT ":
            began |= int(line[4:8], 16) == START
        if line[5:9] != b" AX=" or not began:
            continue
        at = line[:5]
        if not stray and strays(line):
            stray = line, list(ring), list(every)
        if low <= at < top and not strays(line):
            if at not in own:
                entered = None
            elif entered is None:
                entered = list(ring)
            ring.append(line)
        every.append(line)
        quiet = quiet + 1 if at in tail.counts else 0
        if quiet >= SETTLED:
            break
    to_steps = lambda found: [Step(x) for x in found or []]
    if stray:
        return to_steps(ring), to_steps(stray[1]), Step(stray[0])
    return to_steps(ring if entered is None else entered), [], None


def interrupt(step, n):
    """What an INT instruction asks for."""
    ah = step.ax >> 8
    who = disasm.int_name(n.imm, ah)
    return f"INT {n.imm:02X}h, AH={ah:02X}h" + (f" ({who})" if who else "")


def wants_key(step, n):
    ah = step.ax >> 8
    return n.name == "int" and (n.imm == 0x16 and ah in (0, 0x10) or n.imm == 0x21 and
                                (ah in (1, 7, 8, 0x0A, 0x0C) or ah == 0x3F and step.bx == 0))


def listing(steps, code, counts=None):
    """One line for each different instruction, in order of address or of time."""
    out, seen = [], set()
    changed = {a.lin for a, b in zip(steps, steps[1:])
               if code.at(a.lin) and leads(code.at(a.lin)[2], a.lin, b.lin) is False}
    for s in sorted(steps, key=lambda s: s.lin) if counts else steps:
        if counts and s.lin in seen:
            continue
        seen.add(s.lin)
        often = f"{counts[s.lin]:>7}x" if counts else ""
        found = code.at(s.lin)
        note = ""
        if found and found[2].name == "int":
            note = "  ; " + interrupt(s, found[2])
        elif found and found[2].name in ("in", "out"):
            port = s.dx if "dx" in found[2].args.split(",") else found[2].imm
            what = disasm.port_name(port)
            note = f"  ; port {port:04X}h" + (f", {what}" if what else "")
        if s.lin in changed and not counts:
            note += "  ; so in the file, but the program has changed it"
        out.append(f"{often}  {s.at}  {code.text(s)}{note}")
    return out


def watching(steps, code):
    """What a loop looks at: ports with the values they gave, memory, and calls."""
    ports, places, calls, tests = {}, {}, collections.Counter(), {}
    for s, after in zip(steps, steps[1:]):
        found = code.at(s.lin)
        if not found:
            continue
        n = found[2]
        if n.name == "in":
            port = s.dx if "dx" in n.args.split(",") else n.imm
            wide = n.args.startswith("ax")
            ports.setdefault(port, collections.Counter())[after.ax if wide else after.ax & 255] += 1
        elif n.name == "int":
            calls[interrupt(s, n)] += 1
        elif n.name in ("cmp", "test") and value(s, n.args.split(",")[0]) is not None:
            tests.setdefault((s.at, code.text(s), n.args.split(",")[0]), collections.Counter())[
                value(s, n.args.split(",")[0])] += 1
        elif n.name.split()[-1] in ("cmp", "test", "mov", "or", "and") and "[" in n.args:
            if n.name in ("cmp", "test") or "[" in n.args.split(",")[-1]:
                places.setdefault(address(s, n.args), n)
    return ports, places, calls, tests


def explain_loop(steps, code):
    out = []
    ports, places, calls, tests = watching(steps, code)
    for port, values in ports.items():
        what = disasm.port_name(port)
        shown = ", ".join(f"{v:02X}h" for v, _ in values.most_common(4))
        out.append(f"It reads port {port:04X}h{f' ({what})' if what else ''} and gets {shown}.")
    for call, _ in calls.most_common(4):
        out.append(f"It calls {call}.")
    for (seg, off), _ in list(places.items())[:4]:
        what = KNOWN.get(seg * 16 + off)
        out.append(f"It looks at memory {seg:04X}:{off:04X}{f', {what}' if what else ''}.")
    for (at, text, reg), values in list(tests.items())[:4]:
        shown = ", ".join(f"{v:X}h" for v, _ in values.most_common(4))
        out.append(f"At {at}, {text} finds {shown} in {reg}{' every time' * (len(values) == 1)}.")
    if steps and not any(s.flags & 0x200 for s in steps):
        out.append("Interrupts are switched off, so no key, clock tick or picture can end the wait.")
    if not (ports or places or calls or tests):
        out.append("It looks at nothing from outside, so it can never end by itself." if
                   all(code.at(s.lin) for s in steps) else
                   "The code is in none of the files, so what it waits for cannot be shown.")
    return out


def report(tail, again, code, seconds):
    """The answer as lines of text. again() makes the second run."""
    if tail.psp is None:
        return ["The program was never started. MS-DOS did not get that far: try a later --start, "
                "and look at the picture with --screenshot."]
    if tail.ended:
        return ["No hang: the program ended by itself and MS-DOS went on."]
    counts = collections.Counter(s.lin for s in tail.steps)
    if tail.stray:
        _, before, first = again()
        code.locate(before)
        out = ["It hangs: the processor has left the program and runs through memory that is no code."]
        if first:
            out += [f"It first went astray at {first.at}. The program's last steps before that:", ""]
            out += listing(before[-8:], code)
            found = code.at(before[-1].lin) if before else None
            if found and found[2].name == "int":
                out += ["", f"So {interrupt(before[-1], found[2])} is the last thing it asked for. "
                            "Nothing useful is installed there."]
                if found[2].imm in (0x29, 0x2A, 0x2F):
                    out.append("examples/guard.asm gives such calls an answer. Start it first.")
                if found[2].imm == 0x33:
                    out.append("That is the mouse. Start the driver examples/mouse.asm first, or "
                               "examples/guard.asm, which answers that there is none.")
        return out
    if len(counts) == 0:
        before, _, _ = again()
        code.locate(before)
        last = next((s for s in reversed(before) if code.at(s.lin)
                     and code.at(s.lin)[2].name == "int"), None)
        busiest = max(tail.counts, key=tail.counts.get)
        routine = code.routine(int(busiest, 16))
        if last and wants_key(last, code.at(last.lin)[2]):
            return [f"No hang: it waits for a key, with {interrupt(last, code.at(last.lin)[2])} "
                    f"at {last.at}.", "Send one with --type to see more, and look at --screenshot."]
        out = [f"It is inside MS-DOS or the BIOS{f', in {routine},' if routine else ''} and does not "
               "come back to the program."]
        if "int13" in routine:
            out = [f"No hang yet: after {seconds} seconds it is still using a disk. Give it more --seconds."]
        if "int16" in routine:
            out.append("That part waits for a key, so MS-DOS may be asking something: see --screenshot.")
        return out + ["The program's last steps:", ""] + listing(before[-8:], code)
    code.locate(tail.steps)
    often = {at for at, n in counts.items() if n * 20 >= max(counts.values())}
    loop = [s for s in tail.steps if s.lin in often]
    if len(often) > 60:
        return [f"Probably no hang: it went through {len(counts)} different instructions in the last "
                f"{TAIL} pictures, so it is busy with something. After {seconds} seconds it was here:",
                ""] + listing(tail.steps[-6:], code) + [""] + explain_loop(tail.steps, code)[:4]
    found = code.at(loop[0].lin)
    where = f" of {found[0]}" if found else ""
    keys = any(code.at(s.lin) and code.at(s.lin)[2].name == "int" and
               (code.at(s.lin)[2].imm, s.ax >> 8) in ((0x16, 1), (0x16, 0x11), (0x21, 6), (0x21, 0x0B))
               for s in loop)
    head = "Perhaps no hang: it asks again and again whether a key was pressed." if keys else \
        "It hangs: it goes round and round in a small loop."
    out = [head, f"The loop{where}, and how often each step ran in the last {TAIL} pictures:", ""]
    out += listing(loop, code, counts) + [""] + explain_loop(loop, code)
    if not keys:
        before, _, _ = again()
        code.locate(before)
        if before:
            out += ["", "The program's last steps before the loop:", ""] + listing(before[-8:], code)
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("program", help="a .COM or .EXE file, or its name on the --disk")
    p.add_argument("--bios", required=True, help="your boot.rom; it also decides which Mindset it is")
    p.add_argument("--dos", required=True, help="image of a disk that starts MS-DOS")
    p.add_argument("--disk", help="image of a disk with the program, for drive B:")
    p.add_argument("--with", dest="more", nargs="+", default=[], metavar="FILE",
                   help="other files that the program needs")
    p.add_argument("--args", default="", help="what to type behind the program's name")
    p.add_argument("--type", action="append", default=[], metavar="FRAME:TEXT",
                   help="keys to press, as for Mindset_Rust; repeatable")
    p.add_argument("--start", type=int, default=2700, metavar="FRAME",
                   help="when the program starts; MS-DOS must be ready by then (default 2700)")
    p.add_argument("--seconds", type=int, default=30, help="how long it may run (default 30)")
    p.add_argument("--emulator", help="the mindset program of Mindset_Rust")
    p.add_argument("--screenshot", metavar="PNG", help="save the last picture")
    a = p.parse_args()
    if a.seconds < 1 or a.start < 1:
        raise ToolError("--seconds and --start must be at least 1")
    if a.disk and a.more:
        raise ToolError("use --with or --disk, not both")
    emulator = os.path.abspath(find_emulator(a.emulator))
    with open(a.bios, "rb") as f:
        rom = f.read()
    try:
        bios = disasm.load(rom, "boot.rom")
    except ToolError:
        bios = None
    if a.disk:
        disk, _ = makedisk.load(a.disk)
    else:
        files = []
        for path in [a.program] + a.more:
            with open(path, "rb") as f:
                files.append((os.path.basename(path), f.read(), time.time()))
        disk = makedisk.create(files)
    files = {path.upper(): data for path, _, is_dir, data in makedisk.read(disk) if not is_dir}
    name = os.path.basename(a.program).upper()
    if "." not in name:
        name = next((name + ext for ext in (".COM", ".EXE", ".BAT") if name + ext in files), name)
    if name not in files:
        raise ToolError(f"there is no {name} on that disk")
    dos, _ = makedisk.load(a.dos)
    with tempfile.TemporaryDirectory() as folder:
        command = f"{name.rpartition('.')[0]} {a.args}".strip()
        for drive, image in (("a.img", start_disk(dos, command)), ("b.img", disk)):
            with open(os.path.join(folder, drive), "wb") as f:
                f.write(image)
        machine = Machine(emulator, os.path.abspath(a.bios), folder, a)
        end = a.start + round(a.seconds * 59.94)
        shot = os.path.abspath(a.screenshot) if a.screenshot else None
        tail = Tail(machine.log(end, end - TAIL, shot))
        code = Code(tail.psp or 0, name, files, bios)

        def again():
            lines = machine.log(end, a.start)
            try:
                return approach(lines, tail)
            finally:
                lines.close()
        print("\n".join(report(tail, again, code, a.seconds)))


if __name__ == "__main__":
    run(main)
