#!/usr/bin/env python3
"""Make a program that measures how fast the processor of a Mindset is.

  cpuspeed.py cpuspeed.com           to start from MS-DOS
  cpuspeed.py cpuspeed.bin           a cartridge image

It shows the clocks of 22 instructions beside the ones in Intel's data sheet, how fast memory and
the screen can be copied, and the time for four small programs. It takes two seconds.
docs/processor-speed.md has the results of the emulator and explains them.
"""
import argparse
import base64
import zlib

import makecart
from mindset import run

# examples/cpuspeed.asm, compressed; tests assemble it to check that this is current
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
