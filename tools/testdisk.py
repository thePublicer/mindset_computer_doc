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
    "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"
    "SCfuiuDIqWikpTPSagVvjye/D4DNB17+D72rXc0="))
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
