#!/usr/bin/env python3
"""Make a program that copies cartridge files into a RAM cartridge, to try them without EPROMs.

  ramcart.py ramcart.com           copy it to an MS-DOS disk with makedisk.py

Then, on the Mindset:

  RAMCART GAME.BIN                 a file from makecart.py, into the RAM cartridge in slot 1 (left)
  RAMCART GAME.BIN 2               into slot 2
  RAMCART /E                       make it stop starting

It checks the file and the cartridge first, asks before it replaces anything, and compares
afterwards. A cartridge with ROM stays as it is.
"""
import argparse
import base64
import os
import zlib

import makecart
from mindset import ToolError, run

# examples/ramcart.asm, compressed; tests assemble it to check that this is current
PROGRAM = zlib.decompress(base64.b64decode(
    "eNptUu9PHEUYnjtuRwrlWhrbqJEyZ84NWD1ypCEtvYK0BSW2BBEj9ceH5W642/Zu57I7y4UmJkdMTS4o0f+gtTE2pvGDuUTY"
    "ammzCUjliPSLHxpDUz84hNA0ampNFXxnDwqtbjab2Xee5/3xPO/f375eKUZRvm0WI149jd/FzTN4BqOr+bbrGNnPiCISts/p"
    "DYg3/eIPn1jziZDf+TmwvG8Gz+NKJAZ8zscBccAvfvKNA1EFLjzqB23wdT7FdrXzlCIO+SfQ8VKoz2lXRJP/bbHPP+GDf+di"
    "hSDl45VRJNpQrIYvx5rsYNel8GKs015cxdfx8o6pBXwpRoYrvly+3zOtILFH4mpfjMZ8ue8+m8VdQoGA/bULIP4gto3/2eN+"
    "9L3yIbowh8f2+lGj63Qrw3j0AdppVSydWXMW8AQ6DNVzinm34EbG987h6I1JlC8EESq2l0Lm+4XpwyhvP++gPIS90CnftL07"
    "WO/8iCd9ZdDA2avORcX+KlhfbCuFxvEcdmYVdRTm7jhmv6ye96NwbazWblHPBVC4nUdiO3MvFNG1W9UX5vHCLecJfPCu/fRY"
    "cB5H70VvqhXPdnXd/uvsTRu7UOUTZenG6rlZXHyydEeqGl0TA8hpwXavJHRfW6r6pXN0BlWKI8jRsN16+7cpVKmeB93H6jwH"
    "9u9SZ5QfVrx24FyoUy8gD7pj4VdeVbi/IA6Bfeacu3RqVR1TLr+6S2xHNr78zYoIILWguEAZ2+NH6sE6V/axe/I5dMWHSnfc"
    "LSZP+VFh1WtISvj757I+lAnWu1tbvxddkxgP8kWwntess2E5llb+cUU9mvBtL4XCi71OTBG1aCB20pkO2D4XbPVWo7itFHL7"
    "Ok4c7ejrJ0N6mkYGdYO8Y6UZf4+QrM2JRuKayU09kaQegOgGZxAF0uZNTdVGjqbOh+zyk9FOU8JT9FECsTjLwgf+dSNZU9UP"
    "AEkjukWipCFNh3gjYSZpJg2mnkzxxkhNVbg/Bbcmzaa1OLUIHabmCE8BHVr6b4UIeYURZpCGk009je0k/FZK87L/H5bk9HSa"
    "DFKSZhZ/nNjDykVymkXiKc1I0oRs5ijL6jRBNCNB4iyT1UwIk25enskiuRQ1yAizSdaklkU6jve/1Nf5Rme/pB5jBvWwCQZz"
    "GGydBLlGSIaZVGLgXZe0lYQlhBrMTqZIhgJiJEI8LQxKExbRBhn4FG0+QF47IqlxzZCEIR1a43Jqz9fNC5NqCU+DjfjGWcoz"
    "qCeT1JQ8g7TsX8/IZTG93OrWfciaLGlqmQg5IU2GqUBInvIsl6BIduTx9Akto4GArSRnMtDU0s9QaXM8ReOnLTsj4QZbH7Lc"
    "PDQtncmZOucgKdjn7Ul0I/OjRkIJzhixMhoYOsTkIBDaOugm9qH6KZZOgGFQTHq8UQm2XOeShfII/Qv/rQy/"))


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("output", help="a .com file")
    p.add_argument("--force", action="store_true", help="replace an existing file")
    a = p.parse_args()
    if os.path.splitext(a.output)[1].lower() != ".com":
        raise ToolError("output must end in .com: it reads files, so it needs MS-DOS")
    makecart.save_program(PROGRAM, a.output, a.force)


if __name__ == "__main__":
    run(main)
