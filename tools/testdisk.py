#!/usr/bin/env python3
"""Make a floppy image that tests a real Mindset and writes down the results.

  testdisk.py test.img             everything on one 360 KB disk

Start the Mindset with MS-DOS, go to the drive with the test disk and type TEST. The menu runs the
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

# examples/testdisk.asm, examples/pointer.asm and the game of docs/first-game.md, compressed; tests
# assemble them to check that these are current
MENU = zlib.decompress(base64.b64decode(
    "eNp1Vn1sG+UZf+/inhOviW8MBUZZ83rcOqjMyU7bDFz3w3VMmubLi500VaFwsa/JUfvOu49k1iRWVK3CTcmqfTJRtlTVpG0C"
    "1G0RpAFZLdbasWHxObTCH0MBtrczk9BAXUurZc/7ntukA/zH3b33Pu/z8fv9nud85fnewnMrvLM7qoHDfzy+Wjz+VfH4GvGs"
    "cJeI0FwDqorzp4U5tKkasJrmb/TNNlUDtWSpMru5Gijf5idhD5nmyEGPGXVtf9tILWZRtTW6yr41GI6usP79WKny6rupxZ+W"
    "uN3mualf/JA7411be8W1P99C7edQbzXwBOfj/fyL3GP8x43rmvSm6aY3mlyjAywscTzg86by3QJpr2e2ciXbuNdzsXKp4r7K"
    "u6+6PStxtGjzlyrllEB4dLFyIIrsW4dLH03dNNXlOb5WPCPcJHJTkzx5lNtz4IxQ+1ulvFuoNZQfFqhl9zBzN3UvT/ye+VAz"
    "c/pxwx7IIDQctezbrnfEN51yVtAHRD1u5MwG4kPM7e+WUsu4Xp5uWInLo37Izlcu+KO63VR+yE8If35rA1ng548zq9oN7pk3"
    "2Kqc9pOz/BkhKvbOR8U538pq4FDLJjH0r/Jm8V3hSfIMv/BJ+UaRHOfPX+ZnQ9VAsvysn/yYH0mG3iNP8ydk8iN+5JF3YHGM"
    "Lz/vJ9/hqzeQn/Dll/ykwFe/SH7Jl9/yE5WfW1ycPrXmmA8lyQ/48vt+MsiPrJ7+60m0dRP60Gk4ifaHL4Rfe+rVF7gXFi61"
    "lV4hOb78gZ8E+TJohZ095CH38ycwkfh7DvxXNP9Zvuwnzfw8x5ObUblRJBx/0oPm32ogTWjhIk35Q64SPvXBkSNHyNfh3PkP"
    "uFJrhzhc7vWTN7k95DWO2rzEgT8zxxA5I9wsorNCENR5VpCpRls3VAOl1SHxsNAuzkc9c61fqwZavFPg5rlbxNKa9eIc6gFt"
    "//mT6dflKVhenn57unLlaPIPrSHRNW4becL0798MenAayGlEnuUuVpLl7/tJihshBkuhmyPHOJeSnzHJkn9wlyqXZXoK2Q/u"
    "v8LZ+cb3HEV23YThDnnKLFunZ1ie6lgryoc8jaccz4lVtRZ5UVgr/mq/vUL6LkmiWbTn5aHS+6mpPbx8YDOU5nxBLq0OivKx"
    "tWLtS/JGeJxbheym3ffNInlRDom773v5qLwINbsBbB+7c8mV3MjlP/HogdVCi/fKg1vbZrpRtGHC19JW/rWfHES1sUOtO1Do"
    "wlRHP2ppOytEAL6TX0bfLL3e9LYd6Um9+i7ZjnZHsf1h/MBm2LRbFlsiQAatH+2p1Urnwm+TNYh0oXh84QJ7H4b3nkXwxL3J"
    "vblrYZa++wrytimV1eNoru0QaoOSgdgoNj3Rhyb4E7dVnoxK9grSgGoXKjunNt8lPrx46j6r8ZHvHRYXYejcX3ngOR8Kvxh+"
    "7T8fDcagrS6MeELkL4sLF5XKwXegkw++kzxFPKCfkaTkh/VIxROK3j0x6/HWTsw/I8zxdFQ1hl+cjVYDplyqUFdz/LZqYKrl"
    "LnH+sDi7tRo4mqTzC1hv2QghnUZ32l2s9+ktLsECiq5ynrpUmeWqrbZAR1rtY3qtlN6i+5WXhFu8jwunhTu8R4VzQrt3Rvi7"
    "sNH7ewGhc8IO79NwPy084G2H67h3HVx173q4Tnk3wPXn3g64/sb7DYTQR0LZi9AVoakRIY9XhqvoLcIVfuHHV6HwTPvMupn1"
    "MxtmrJlVqKMIl5nH0WAiNdSbltMjabR9ZzqRSsvxgT6USqTT3f1dKbaIxeNDg7H4LrboumcklUwkOtkiHht0HwY6E+yeHOju"
    "TycG65vp+HbXmzKhZrGl2ramj1nSdsXMTiqmKsUyGcdUMkWpy1QK41rGwlZBVbPSkJ41Mk5e1W04NqqOKxOaYUpJLWM7cCpl"
    "OHpW6lGLowY4knHCymBVz1rYHtfgolq2tMMoWraW2YcVPYvzhmOpUqdm7cNZU5tQLalXGxu3LWzocETFe01Dt6U0nMMZcBjB"
    "4Q6cMXKGiUcV02IuCoptq6ZuYU3HCo2j48lxzaZnlbwq4xjepxbdJDRbGsiq2DYwJBHEhZxSpEUUWSiLpo4z41pBioH3XI55"
    "V9wUccHQoGITLBUb5x3IRzdsvDcHhaimjFMFJaNGltZQd4TGlNLgeQzywClbMXFcsTPjqhnBimkakzQxqNTED9YhWXaur7u/"
    "E4jGlHXc2Z3qafY1+6gzU7WcHAA0ZtA6lhTiIgYgZwFMmVpjHMY45thGXgHnDHwriJVRw7HxepzXdAdeyTiZUxUo0IL8bDyp"
    "2ePMDT3ejnGd16CLTpBmzJgNXss5yAK6VOQYd/ToOoxTeYphwTTGgAeLJpszDGDdpvvrMf5MIck4TWvIKDokZBQYMXkFSNFZ"
    "DjhrAIk4p1jMywaMd5qUaoWyQS2czDhWLFw0HBOIy6q5usp0zTZMCgoVJE7o2WaftNRSGEJSOoEaEEwXQ5ZGZpK8ionKEGTV"
    "4r2aadnBZt9eIE/9tpIv5FS8LcJiJahMgtQe+CgWVMYg8CHFhtIDfbF0d5y9Sbl80qZQ9qnWp2mhXFsZUwU3kxoAWZcWi2GN"
    "g3iu6h587zIcDPgxZQNChp4DSU8arBnGrAgNdSfuVamF4hYATeIWF5Nxv8HsKAiTgKZNE2cwO3pOtWjX0C2mLUNXZepru5HL"
    "uk1DdU97EVMoaExLzRi01yYZAEtFKFQk1EizmTo7DQa5BegCZ8bevTSnUdWeBOMIDeTCDYPJYm4yOaM+MwqOzZIaVTJU6EmT"
    "JqlD2WBmsp6CpteL9CniyrreV/QAEEGRVa5vC+hHYNugIqMR7GV9RncsOiMpJYq+j2orQAu4FoK6vaoYkLMjDfV3DsSH+hIw"
    "bTvxtsT22HD3wOAS36amWnVq3HECuecV3VFyOKsCWtoo5b/b/swuYMLQm3113AAGCh1N2tBlvIvqXlXMnAZILK9AyZmqki3W"
    "K6G57LqGDS3kGnZuOdJ1BdbtUvC0TyssA/O6qndC36kTqll01WTSWbClHqlIK+qPQKWfCsdEQD8d1HQnhWNSoUI09LEtOE0b"
    "iGohxwYAayrWYBHK4+dtyviepb6M4L5wKBQOwmcjXzAsOi3Sw0HcvqED92wDL3FFpylMsjmyNE6BAOv/mh70qQGcrG+C7vh3"
    "6l8JWDT7mIs7YeDZagZm2pbrMLTNIlbGFE2vwzdGm88pMDHWZyREybpwuHh/KgGYtxBveRpblkUYo40vMQUsZx7MP+8jcZ2g"
    "pU3ww30a9K5qLwUNYqDU0uBcGFMLMGz2rYUfvnqH8aHC2xTrW8b6tdXOwYH+LhnXV1eZhu3O5ZUGcedACqvwRTSxdLuCC+43"
    "5w5qBxsQp0/NG4Df7T3b7ojQdeJbjlagXw622tYNVqAbic7/PH3TC98H+KxDEcwgacCXrT0UhgVmz+s6Y2xDQugIQrfDv8J7"
    "4X9Yjv4Za/4f3Ho5OA=="))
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

1. Start the Mindset with its own MS-DOS disk in drive A.
2. Put this disk in drive B. With only one drive, take the MS-DOS disk out
   when the A> appears, and put this one in. It must not be write-protected.
3. Type  B:  and Enter (not with one drive), then  TEST  and Enter.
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
    return [("TEST.COM", MENU),
            ("README.TXT", README.replace("\n", "\r\n").encode("ascii")),
            ("HWTEST.COM", hwtest.PROGRAM),
            ("ACCURACY.COM", accuracy.PROGRAM),
            ("GFXSPEED.COM", gfxspeed.PROGRAM),
            ("SETTINGS.COM", nvram.PROGRAM),
            ("CARD.COM", makeimage.screen_com(2, colors, makeimage.pack_rows(makeimage.testcard(2), 4))),
            ("ODE.COM", makesound.sound_com(ode, "ode")),
            ("POINTER.COM", POINTER),
            ("CATCH.COM", CATCH)]


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("image", help="the new .img or .imd file")
    p.add_argument("--force", action="store_true", help="replace an existing image")
    a = p.parse_args()
    now = time.time()
    makedisk.store(a.image, makedisk.create([(name, data, now) for name, data in files()]), a.force)
    print(f"wrote {a.image}. On the Mindset, go to its drive and type TEST.")


if __name__ == "__main__":
    run(main)
