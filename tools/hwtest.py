#!/usr/bin/env python3
"""Make a hardware tester that runs on the Mindset itself.

  hwtest.py hwtest.com             to start from MS-DOS
  hwtest.py hwtest.bin             a cartridge image, for a machine that cannot boot a disk

It checks the BIOS ROM, memory, graphics chip, clock and timer by itself, and helps you check the
picture, sound, keyboard, joystick, mouse, disks and lights. It never writes to a disk.
"""
import argparse
import base64
import zlib

import makecart
from mindset import run

# examples/hwtest.asm, compressed; tests assemble it to check that this is current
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
