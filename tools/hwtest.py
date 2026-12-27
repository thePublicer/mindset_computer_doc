#!/usr/bin/env python3
"""Make a hardware tester that runs on the Mindset itself.

  hwtest.py hwtest.com             to start from MS-DOS
  hwtest.py hwtest.bin             a cartridge image, for a machine that cannot boot a disk

It checks the BIOS ROM, memory, graphics chip, clock and timer by itself, and helps you check the
picture, sound, keyboard, joystick, mouse, disks and lights. It never writes to a disk.
"""
import argparse
import base64
import os
import zlib

import makecart
from mindset import ToolError, run

# examples/hwtest.asm, compressed; tests assemble it to check that this is current
PROGRAM = zlib.decompress(base64.b64decode(
    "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"))


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("output", help="a .com or .bin file")
    p.add_argument("--force", action="store_true", help="replace an existing file")
    a = p.parse_args()
    kind = os.path.splitext(a.output)[1].lower()
    if kind not in (".com", ".bin"):
        raise ToolError("output must end in .com for MS-DOS or .bin for a cartridge")
    if os.path.exists(a.output) and not a.force:
        raise ToolError(f"{a.output} exists; use --force to replace it")
    data = PROGRAM if kind == ".com" else makecart.build(PROGRAM)
    with open(a.output, "wb") as f:
        f.write(data)
    print(f"wrote {a.output} ({len(data)} bytes)")


if __name__ == "__main__":
    run(main)
