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
    "eNqdVF1sFFUY/WZ3uzOz0tLGpvKj6y2pjUVSd5dSE9SmFVdEAWuXpLI1yDI70rXbnXVmNoDxgVKKDouGRNFgVCAbEgM+kGYf9kf6"
    "4yQsRJeUPmAtD7QN6uBaG6yhVQjjvbMtbWPjgzO58809537nu/fcmXv3rXo61aSPxxBrp3uHS5InlybSv0+e1e5RF6x2FrSjVMZa"
    "yXabMtZqFiBjdeCn1g2xala7DjEHm+6yeLQ2qsUTpWOVrN5s0o6B5gGF1vpAexmU9z42tXSq9o47y2nxapzKlsmM40a27JmV8mP3"
    "cIH9dXaWFo+nvqDPu1hNKcB4YepX+vyFB7R3cSfyc8IM2eIEbM6WKz9Fd5g6cl2Ww0V21jF+ZZT6rkN1sWqTlayhUa/Ua4Mw7j2K"
    "r8qny4IQyTUqA1OViPVSA7RXzVgfJ1NPgpbVY6tZvQzPFkNar/6EdTX77PRq8Tftc9DOGd2ovZrN1eVTMtY1JPFTkqW9A9qHeiNJ"
    "1g7p3qoBCpOGzN77MtdOrcH5Djb5PTU1mjSDVgvRIjziSaga6hwGyezsO95RRzyVH07aQHsIjJUdfsXiGH/1yk3qYucgbNcoUD2K"
    "qgw4B6dufTR1SxluUT3xZdmJFvWknY1DdgJ7OaEUrWIT9RQx0SzaSCiQzYn9pqnRfs0cq2CVi1dGYjuYmMj0epcmEShuS2emdGwa"
    "l50ajR1iTlWwsc+YU6vY/pGCWBl7xL6CTRez8UezE+oR++vMEXsYt4O4/Y0FipL1kLDB2bOdfaaxv7Cg81qPl2nGWpOn31CGOkdo"
    "rKK4beR1Wf+ISXEvwcU2dN5B4g9qGqi4Ccv2+KH3BCRdkOIgXooBsgw1SUHOjOWdt536OSrtLeqm4kswnu5hckz6ApMzpy8zeTJp"
    "ghQF8ULCniFEfJbAKGugZ+J2Er1Mblk6xOQeTB9gckX4kSoGUohJf8Lg6BzM58UZYzCxxzmYy0Xtq1g8MGcjL23XbCk/WFshQfcM"
    "l0TrKtg2vRSbVjVUNaT8OHmayrwUmaLVmWlfZfBupygqvpysa0XOFF85w4yRgpjB+AzyB5MEKqVDvBxjHeZuE9WAOF8wiORWn4z8"
    "Ai+hkCC3BkK74RBhG4VASIZFrihm6xGqrUGBEPIZGmsQ7+NaDfZLkrs5EOKR0+FAPk4UJGkuN7aA9Qt7QvOVv1rA7kW1jvnsN4R9"
    "TtiLnLWIPBbOqn+OJalYYD47SNjmViHII4kTeX5BWRgmrCcsBmR+EfFhc6uZQkgWfSEp7BP5ha5cJ7kICX4/CgtSQA4I87VpS7cJ"
    "IbTWtahXJRYjd9c+vAc8CosCx0uSIM7k3jB2IcDJEZH/96pu5uu+6ZNk1C74+YVu/DnDikK7ob1w0Sv+s66bsNvEgC+0G9tl1F03"
    "Z6bbEiZuSO3k0+GCgTASeU42xmJ2O8l9IRAM8n7EBzEr8aiGKNQQhbcxW+pyIK7VJ/o4mReleWZAk3HwerUIkBP+gz0FyeXw9cG+"
    "iHnrOaQ1w9hkkgblesdEl6Uuat64UXsExm6nfqE1N9w/7i+lnmK0dUCOe3Vn2gbOS/gwm2xq6OqL3O6hoeoyViqErZHp1ywOzQJj"
    "0z616f1v8TFR7lXxr1yubgmQD5bnhJAfz434uh7Nuxz54MwHVz6szYeafFiXD7WFtorq6moUCcmBIArI2CW8jyHpf4s1hPahNn7f"
    "emPL8H/Ki0j27Qry1cgtcesRH/JXDJfMbtJOcEAxvnV9DvMtgjVi7CT4MYY7iVnMP4Pp+pzO7Eg/uCCDm99ox2b67XAAxxPA4T6H"
    "3xuhFN9zVVy4d5cB2LJp6/Me9za0samh8cVNGzzI6VoLwOAb/2ZkVjoc/QfMppux"))


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("output", help="a .com or .bin file")
    p.add_argument("--force", action="store_true", help="replace an existing file")
    a = p.parse_args()
    makecart.save_program(PROGRAM, a.output, a.force)


if __name__ == "__main__":
    run(main)
