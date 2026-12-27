#!/usr/bin/env python3
"""Make a program that measures how fast a Mindset reads its cartridges.

  cartspeed.py cartspeed.com           to start from MS-DOS, with the cartridge to test plugged in
  cartspeed.py cartspeed.bin           a cartridge image that tests itself, and the other slot

For each cartridge it shows the reading speed and the number of wrong reads, with and without the
wait state. If there are wrong reads only without it, the chips are too slow: build the cartridge
with makecart.py --wait-state, or use faster chips.
"""
import argparse
import base64
import zlib

import makecart
from mindset import run

# examples/cartspeed.asm, compressed; tests assemble it to check that this is current
PROGRAM = zlib.decompress(base64.b64decode(
    "eNq9Ul9MHEUYn9ndb0OvBRpSMenDMSRLo41BttEmtuYoBWKItsCdJIU+NCe3pYjcwe6eyNsdR5O7YLAvpi9tAr2k8aVJ"
    "DSDHED2ODb2SeiLoA5aH0tbokOOPihYQk3U429gHn/0eZn7fb36/mW++mb/odYldEBP5r2dKY85x+FieABrFifyyTGla"
    "TgJC9HOJuUT2KWbHxByzTVMSe0VkEczIP0yCzkvssMi6MSsQCz6Rv4S0PAkNIvsJx2fhNmJH0W3MypBzpngccluX0JvA"
    "mJDIO5ApTaB3MqXltjwG5Xb5ONyYB0m98YdEVyR2R0igUMg1D8gUE2gqngT2PhrkRx4JuxCqqqE7kimuDAlHhiQUWa4M"
    "4lOR7YMfiomDKLW8P54CioD18VUBTTFQsFTBegUaBuYXRjB7jNkDFLfg8pQp0xeBNQsjiFYAK0IjmFYCc6DRQ0Pz4Mys"
    "l1huNoZbDJn2w8oxwc2iKH4P2DhKyxneoYgrDShYwuaQcZhtokkf2no84JyF+SxejCygreOzEM8AP7Ebt7BNPMytP2Pq"
    "hYiLu81CtoyHM8B7RbuAfY+pG9g3eDidw2eBTePhGWB3Ma975Qs8PAYneafMP9N8RMhia7a6NFCcBOfgffXJBBI2b5VU"
    "R1xj8Ka+Flu0nAMFKRh0JkF9oi7cwtOPdkti31osYaflGW5Py7xyxBZtm6cnZQtMyebUnv8jnVn28STsveZex9WlrxrE"
    "2IOJK2jzprmvOryLKvW1bSvmnIQdi7XZ6pTNoTX5WpHoHIPYD6mHQvjXpqbGljfum/hKrHgOwo9+KXz5u/9BcCp3f0Nc"
    "6bbv0ZfstYYDoQ3+/5xILw79uNW/ZIqhr/M4UYR04NN+dI6rNizPSF5W9Iw4Gt3RdCxFj3JjAqMN2tfXqM6ufiYs7wZJ"
    "dHud4/5Fjg8101BfaDcvCKvRmawYZevbWaF559r5c9y6EV31XG9pPm+xQkQfSqP7MqVWdHpU4FPymjTpQOrC1mZouqI+"
    "+sLlqeBvYfuqZMr1d4Bkf6dXpewc2Qulusr9rruu5q1a4mmora3Jd+Q7FHfVGfJcKKfr6j3EXf+MVGraja4PvL2kU+sM"
    "6L1EIW+fftXgvnxHtVc39XZfm0bUE0TxB/wap71Gh0EuBnTS4203iWF6Tc3gq3WmQVovaa0dRrCTtBukRw/428q5npwN"
    "5KQniK55fQpRn2ZP08BF5d/a3vP6yHNpa8CnKWVcQvbuYHRpmi9Xl0LMSxrx9Bqm1knOVDcRX0AziD9gEq/f6NH0nKhB"
    "1wyDeEmH1luuoP8I/Az8DWLf6wk="))


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("output", help="a .com or .bin file")
    p.add_argument("--force", action="store_true", help="replace an existing file")
    a = p.parse_args()
    # The cartridge starts with the wait state on, so that it also starts with slow chips.
    makecart.save_program(PROGRAM, a.output, a.force, wait=True)


if __name__ == "__main__":
    run(main)
