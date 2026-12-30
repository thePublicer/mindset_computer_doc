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
# examples/mousetest.asm, examples/keymouse.asm, examples/hires.asm and the game of docs/first-game.md, compressed; tests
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
KEYS = zlib.decompress(base64.b64decode(
    "eNp9U89PG0cUHht711hxmkolaUVFHk1AaqFuoMoBB6VFwU5RA6YxUYpoqyz2gLdZ76LdWailKkXiUkTzJ/QQ5ZgeckCRKcqGxGpy"
    "qKyq6aWH9BJUZVS3UVJSAgjhvhkTsPojljw7P9773vd982bzxhN1oYV0LK1cKdSR0j7vszq+18+7fSxeXf8S4Fu+O8oTdYRc94f4"
    "26S6HQvyBz7e4GNN3lGF35MR18h1CPEXCT/g8+6p/I6P/0UK5FSpmV8hyqfvqvO+0n62MU9K+6c3m93H8wdLDzdbLxnk8qp6ea16"
    "2vTsNFhJkPK+uQv+SsI/U9njBH98MHtCEdHHlDWV3cWEMxLg467v3UDXn6yukghcWlPblFX1GHKxr3ojCu/1Sfxt8LAAFxvlP8TY"
    "hkAza/X2cut06wHyqPW28jIhavkNpdB4tNQ827ShfqVsqoWgXGzhgoTUb4f8hcaWUnMhiEOx6bv9G6pcH8Tplip3DxZ/kNUUUa38"
    "ZFd0d2Ox6t20goZ4NxX0c2GE8M+J95OCzi1cI3yCeL8p/KIwcm7AP7O+Z7JuYQ9Zbrh4QZkLfsCvkuGrwPPk5Mn7j8qKt67wUeKV"
    "Vf4R8b5WZ477Qy/Zb3qf4Oxw6Av7kLelzBx/LUTcV7w29ZI/tFggT5cXM+TpSpcCIbvO61XLhziQuQThb+Ho56/jGBARy08f81eJ"
    "96vCfaT4TWiJBXkdKa8Wz83vXVRRg1Y8d2NFXagnHXcXwwg4fetI8suGvvol9yES/Llyf312i9+uaMWFALm5FBg8/ELgSHfXpD+g"
    "8sXKh/d/L74fH05Bz0Av9CfPpOKRcCTca1EHWJZCv25mHMrAsBwK52negamsblB5lrNcR4yT1HkHekygOdfQmGVDBrOjkfCw5YJJ"
    "aQa0amgUhrI6wmrnEdwyMVU3XUajoqCIndINA7KWkUGAKVNGYMV2SLQDm7KA6TnqxGBMtx2GsSxbQ8LI6+Y4OAwR2iNh3De3eeYR"
    "VzAEnUUhxWzNHMdoyhi1HdDMDIxSOuFgQTAtyGp2DrLUFpT6xpA2lpdi8JBlRQVtDBOnNDvjtMOETR0HcUEb13RTqugx8yInhkw0"
    "GwvGnXQMRrX0+UiYpBidgA6wxqCz6rAABWa56RohUXhvR38CXBMFSQk21TKQGkoOCg81BmjjUXBo2sLbiT4D79wBH0KLa9wROrdN"
    "AN2EtG6nDYoKNAdG9XHx0VA7Bom/rWGiDWOagwL6WCScc9Fvk07iJipmggHam63hKS8DadpgyVyB1S7Bxi28xp3LioS3Sz9fWceR"
    "GmmRcGpCS9MY9IGWk9H5bV8dZk2g9Ei4X0jbUdsO7B/8ojKqWuMU9rIgNYa0BcFd5zHo3+8A/uOXgLSWozhJCrEOTpAANgcCdGwb"
    "LhtRxJLO3Vci+gd3oEXSkcnyRcWAmNjr5DR1XIPFQLI4Gz8dh1PJ1JDkc/Z0cuAkJAfiKTjR04/M/ie45gDbWXTvFF4uvl1Wc7Lb"
    "F+I68XkySxjC0DSGr4waRhQGDaphALPz1e6uSU9ITNG7WYoWGxbKoqbljmefm17zOKiZwSWRZpK/AZowcJI="))
HIRES = zlib.decompress(base64.b64decode(
    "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"))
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
4. Press 1 for the automatic tests, then 2, 3 and 5. Press 6 and 7 if
   you have a mouse, and 8 on a Mindset II. Leave 4 for the end.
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
            ("MOUSTEST.COM", MOUSE),
            ("KEYMOUSE.COM", KEYS),
            ("HIRES.COM", HIRES)]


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
