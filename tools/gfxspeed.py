#!/usr/bin/env python3
"""Make a program that measures how fast a Mindset draws.

  gfxspeed.py gfxspeed.com           to start from MS-DOS
  gfxspeed.py gfxspeed.bin           a cartridge image

It times 22 kinds of drawing in all seven screen modes, which takes about a minute, and shows two
tables in microseconds. docs/graphics-speed.md has the results of the emulator and explains them.
"""
import argparse
import base64
import zlib

import makecart
from mindset import run

# examples/gfxspeed.asm, compressed; tests assemble it to check that this is current
PROGRAM = zlib.decompress(base64.b64decode(
    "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"))


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("output", help="a .com or .bin file")
    p.add_argument("--force", action="store_true", help="replace an existing file")
    a = p.parse_args()
    makecart.save_program(PROGRAM, a.output, a.force)


if __name__ == "__main__":
    run(main)
