#!/usr/bin/env python3
"""Make a floppy image that tests a real Mindset and writes down the results.

  testdisk.py test.img             everything on one 360 KB disk

Put the disk in drive A and switch the Mindset on; it needs no MS-DOS. The menu runs the
hardware tester, the accuracy test, the graphics speed test and some small programs, and writes what
they show to RESULT.TXT on the disk. docs/real-mindset-testing.md shows every step.
"""
import argparse
import base64
import os
import time
import zlib

import accuracy
import gfxspeed
import hwtest
import makedisk
import makeimage
import makesound
import nvram
from mindset import run

# examples/testdisk.asm, examples/minidos.asm, examples/pointer.asm and the game of docs/first-game.md, compressed; tests
# assemble them to check that these are current
MENU = zlib.decompress(base64.b64decode(
    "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"))
MINIDOS = zlib.decompress(base64.b64decode(
    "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"))
POINTER = zlib.decompress(base64.b64decode(
    "eNqdkEFIFFEYx7/53rq7ZKyzJUsg2EYEXSrnEki6W10rCGJI6FR0sVPYeOgiI8vGPJSUELq6zDE6NYddJ0JZaVdkLu6hwA6m"
    "mE+WGjYxV7eavtFZM+vU93jz/97ve/N/73vf8wiOaz9iBRmUhTwccVyrxXF55waOhjeRx7aQJ7ZRHJdGy+YZZnYz8wYz77Lc"
    "Bo4kNtFsUPkHmm2MJ+IsFrFnJKuNLE46X8QDEGMgXkFuBS+FV1Db0VOrCFqM1pmlSH/5Na7g8k/7NBPPQfSCuAfiCYh3IDyw"
    "JCehlSxwEj0dWmtPctDWL66iVLWUxadF/4A8A0fOw3Xn1HmPvOffrKHiFRBe8qzEeFaleY7RglFym+YFlim1L38s0g0nQoUo"
    "TCVBHAO7gaIDZqnXEepzhPq0Qo4bixTta2wKpCoqC7HILV6x0HHvkLuyoHxTvDxEqcMTjlucTW3QFmWOl2cE8spMNSS9zyyx"
    "y/3T8fiLK5ntmwOrV4d3yjDwgTxza8jCLpprqLX0dkmDoa1OF3PrBGtorvswDz6sYdF/vu75wdbur9rRt+FP1HiLL6Cn6KOF"
    "eIXXWGcVH6OyONxIS0PMTkucAIt99uHc8HYJhlihBJxAESjOQg9Mwn2QaByMyf1MpuF5B5kcsIkQQPTQviaTD7D2f+1jfzMA"
    "XZaT413PHqaXItNwKLzauBGkY3qg9UA9PdB6oHuAtB7oLiA1jN3/grq+52DsO0UDp6aC8eclDMPwC4aqqn06RFU/+iCren6i"
    "/1b1v7Tp1/TfPy+IX645Mj0="))
CATCH = zlib.decompress(base64.b64decode(
    "eNq1Ul1oG0cQnj2Nz9L1fLoEx4gE3KuoS6BQJNyWQm1Vrn2kJkrtSo5DKfl5CuStKKdAWygKR3+ES0ha+m7HFPSYkoOeJCqL"
    "nrBSqqNxngrOg+K+bJE5tQQcpTa57p3jNEpK+9RZdme+2W93dmZ2x+TA7lROYUmG+C0TBAYGOSNsd764sXINSwEoqJzeGNzo"
    "muT568R2ypJQfRlLItBXCf0EKtGoMczOfIwlDug9aPCIwFYeA2wN+nYZL8NKHcsRoCpXUIXCcVH/IcUuvehuYrZNfwa6A/QS"
    "0K+BvsfRGtAIyZ6kVwj9hugJHiG3QT+EclioJrEUAvo9mGtc6TDQ/RwNwG8fueWQWJ3G0gGgV1k4AceAJoHKHL0J2QN6QkDQ"
    "eFcSsE3zCZmBO1Z8/ZLlJSn1N3gJCdBfiRkAWzYhZT/3kstz+NMSh68zrf1pVb706kAPQgWIwbFk/brEb8W34q4JQbvTDu2a"
    "IbtjROyOVb2GK/6ZhSmBlW9hSiyoqK8O6g1hY9N6Z97gvmOxTr1bCYMBtmMtIa4cxOvC1t18Pfb5iAEzF90Inv99kRUzdnUU"
    "ywSq+7EUhba1yrMEDGIPaS+wo0Njh7RzY0quz3OTyrab3zmqhe6t53eOaVx8vTAcRONZ28k3w0qrGM5xYnjrZjGm7dKLqAW9"
    "Fm27baEY1AY8uw9W+X1IulY+sY8V6hkPPexj17pvLZUxwMAHXLw2rpALAVMhy2W0WHNZCt77DUjqXWQbCEQVF1RxfBGyRxZO"
    "Ci8Ol1G3gvq2cmFwvAjZUVfi0WtjGOhRaA+4LFXzs6FSH1DWvWH264SGKspwgt55cNr/BFpo78d8ZS2J7B0c5khyjZ4PvALG"
    "sogjLui1iFWQJFx2cJXfwhsnqptYmYL4jyYZsZ3Tlp6Q2D0DLqPk+j0GtG9b8EiIv2YmZ9KqEovFlKckNT2vZpTRzNxEWpmc"
    "mJt8S00fmTimKjPzano2rWYySmZ2YpLhtPLm8bm5mbcBanJe/iUWSFqzh86svz+dr115bbH7bX+tsfZGy/1jN26SBOHsWQCT"
    "WTJEo55PgT1L7rE+7fO0J5eh6LNcl2e+4MMcIj7rn33wbyK1erXj9OqO4wPHZdORnI6nW+B0HjgeQ3J86DMc+Fvv+SWnJXna"
    "c/rT5zwK3mw+/pRms15/HKdSzSekPtU7/u99sXe79iSGXgxP4f+QvwD2GhB/"))

README = """MINDSET TEST DISK

This disk finds out how a real Mindset behaves. Until now, these programs
have only been run in an emulator.

1. Put this disk in drive A. It must not be write-protected.
2. Switch the Mindset on. The menu appears by itself.
3. If it does not, start MS-DOS, go to the drive with this disk, and
   type  TEST  and Enter.
4. Press 1 for the automatic tests, then 2, 3 and 5. Leave 4 for the end.
5. Send us the file RESULT.TXT from this disk:
   https://github.com/thePublicer/mindset_computer_doc/issues

Only RESULT.TXT is written, and only to this disk. The automatic tests set
the clock for a moment and put it back. If you switch off in the middle, it
may be wrong afterwards. No other setting is changed.
"""


def files():
    """The files on the disk: (name, contents)."""
    song = os.path.join(os.path.dirname(os.path.abspath(__file__)), "examples", "ode_to_joy.txt")
    with open(song) as f:
        ode = makesound.parse_song(f.read())
    colors = makeimage.default_palette(4)
    return [("MINIDOS.SYS", MINIDOS[makedisk.SECTOR:]),         # the first one: the boot sector looks there
            ("TEST.COM", MENU),
            ("README.TXT", README.replace("\n", "\r\n").encode("ascii")),
            ("HWTEST.COM", hwtest.PROGRAM),
            ("ACCURACY.COM", accuracy.PROGRAM),
            ("GFXSPEED.COM", gfxspeed.PROGRAM),
            ("SETTINGS.COM", nvram.PROGRAM),
            ("CARD.COM", makeimage.screen_com(2, colors, makeimage.pack_rows(makeimage.testcard(2), 4))),
            ("ODE.COM", makesound.sound_com(ode, "ode")),
            ("POINTER.COM", POINTER),
            ("CATCH.COM", CATCH)]


def image():
    """The whole disk. Its boot sector starts MINIDOS.SYS, so it needs no MS-DOS."""
    now = time.time()
    disk = makedisk.create([(name, data, now) for name, data in files()])
    return MINIDOS[:makedisk.SECTOR] + disk[makedisk.SECTOR:]


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("image", help="the new .img or .imd file")
    p.add_argument("--force", action="store_true", help="replace an existing image")
    a = p.parse_args()
    makedisk.store(a.image, image(), a.force)
    print(f"wrote {a.image}. Put it in drive A and switch the Mindset on, or type TEST in MS-DOS.")


if __name__ == "__main__":
    run(main)
