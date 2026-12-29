#!/usr/bin/env python3
"""Make a floppy image that tests a real Mindset and writes down the results.

  testdisk.py test.img             everything on one 360 KB disk

Put the disk in drive A and switch the Mindset on; it needs no MS-DOS. The menu runs the
hardware tester, the accuracy test, two speed tests and some small programs, and writes what they
show to RESULT.TXT on the disk. docs/real-mindset-testing.md shows every step.
"""
import argparse
import base64
import os
import time
import zlib

import accuracy
import cpuspeed
import gfxspeed
import hwtest
import makedisk
import makeimage
import makesound
import nvram
from mindset import run

# examples/testdisk.asm, examples/minidos.asm, examples/pointer.asm,
# examples/mousetest.asm and the game of docs/first-game.md, compressed; tests
# assemble them to check that these are current
MENU = zlib.decompress(base64.b64decode(
    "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"
    "Lfi/ei/MSbKo/h89MJ5g"))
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
MOUSE = zlib.decompress(base64.b64decode(
    "eNqVVF1sFFUUvrP/s7BNJVAfiPVIpKGhNF0UEipZWdNtRVqq3YW6IQamu7d06e7MZuYu6yZKICvBdUPEF+OTQYkJCQb70Ci1"
    "MhRqLEiqQjDWB15okGtI8KeJWwxhPXd2tyAxKvMwM/fMud/5vu+eM3fO1Mljh4l/Yu7EKTuZrjdP2vlSG58jLDrlqpMJqUS3"
    "OPld6Wid7PBzyWa+5OS/SsXGOvnSbPGzt+x8VjJ/dvGrEv+CsBWm180vS7yRsEfLiJAP1MkufYyfJOach49J/D1yinRPP+Ha"
    "s8k9+vj0rTtNHyTJsSWy9b69r4jpZ284DkyBfHq/zJvIjmh+ynP6isyXk1FpuoH9IPJXu5bIlfqFQ0tl980thRn5PAtIj0k9"
    "tnLIcbhLys/bsosK5zeJp70ccm24yOzlTiLYSJll/YHiPlu+vMrwBsqdtks3AoUdjp2TFv6fo2S6YePyyYrujW7ukqZc9WgE"
    "0hkJFhv2y880XJGNRSLoIUhs5Dl+i5hRN79K/BcKF4Ul79r5d6TwLeqwB+rl4kGQ+fekeHCFzL/Bx5Myn8JHk8wniJWPEj73"
    "ktK18U9JaY6fIKZN5kdIMH/bpX9iej38DXLmQ3txHX+NFF+x2RsR8W2Qi4fa5NKMfCHnKP1YmjGPe/K3G/XV8kTO5p8Yj5PS"
    "bOm3F/lOYiY8vIO8bL7uyc9v0xeZKj6NvXbzHQ9fQ/JTjgPlk3b9mDntwQMLFLfaZh85vM9RdPJmMgK8gXR1Xftd0JHI5Mee"
    "CebkdnLzj8ldo3XjbrRHmdwj37TtIbsK188slgtnRfXSjP/yOKqZ23+urffNZfJE5hdBsvcr55qxxXLz7eL2+uav93oQ/VT5"
    "hcx84S7/qKzkv7RN7nAedV53gmu367jrffeI+5z7ivsn97x7g4eQzZ4VJOrZRHp6t4VDEAmFIz6vz9uhUQPYEIWehBo3KIOk"
    "ZlAwkloWUtpemqIqA6ZZGUk6yEBR45BJPwtBFWgqk1SYpkMcMVp93qiWAZXSOCi4NWPQFitZGdAyDPzrIJaCVeshocaGqNEM"
    "2iAM6pQCUwaStFUwEduziWTSqmsVtFDEm04tqAElNoxLa1sihTWhf0hhENMyKjMgIXTgMsF83piGn6v5FfKGkqKQTiox2gph"
    "DVKKPlyJM0VnLTCIMuirSiqdpEiCDaGGAU0bBsXweRVM0tIVNWnUgmsa03DBhhLqbsha/HLInmV0FRQd6cRboUMDVUM7E2ja"
    "ghhLaFDNwTDNtVdqt0LIiLVbXH1eEmY0DUS4s16kknB3b393tCaib3PX85EW9H9BVYWIUNMKEWWY1uxuq34S51IDud+O7lAn"
    "AlUXgwndYP8TJNLbH+zrCAu9LdU8xYBBRf/vrcH+YBQPXUtVNtfo3PMviy//AtMZDEce3onqlwWAh3bhPgCfN5zGDmqHzaCk"
    "QKdKPFc9PtEhVkKPaF5Vy1bbRaeGAdYmoVO1ZCp6takF5L1pbKn2e0IFQ4sN4ygS0QLwD1cwpmuIK64OLatCHzLBVrQi4ZSC"
    "MwThim9YwW9NczIHemL3EMMMsrYWsSZaRJ6qReICTkSerkXQYusi6/CU0aAaCkbWVyI1FBCEKxMphk0Y3QKJQcvcrJKrDjKO"
    "qb+tDVa2i8Z4gEb4gZKdD8DDSrzhVFlzhz8qZhm4PdQT2hqB/mAYunvFX42kNMtiRcWWUlmlMIar7jFNw7FkLEn//oujyaR1"
    "hJ1WI+g1T3EWDTGVa/FILd/brayFKaZqnNwDJ0f+Al7owJI="))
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
4. Press 1 for the automatic tests, then 2, 3 and 5, and 6 if you
   have a mouse. Leave 4 for the end.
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
            ("CPUSPEED.COM", cpuspeed.PROGRAM),
            ("GFXSPEED.COM", gfxspeed.PROGRAM),
            ("SETTINGS.COM", nvram.PROGRAM),
            ("CARD.COM", makeimage.screen_com(2, colors, makeimage.pack_rows(makeimage.testcard(2), 4))),
            ("ODE.COM", makesound.sound_com(ode, "ode")),
            ("POINTER.COM", POINTER),
            ("CATCH.COM", CATCH),
            ("MOUSTEST.COM", MOUSE)]


def image():
    """The whole disk. Its boot sector starts MINIDOS.SYS, so it needs no MS-DOS."""
    now = time.mktime((2026, 12, 28, 12, 0, 0, 0, 0, -1))      # always the same disk, byte for byte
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
