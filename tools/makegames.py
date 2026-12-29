#!/usr/bin/env python3
"""Build the three games of the tutorials, ready to play.

  makegames.py games          a new folder with cartridges, a floppy image and the programs

games.img starts by itself in drive A, without MS-DOS. games.bin is a cartridge with the same menu.
Needs yasm or nasm. The files are the same every time, so anyone can check a download.
"""
import argparse
import io
import os
import shutil
import struct
import subprocess
import tempfile
import time
import zipfile

import makecart
import makedisk
import makelevel
from mindset import ToolError, run
from testdisk import MINIDOS

HERE = os.path.dirname(os.path.abspath(__file__))
EXAMPLES = os.path.join(HERE, "..", "examples")
GAMES = [("Star Catcher", "first-game", "catch"),       # title, folder, source
         ("Gem Cave", "second-game", "gemcave"),
         ("Reef Run", "third-game", "reefrun")]
HEADING = "Three games for the Mindset"
DATE = time.mktime((1985, 1, 1, 0, 0, 0, 0, 0, -1))     # of every file; the same in every time zone

README = """THREE GAMES FOR THE MINDSET

  Star Catcher   Catch the falling stars in your basket.
  Gem Cave       Run and jump through three rooms and collect ten gems.
  Reef Run       Swim home over the reef. Collect pearls, avoid the animals.

Play with a joystick, or with the arrow keys: one press starts moving, and any
other key stops. The button or the space bar starts a game and makes the hero
of Gem Cave jump. Esc goes back to the menu.

games.img    A floppy image, 360 KB. Put it in drive A and switch the Mindset
             on: the menu appears by itself. From MS-DOS, type PLAY.
games.bin    A cartridge with the same menu, for either slot.
catch.bin, gemcave.bin, reefrun.bin
             One game each.
catch.com, gemcave.com, reefrun.com
             The programs, for a disk of your own.

You need an emulator with your own copy of the Mindset's ROM, or a real
Mindset. The games were tried in the emulator Mindset_Rust with BIOS 1.07 and
2.10. Nobody has played them on a real Mindset yet. If you do, please tell us:
https://github.com/thePublicer/mindset_computer_doc/issues

How they were made, with all sources, and how to use these files:
https://github.com/thePublicer/mindset_computer_doc
"""


def assemble(source, include, *options):
    """The program that yasm or nasm makes of a source file."""
    tool = shutil.which("yasm") or shutil.which("nasm")
    if not tool:
        raise ToolError("this needs the assembler yasm or nasm")
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "x.com")
        done = subprocess.run([tool, "-f", "bin", "-I", include + os.sep, *options, source, "-o", out],
                              stderr=subprocess.PIPE)
        if done.returncode:
            raise ToolError(done.stderr.decode(errors="replace").strip())
        with open(out, "rb") as f:
            return f.read()


def programs():
    """[(title, name, contents of the .COM file)]"""
    out = []
    for title, folder, name in GAMES:
        folder = os.path.join(EXAMPLES, folder)
        source = os.path.join(folder, name + ".asm")
        with tempfile.TemporaryDirectory() as d:
            include = folder
            if name == "gemcave":                       # its level is not kept as .asm
                with open(os.path.join(folder, "level.json"), encoding="utf-8") as f:
                    level = makelevel.level_asm(makelevel.load(f.read()), "level")
                with open(os.path.join(d, "level.asm"), "w", encoding="utf-8") as f:
                    f.write(level)
                shutil.copy(source, d)
                source, include = os.path.join(d, name + ".asm"), d
            out.append((title, name, assemble(source, include)))
    return out


def menu(games):
    """PLAY.COM: the cartridge menu, but its programs are files."""
    base = assemble(os.path.join(HERE, "examples", "cartmenu.asm"), HERE, "-D", "DISK")
    text = makecart.MENU_TEXT + 1
    base = base[:-(2 + 1 + text)]
    at = 0x100 + len(base) + 2 + 1 + text + len(games) * (4 + text)
    table = names = b""
    for title, name, _ in games:
        table += struct.pack("<HH", at + len(names), 0) + title.encode("ascii").ljust(text, b"\0")
        names += name.upper().encode("ascii") + b".COM\0"
    return base + struct.pack("<HB", 0, len(games)) + HEADING.encode("ascii").ljust(text, b"\0") + table + names


def disk(games):
    """A floppy that starts PLAY.COM by itself, like the test disk does with TEST.COM."""
    system = MINIDOS
    for old, new in ((b"TEST.COM", b"PLAY.COM"), (b"the test disk", b"the game disk")):
        if old not in system:
            raise ToolError("examples/minidos.asm has changed: " + old.decode())
        system = system.replace(old, new)
    sector = makedisk.SECTOR
    image = makedisk.create([("MINIDOS.SYS", system[sector:], DATE),        # the boot sector wants it first
                             ("PLAY.COM", menu(games), DATE),
                             ("README.TXT", README.replace("\n", "\r\n").encode("ascii"), DATE)]
                            + [(name.upper() + ".COM", data, DATE) for _, name, data in games])
    return system[:sector] + image[sector:]


def files():
    """Everything that belongs in the download: {name: contents}."""
    games = programs()
    out = {"README.txt": README.encode("ascii"), "games.img": disk(games),
           "games.bin": makecart.pack([(title, data) for title, _, data in games], HEADING)}
    for _, name, data in games:
        out[name + ".bin"] = makecart.build(data)
        out[name + ".com"] = data
    return out


def packed(contents):
    """The same files as one .zip."""
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in contents.items():
            info = zipfile.ZipInfo("mindset-games/" + name, (1985, 1, 1, 0, 0, 0))
            info.compress_type, info.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
            z.writestr(info, data)
    return out.getvalue()


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("folder", help="a new folder for the files")
    a = p.parse_args()
    contents = files()
    contents["mindset-games.zip"] = packed(contents)
    try:
        os.makedirs(a.folder)
    except FileExistsError:
        raise ToolError(f"{a.folder} exists; choose a new folder") from None
    for name, data in contents.items():
        with open(os.path.join(a.folder, name), "wb") as f:
            f.write(data)
        print(f"{len(data):7} {name}")


if __name__ == "__main__":
    run(main)
