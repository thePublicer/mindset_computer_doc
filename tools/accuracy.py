#!/usr/bin/env python3
"""Make a program that tests whether a machine behaves exactly like a Mindset.

  accuracy.py accuracy.com           to start from MS-DOS
  accuracy.py accuracy.bin           a cartridge image

It is meant for emulators and FPGA cores, and for real machines, whose answers settle what no
document says. hwtest.py looks for broken chips instead. docs/accuracy-test.md explains every test.
"""
import argparse
import base64
import zlib

import makecart
from mindset import run

# examples/accuracy.asm, compressed; tests assemble it to check that this is current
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
