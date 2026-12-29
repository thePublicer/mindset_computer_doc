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
    "eNqdVH9sE1Uc/17b9e4qG1tcJj+0vpG5OCSzLWMmqMsmVkQB50oy6QxSrier63r1eg1g/IMxhp5FQ6JoMCqQhsSAf5DlYvpD9sNL"
    "KERLxv7AOf5gW1AP61xwhk0hnO9dN7bFxT+8y7vvvc/nfT/f9z7v7t15o55ONenjccTa6d7hkuSJpYn075NntLvUeaudBe0IlbFW"
    "st2mjLWaBchYHfipdUO8mtWuQdzBprssHq2NavHE6HglqzebtKOgeUCmtT7QXgT5nY9MLZ2qveP2clq8olDZMolxXM+WPbVSeuQu"
    "LrC/zs7S4rHU5/Q5F6vJBRgvTP1Knzt/n/Y27kR/TpghW5yAzdly+afYDlNHrsvyXpGddYxfHqW+61BdrNpkJWto1Cv12iCMe4/g"
    "q/LJsiBEc43ywFQlYr3UAO1VM9ZHydSToGX1+GpWL8OzxZDWqz9mXc0+Pb1a/E37DLSzRjdmr2ZzdfmUjHUNSfyEZGlvgfaB3kiS"
    "tUO6t2qAwqQhs/eezNWTa3C+g01+T02NJs2g1UKsCI94HKqGOochYnb2HeuoI55KDyZtoD0Axsree8niGH/58g3qQucgbNcoUD2y"
    "Kg84B6dufjh1Ux5uUT3KsuxEi3rCziqQncBeTshFq9hEPUVMNIs2Egokc2K/aWq0XzPHK1j5wuWR+A4mLjK93qVJBLLb0pkpHZvG"
    "ZadG44eYkxVs/FPm5Cq2f6QgXsYetq9g08Ws8nB2Qj1sf5U5bA/jdhC3v7FAUbIeEjY4c6azzzT2FxZ0Xu3xMs1Ya/LUa/JQ5wiN"
    "VWS3jbwu6x8xye4luNiGzttI/EFNA6WYsGyPH3qPQ9IFKQ6UUgyQZahJCnJmLO+85dTPUmlv0de6sgTj6R4mx6TPMzlz+hKTJ5Mm"
    "SFG6UkjY04RQZgkKFNZATyt2Er1Mblk6xOTuTx9gckX4kSoGUohJf8zg6BzM5ymMMZjY4xzM5WL2VSwemLORl7artpQfrK2QoHuG"
    "S2J1FWybXopNqxqqGpJ/nDxFZV6ITtHqzLSvMHi3UxSlLCfrWpEzKStnmDFSEDMYn0H+YJJApXRQyjHWYe42UQ2I8wWDSGr1Scgv"
    "8BEUEqTWQGg3HCJsoxAISbDIFcNsPUK1NSgQQj5DYw3ifVyrwX5BcjcHQjxyOhzIx4lCJDKXG1/A+oU9ofnKXy5g96Jax3z2G8I+"
    "I+xFzlpEHgtn1T/HklQsMJ8dJGxzqxDkUYQTeX5BWRgmrCcsBiR+EfFhc6uZQkgSfaFI2CfyC125RnIREvx+FBYiASkgzNemLd0m"
    "hNBa16JelViM3F378B7wKCwKHB+JCOJM7nVjFwKcFBX5f6/qRr7u676IhNoFP7/QjT9nWFFoN7QXLnrFf9Z1E3abGPCFdmO7jLrr"
    "5sx0W8LEjUg7+XS4YCCMRJ6TjLGY3U5ynwsEg7wf8UHMRnhUQxRqiMKbmC11ORDX6hN9nMSLkXlmQJNx8Hq1KJAT/v09Bcnl8NXB"
    "vqh561mkNcPYZJIG+VrHRJelLmbeuFF7CMZupX6hNTfcO+4vpp5gtHVAjnt1Z9oGzov4MJtsaujqi97qoaHqElYqhK3R6VcsDs0C"
    "Y9M+tendb/ExUe5V8a9crm4JkA+W54SQH8+N+Loezbsc+eDMB1c+rM2HmnxYlw+1hbaK6upqFA1JgSAKSNglvI+hyP8WawjtQ238"
    "vvXGluH/lBeR5NsV5KuRO8KtR3zIXzFcMrtJO8EBxfjW9TnMtwjWiLET4McY7iRmMf8MputzOrMj/eCCDG5+ox2d6bfDARyPA4f7"
    "HH5vhFJ8z1Vx4d4dBmDLpq3Petzb0MamhsbnN23wIKdrLQCDb/ybkVnpcOQfxPWdsg=="))


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("output", help="a .com or .bin file")
    p.add_argument("--force", action="store_true", help="replace an existing file")
    a = p.parse_args()
    makecart.save_program(PROGRAM, a.output, a.force)


if __name__ == "__main__":
    run(main)
