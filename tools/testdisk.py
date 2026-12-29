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

# examples/testdisk.asm, examples/minidos.asm, examples/pointer.asm,
# examples/mousetest.asm and the game of docs/first-game.md, compressed; tests
# assemble them to check that these are current
MENU = zlib.decompress(base64.b64decode(
    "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"))
MINIDOS = zlib.decompress(base64.b64decode(
    "eNrtVn9sE9cd/7539p394hgrpF6gUXJVl9NCUYYnLVq8QGFdMtISahTSJkqhRCRZMrSEnc8EEH/YM9t8OPOqqmo7df3DcjVp"
    "wB8hYpJdusTpgY3KrDhCQ5lYuxRCeelVVUg0cALk9i4JHX/sr2l/8v3j3vu++/7+ft59Ty9/o7lp949bGvaKgDECfBjy+CEG"
    "O2AAWPKkY/mP4MT9B7GpXkCC5/qoA8Ys8BcLqHPn7HfvRD7fEckEv0B5Grk0AkmEc+v99vOQW98c+Ex3hzTAjS8HJqXQNgzN"
    "LQHrl8wmGj114qwtrdjPOy8IkHPp80zendtQTPb29vnFrj7/IfFgZ3//gCL6lU5ZqRF39B8TD3Uf84qKfEzs/GlnX38xgSf0"
    "f6DW0zpubnmwNHQ5NhUzW+2VPOkETxI2kuUJ6eL4WHosCCkXJN+FM0OXz9y4J2X5IPwe2HIS3gPpUu1RqFFrN5GaoYrNhJ0y"
    "lkhDzuMgjNWQVBEsfOCszPDfI/b7SY512ymMVvH01xb6CRqt4enfgH4KDGTp+CYiJY5CnNlIHIfchonzux4cqOCdlUtDbkxU"
    "CYh6yy04v8UivD92B4JbDcXurVKKwllOn08iWNQ5oxVdrAEiqY0lsiAFe8qWdasU3F2GlmLMRJSZECo7J9AvEH4OCT3I1oPs"
    "2xF5DxUdQY6TqOoW2vI0/v49VP8Wt7WD23YTbf+M+9FN9GIlfmkT3rWFM3yRPOWgraD5Wtag29Gm+Sqk2H6sXjtb/23FSmcM"
    "/W4lkzDxbaXXGKeZ4NZ89J4R0doiUwWNzhv6qO88yrnbhkHBy5eZPZNj8lcN/V9t9WRwd+Rix+wG45Fpz3WaMuqLlc31NqW0"
    "XpTvnHI0/eCK/8vIdvwClQ39c/t15dOXaK8xLNKDxrCN7jf0HHsZeQ3RFsMMR4ruxzwVQVKfktR9WNC/4mkJSNFiKdqKBUnd"
    "7ZDUV0C/5jFiWTUbum3A+G2sedL6RSnaCGgqQYiesqUDJXyrFGtkIdFLmNphn7ComaXX6E5OPk7/iZMY5EC0ofyc5SrlGH6s"
    "b4Cq5UrO8VenEw5SpyVtMNjK3lsNNDkVmd4yo45HAxvjhITTrlj65g/VeY8RzmJ1jp7DjXVzysLbdRNHsDpRvbhHXVTz9O/Y"
    "c30EUxfXLheN37YOpVEhltazSStoS+FtPIFAWdxG7GnFEQeSsJA4JgzMGd5GEHMSS3uMVBB8nvTCmTaGVICcGHU7GGDcGKQM"
    "H4Li6o9Ty0ZoCVx+YfyGRZ1saorl1b/Gpn4GPvb586TvX4nzpv2nszzzBglM4haSALKCOxNxs28+ZAgdPcHPPvuQvoXod7G8"
    "mWaQWZhn1W1OwtJVa13EfldxqXPmjmaRmtnaheQ5lkVBYw9Wzg5E7yJ5YcxbmjrMoA6KI7j1liKEs+KNO/o/TDt8hTBasXq9"
    "hsXTKQJmUtmGwjMgJJjRK0j+s1kV1VlCVHcpu8xuFm6Ucc853STAzb4DUTOahvI/GVxgHU2Cn5sNPzpTM6EvDBSZztPwNPLF"
    "mb0DqIOhoMx0e8FL9qQQjGCWA0d/hdoF+WgScPVc3Thr1fie337kJdHaUsLVukkFbyLYKSx8IFQy1XgZYdqmMkd3IaFdft50"
    "iJrLw60VgFhgs68ZTIxB6oLXkcKmWBWSney78Q3/FBJkO/0KZEvcTbTZieVRzCYR/SWwptgbQ8tmIRc1de5DYx09CSx0s8bq"
    "vD0dGDR9qYGNGr8GYQyCxryNrZRxWFw4bW6lU5ZGdndL62uUopBRTfxfR6w/0WfHJKLPrEh7Sz88DK+u1f6Pr6805cXA14uC"
    "1qJqk/ofkBb9jdfxvp8bp5bgzLoObc/acQrm3vfzDFWpdfDM77wO+zteB1tdbHW1F7SdOyenw2mH9p/8i1iNadVqkNEKJwnp"
    "XkekkKfvhm7CckjzOravVtLM40DEXU7UjDphNxTfN8N5xP6dG48P6Eh+y0xdgXWpkNhITknlZAReebW1Jbe+Y9/r+/1kdWxf"
    "XNSd8Y0EZaqz49N2pOlnO7W9DS17a154uRnYjF7bil0D3X7xsSHd5BeV3m5R6fYrqzO8r1/skvuOdIs7ni8m/3WEF5P2gYA5"
    "60Wl81D3ivqK5kBAETv7u0T/YJ9ysFcc6OlhjgYf+w9YcSn2yAM/f+TiyQ/BE3pC/wP9G3QA74Q="))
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
