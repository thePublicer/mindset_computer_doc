#!/usr/bin/env python3
"""Make a floppy that shows the examples of the BIOS Cookbook, those of the BASIC Cookbook, or the BASIC games.

  cookdisk.py cookbook.img                the BIOS Cookbook, one 360 KB disk
  cookdisk.py --basic basicbook.img       the BASIC Cookbook
  cookdisk.py --games basicgames.img      the five BASIC games

The first one starts by itself in drive A, without MS-DOS. The menu runs each example and
shows its source, in assembly and in C. The sources are on the disk as files, too.
It needs yasm or nasm. The programs come from the cookbook pages in docs.

The other two need the Mindset's own BASIC, which is not included and runs from its own disk
only. Start BASIC, put the new disk in the same drive in its place, and type RUN "MENU".
"""
import argparse
import base64
import os
import re
import struct
import tempfile
import time

import basic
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

# The BASIC Cookbook. title: file, does it wait for a key before it ends?
BASIC_EXAMPLES = {
    "Big Letters": ("LETTERS", True),
    "Moving Colors": ("COLORS", True),
    "Your Own Colors": ("OWNCOLOR", True),
    "Save and Load a Screen": ("SCREEN", True),
    "A Level from Text": ("LEVEL", True),
    "A Menu": ("CHOICE", True),
    "Steer with Keys or Joystick": ("STEER", True),
    "Scrolling Hills": ("HILLS", True),
    "Ask until the Answer Is Right": ("ASK", False),
    "Sound Effects": ("EFFECTS", True),
    "Music": ("MUSIC", True),
    "A Countdown": ("TIMER", False),
    "Shuffle Cards": ("CARDS", False),
    "A High-Score Table": ("SCORES", True),
}
BACK = 9999                                             # the line that goes back to the menu
BASIC_README = """MINDSET BASIC COOKBOOK

%d short programs to change into your own: big letters, moving colors, a
level, a menu, steering, scrolling hills, sound, a high-score table.

They need the Mindset's own GW-BASIC, which is not on this disk.

1. Start BASIC from its own disk.
2. Take that disk out and put this one in the same drive.
3. Type  RUN "MENU"

BASIC stays in memory, so you do not need its disk again.

The programs are explained here, with one difference: on this disk, line
%d goes back to the menu, and programs jump there instead of ending.
https://github.com/thePublicer/mindset_computer_doc

SCREEN.BAS writes DRAWING.PIC and SCORES.BAS writes SCORES.DAT to the disk,
so do not write-protect it.

They were tried in the emulator Mindset_Rust with BIOS 1.07 and 2.10.
Nobody has run them on a real Mindset yet. If you do, please tell us:
https://github.com/thePublicer/mindset_computer_doc/issues
""" % (len(BASIC_EXAMPLES), BACK)

# The BASIC games. title in the menu: file, other files that it needs
GAMES = {
    "CATCH - APPLES IN A BASKET": ("CATCH", []),
    "WALLBALL - KEEP THE BALL GOING": ("WALLBALL", []),
    "DRAGON - FIRE AGAINST BATS": ("DRAGON", []),
    "SWARM - SHOOT THE BUGS": ("SWARM", ["SWARM.SPR"]),
    "REEF - PEARLS IN A CAVE": ("REEF", ["REEF.LVL"]),
}
GAMES_README = """MINDSET BASIC GAMES

CATCH      Catch the apples in a basket.
WALLBALL   A ball flies back from a wall. Hit it with your paddle.
DRAGON     A dragon spits fire at bats. It keeps the best score.
SWARM      Shoot a swarm of bugs. It keeps the best score.
REEF       Steer a submarine through a cave and collect pearls. It keeps the
           best score.

They need the Mindset's own GW-BASIC, which is not on this disk.

1. Start BASIC from its own disk.
2. Take that disk out and put this one in the same drive.
3. Type  RUN "MENU"

BASIC stays in memory, so you do not need its disk again.

Play with a joystick in port A, or with the arrow keys. The space bar
fires. Esc ends a game.

All games are BASIC programs that you can read and change. The BASIC Guide
and four tutorials explain how they work. There is one difference: on this
disk, line %d goes back to the menu.
https://github.com/thePublicer/mindset_computer_doc

DRAGON.BAS, SWARM.BAS and REEF.BAS save the best score, so do not write-protect
the disk.

They were tried in the emulator Mindset_Rust with BIOS 1.07 and 2.10.
Nobody has run them on a real Mindset yet. If you do, please tell us:
https://github.com/thePublicer/mindset_computer_doc/issues
""" % BACK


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


def with_way_back(text, waits):
    """A program that goes back to the menu where it would end."""
    lines = []
    for line in text.rstrip("\n").split("\n"):
        parts = re.split(r'("[^"]*"?)', line)            # leave texts alone
        lines.append("".join(p if p.startswith('"') else re.sub(r"\bEND\b", f"GOTO {BACK}", p) for p in parts))
    ask = "" if waits else 'PRINT:PRINT "PRESS A KEY":K$=INPUT$(1):'
    return "\n".join(lines) + f'\n{BACK} {ask}RUN "MENU"\n'


def example(name):
    with open(os.path.join(HERE, "examples", name), encoding="ascii") as f:
        return f.read()


def basic_menu(rows):
    """The menu for [(file, title)]"""
    return (example("basicmenu.txt") + f"1010 DATA {len(rows)}\n"
            + "".join(f'{1020 + i * 10} DATA {name},"{title.upper()}"\n' for i, (name, title) in enumerate(rows)))


def programs(texts):
    out = []
    for name, text in texts.items():
        program, mistakes = basic.to_program(text.encode("ascii"))
        if mistakes:
            raise ToolError(f"{name}: {mistakes[0]}")
        out.append((name + ".BAS", program))
    return out


def basic_files():
    """[(name, bytes)] for the disk of the BASIC Cookbook"""
    found = {title: re.findall("```basic\n(.*?)```", text, re.S) for title, text in page("basic-cookbook.md").items()}
    if [t for t in found if found[t]] != list(BASIC_EXAMPLES) or any(len(p) > 1 for p in found.values()):
        raise ToolError("the cookbook has other examples than this tool")
    texts = {"MENU": basic_menu([(name, title) for title, (name, _) in BASIC_EXAMPLES.items()])}
    for title, (name, waits) in BASIC_EXAMPLES.items():
        texts[name] = with_way_back(found[title][0], waits)
    return programs(texts) + [("COOKBOOK.TXT", BASIC_README.replace("\n", "\r\n").encode("ascii"))]


def game_files():
    """[(name, bytes)] for the disk of the BASIC games"""
    menu = basic_menu([(name, title) for title, (name, _) in GAMES.items()])
    for old, new in (("OF THE BASIC COOKBOOK DISK", "OF THE BASIC GAMES DISK"), ("1,10,0:PRINT \"MINDSET BASIC COOKBOOK\"", "1,11,0:PRINT \"MINDSET BASIC GAMES\""),
                     ("(72,10)-(247,10)", "(80,10)-(231,10)")):
        if old not in menu:
            raise ToolError("examples/basicmenu.txt has changed: " + old)
        menu = menu.replace(old, new)
    texts, more = {"MENU": menu}, []
    for name, needs in GAMES.values():
        texts[name] = with_way_back(example(name.lower() + ".txt"), True)
        more += [(n, needed(n)) for n in needs]
    return programs(texts) + more + [("GAMES.TXT", GAMES_README.replace("\n", "\r\n").encode("ascii"))]


def needed(name):
    """A file that the BASIC editor has for its example"""
    with open(os.path.join(HERE, "basiceditor.html"), encoding="utf-8") as f:
        found = re.search(r'id="%s">([^<]*)<' % re.escape(name), f.read())
    if not found:
        raise ToolError(f"basiceditor.html has no {name}")
    return base64.b64decode(found.group(1))


def basic_image(files):
    return makedisk.create([(name, data, DATE) for name, data in files])


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("image", help="the new .img or .imd file")
    p.add_argument("--force", action="store_true", help="replace an existing image")
    which = p.add_mutually_exclusive_group()
    which.add_argument("--basic", action="store_true", help="the BASIC Cookbook")
    which.add_argument("--games", action="store_true", help="the five BASIC games")
    a = p.parse_args()
    if a.basic or a.games:
        makedisk.store(a.image, basic_image(game_files() if a.games else basic_files()), a.force)
        print(f"wrote {a.image}. Start BASIC from its own disk, put this one in the same drive and type RUN \"MENU\".")
        return
    makedisk.store(a.image, image(), a.force)
    print(f"wrote {a.image}. Put it in drive A and switch the Mindset on, or type COOK in MS-DOS.")


if __name__ == "__main__":
    run(main)
