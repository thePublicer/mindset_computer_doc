#!/usr/bin/env python3
"""Make a floppy that shows the 16 examples of the BIOS Cookbook.

  cookdisk.py cookbook.img         one 360 KB disk

Put it in drive A and switch the Mindset on; it needs no MS-DOS. The menu runs each example and
shows its source, in assembly and in C. The sources are on the disk as files, too.
Needs yasm or nasm, and the two pages docs/bios-cookbook.md and docs/c-cookbook.md.
"""
import argparse
import os
import re
import struct
import tempfile
import time

import makedisk
from makegames import assemble
from mindset import ToolError, run
from testdisk import MINIDOS

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(HERE, "..", "docs")
DATE = time.mktime((1985, 1, 1, 0, 0, 0, 0, 0, -1))     # of every file; the same in every time zone
STACK = 1024                                            # bytes for the menu
KEY = "Any key: back."
EXAMPLES = {                                            # title: file, hint
    "A Box": ("BOX", "Two boxes. " + KEY),
    "Dots and Lines": ("LINES", "Three dots and three lines. " + KEY),
    "A Triangle and a Circle": ("SHAPES", "Filled shapes. " + KEY),
    "Text, the Quick Way": ("QUICK", "One call writes a text. " + KEY),
    "Text at Any Place": ("TEXT", "Letters at any dot, with the background kept. " + KEY),
    "A Sprite": ("SPRITE", "A small face with see-through corners. " + KEY),
    "Move Something Smoothly": ("MOVE", "One step in every picture. " + KEY),
    "Draw Behind the Scenes": ("HIDDEN", "Draws a hidden picture, then shows it. " + KEY),
    "Did Two Things Touch?": ("TOUCH", "The graphics chip notices the collision. " + KEY),
    "Read the Mouse": ("MOUSE", "Draw with the mouse, in either port. " + KEY),
    "Read the Joystick": ("JOYSTICK", "Draw with the joystick in port A. " + KEY),
    "Play a Tone": ("TONE", "440 Hz. Turn up the sound. A key: silence. Another key: back."),
    "Beep": ("BEEP", "Silent if the beeper is switched off in the settings. " + KEY),
    "Read the Clock": ("CLOCK", "The time of the battery clock. " + KEY),
    "Talk over the Cable": ("CABLE", "Needs an RS-232 module. Type something. Esc, then any key: back."),
    "A File on a RAM Cartridge": ("RAMCART", "Needs a RAM cartridge in the right slot, and ERASES it. " + KEY),
}
ERASES = {"A File on a RAM Cartridge"}

README = """MINDSET COOKBOOK

16 short examples for the Mindset's own BIOS calls: graphics, movement,
mouse, joystick, sound, clock, cable and RAM cartridge.

Put this disk in drive A and switch the Mindset on. The menu appears by
itself. From MS-DOS, go to the drive with this disk and type  COOK .

The last example ERASES the RAM cartridge in the right slot. The menu asks
before it starts it. If you start RAMCART.COM yourself, nobody asks.

NAME.COM   the example
NAME.ASM   its source: yasm -f bin name.asm -o name.com
NAME.C     the same in C, for the C Starter Kit

The examples were tried in the emulator Mindset_Rust with BIOS 1.07 and
2.10. Nobody has run them on a real Mindset yet. If you do, please tell us:
https://github.com/thePublicer/mindset_computer_doc/issues

They are explained here:
https://github.com/thePublicer/mindset_computer_doc
"""


def page(name):
    with open(os.path.join(DOCS, name), encoding="utf-8") as f:
        text = f.read()
    return dict(re.findall(r"^## ([^\n]+)\n(.*?)(?=^## |\Z)", text, re.M | re.S))


def code(text, language):
    found = re.search("```%s\n(.*?)```" % language, text, re.S)
    if not found:
        raise ToolError("an example is missing in the cookbook")
    return found.group(1)


def fold(text, width=79):
    """Make long lines fit on the screen, for the menu."""
    out = []
    for line in text.rstrip("\n").split("\n"):
        indent = line[:len(line) - len(line.lstrip())]
        m = re.match(r"(.*\S)\s+(;.*|/\*.*\*/)$", line)
        if len(line) > width and m:
            gap = width - len(m.group(1)) - len(m.group(2))
            if gap > 1:                                 # less space before the comment
                line = m.group(1) + " " * gap + m.group(2)
            else:                                       # or the comment above
                out.append(indent + m.group(2))
                line = m.group(1)
        while len(line) > width:
            at = line.rfind(", ", len(indent) + 20, width) + 1 or line.rindex(" ", 0, width)
            out.append(line[:at])
            line = indent + "        " + line[at + 1:]
        out.append(line)
    return "\n".join(out)


def examples():
    """[(title, assembly, whole program in assembly, whole program in C)]"""
    first, second = page("bios-cookbook.md"), page("c-cookbook.md")
    frame = code(first["The Frame"], "asm")
    out = []
    for title in first:
        if title not in EXAMPLES:
            continue
        text = code(first[title], "asm")
        body, _, data = text.partition("; data\n")
        whole = frame.replace("; --- code goes here ---", body.rstrip()).replace("; --- data goes here ---", data.rstrip())
        out.append((title, text, "; %s\n        cpu     186\n%s" % (title, whole), code(second[title], "c")))
    if len(out) != len(EXAMPLES):
        raise ToolError("the cookbook has other examples than this tool")
    return out


def menu(found):
    base = assemble(os.path.join(HERE, "examples", "cookmenu.asm"), HERE)[:-3]
    at = 0x100 + len(base) + 3 + 12 * len(found)
    table = texts = b""
    for title, text, _, c in found:
        name, hint = EXAMPLES[title]
        for part in (name + ".COM", title, hint, fold(text), fold(c)):
            table += struct.pack("<H", at + len(texts))
            texts += part.encode("ascii") + b"\0"
        table += struct.pack("<H", title in ERASES)
    end = (at + len(texts) + STACK + 1) & ~1
    if end > 0xFF00:
        raise ToolError("the texts are too long for the menu")
    return base + struct.pack("<HB", end, len(found)) + table + texts


def image():
    system = MINIDOS
    for old, new in ((b"TEST.COM", b"COOK.COM"), (b"Is the test disk in drive A?", b"Is the disk in drive A?     ")):
        if old not in system:
            raise ToolError("examples/minidos.asm has changed: " + old.decode())
        system = system.replace(old, new)
    found = examples()
    files = [("MINIDOS.SYS", system[makedisk.SECTOR:]),         # the boot sector wants it first
             ("COOK.COM", menu(found)), ("README.TXT", README)]
    with tempfile.TemporaryDirectory() as d:
        for title, _, whole, c in found:
            name = EXAMPLES[title][0]
            path = os.path.join(d, name + ".asm")
            with open(path, "w", encoding="ascii") as f:
                f.write(whole)
            files += [(name + ".COM", assemble(path, d)), (name + ".ASM", whole), (name + ".C", c)]
    disk = makedisk.create([(name, data.replace("\n", "\r\n").encode("ascii") if isinstance(data, str) else data, DATE)
                            for name, data in files])
    return system[:makedisk.SECTOR] + disk[makedisk.SECTOR:]


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("image", help="the new .img or .imd file")
    p.add_argument("--force", action="store_true", help="replace an existing image")
    a = p.parse_args()
    makedisk.store(a.image, image(), a.force)
    print(f"wrote {a.image}. Put it in drive A and switch the Mindset on, or type COOK in MS-DOS.")


if __name__ == "__main__":
    run(main)
