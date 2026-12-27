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
    "eNqdVH9sE1Uc/17b9e4qG6BzwsD6RnBhc5ltN/YH6rKJE1HAuuKGW6KU3skKXW+5uwYwaiiV4LGZKP5IUBNGKv4BZiGmf/SH"
    "jMElFtSSbX/MyRLdppAzdUyyZJtiPN9rN7bGxT+8y9333ufzvp/ve5937/21r46ON+oT4bWslb44tDLWvTyauDV1TvuT+tpc"
    "zILWRSXN69geQ9JczgIkzRX4rfVAuJzVRiBcwSaCJpe2l2p1ddLhdazebNDeA80FCq19BdpzoBz7wNAaUq3BO/fT4lCEShXJ"
    "jO2XVNHja+SH/8YFDtcWs7R4Mn6SvlDJakfzMJ4fv0lfuHyPdhA3AjejRkitiMK2VIlyo/NlQzAdNB0vKGZtEwNj1LdBtZJV"
    "G81kDk69VK/xwURL6WNFPghMOpX+mdK1bAvVT7eoSfN6MuwYaAN6uJTVi/BIMaSp+iPmUvaJ2XLxN+1T0CKZZqe1nE3XZlOS"
    "5g0k8ROSpb0G2gndSZK143pLWT+FyYzM63dlRk5vwPkVbOw7amYsZgStBjoLcI9HoWw4dB0ko73vZLCW+CmvjVlAewAyszr+"
    "vMk28cLAr9SV0CC8pFGguhRV6bcPztx+f+a2cr1VdUVWpSZb1e5iNgKpSezjpFJgZaN1FDHQKFpIyJON0cOGmbFLmjGMWOXK"
    "wGi4hQn7mYtNy2MIlAZTKFk4PovLzoyFjzCnERv+iDltZS+N5oXvZbusRWxiGRt5KDWpdll3MV1WH34O42caCxTE6iBqgXPn"
    "Qn2G8T+woH2kt4lpxlpTZ15RhkOjNFZRGizkc9WlUYPSsAwX2xy6g8Tv1QRQEQOWTXAQ64a4A3o5iBRigExDjVGQNmJ5+7Rd"
    "P08lmgq+pCLLSO84k2YSl5m0MfENkyVjBohTEMkn7OeEOD9PYJQl6NmzESuJTUx6VWIfk74v8SaTLsCv+AoghZjECQZH+2A2"
    "L8JkOhN77IPpdKfVyuKOaQv52D9iiXNgboMo3Tu0srMWsfv1Qmxa2XDZsPLD1Bkq+Wxghlbnhj3I4NWOU1RkNZlXcdoQWTPH"
    "/EgKYgbjc8gtJgZUXIdICcbeMPYYqHrkcft8SG5zy4gTeAn5BbnN698LRwjrFLx+GZa4jmG2DqGaauT1I3dGowLxbk9bhv2Y"
    "5G7z+nlkt9mQ2yMKkrSQeyqH5YQD/sXKn+WwB1GNbTEbJeyTwkFkr0HklTuqCwssScUCi9lrhG1uE3w8kjwiz+eUhSHCujpE"
    "r8wvIT5k5IwUQrLo9ksdbpHPdWWE5CIkcBzqECSv7BUWaxtNPQaEUJVjSa/yTZncPYfwGvCoQxQ8vCQJ4lzuaGYVvB45IPL/"
    "ntWNbN1X3ZKM2gWOz3Xj9zlWFNoz2rmTLvrPuvWE3Sl63f692K5M3Y0LZtabfMQNqZ38Oh6ftwOJvEfO9MXsiyT3aa/Px3OI"
    "92FW4lE1UagmCu2YLXTYkKfNLbo9Mi9Ki8yAxsyh26IFgJzu7xzIi62GL97qCxh3nEdaM4xPxWhQfgpOBk21ncYtW7QHYXw6"
    "/jOtNcDdo/5qvIrRNgI56tXdCQvYr+LDbKqx/mhfYLqXhrJrWCkfdgRmd5lsmgnGZ91q49uX8TFR0qLirVyibveSH5b3CH4O"
    "j434ugktumzZYM8GRzZUZUN1NmzMhpp8y/rKykoU8MteH/LK2CW8jn7pf4vV+w+h/fyhTZklw/uUF5Hs3uPjK1GD5NmEeD+3"
    "fmjl/CLtBhuswLeuL2DuJTAnxrqBwxjZX/MYN4fp+oLOfE8OHJDED5d5Ppxrt8MRHE+BB7c9+NsJhfheqOLArVkGYPvWHU+5"
    "GnaiLY31zme2bnYhu6MKgME33mZkVDq8+w/dSZdH"))


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("output", help="a .com or .bin file")
    p.add_argument("--force", action="store_true", help="replace an existing file")
    a = p.parse_args()
    makecart.save_program(PROGRAM, a.output, a.force)


if __name__ == "__main__":
    run(main)
