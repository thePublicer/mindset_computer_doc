#!/usr/bin/env python3
"""Work with Mindset palette words (RGBI monitor and 9-bit TV color in one).

  palette.py encode ff8000 7,3,0       colors to words
  palette.py decode E03F 0x4003        words to colors
  palette.py swatch 0000 E03F -o p.png picture: TV color on top, RGBI below
"""
import argparse

from mindset import RGBI, ToolError, palette_word, run, to3, word_rgb, write_png


def parse_color(text):
    """'ff8000' (24-bit) or '7,3,0' (3-bit channels) -> 3-bit r, g, b"""
    try:
        if "," in text:
            rgb = [int(x) for x in text.split(",")]
            if len(rgb) == 3 and all(0 <= c <= 7 for c in rgb):
                return rgb
        elif len(text.lstrip("#")) == 6:
            value = int(text.lstrip("#"), 16)
            return [to3(value >> s & 255) for s in (16, 8, 0)]
    except ValueError:
        pass
    raise ToolError(f"bad color {text!r}; use RRGGBB or r,g,b with 0-7 each")


def parse_word(text):
    try:
        word = int(text, 16)
    except ValueError:
        word = -1
    if not 0 <= word <= 0xFFFF:
        raise ToolError(f"bad palette word {text!r}; use hex such as E03F")
    return word


def describe(word):
    tv = "%02X%02X%02X" % word_rgb(word)
    r, g, b = (word >> s & 7 for s in (0, 3, 6))
    return (f"0x{word:04X}  TV r={r} g={g} b={b} (#{tv})  monitor IRGB={word >> 12:04b}"
            f"  key={word >> 9 & 1}")


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("encode")
    s.add_argument("colors", nargs="+")
    s.add_argument("--irgb", type=int, choices=range(16), metavar="0-15",
                   help="monitor color (default: nearest)")
    s.add_argument("--key", action="store_true", help="opaque over genlocked video")
    s = sub.add_parser("decode")
    s.add_argument("words", nargs="+")
    s = sub.add_parser("swatch")
    s.add_argument("words", nargs="+")
    s.add_argument("-o", "--output", required=True)
    a = p.parse_args()
    if a.cmd == "encode":
        for c in a.colors:
            print(describe(palette_word(*parse_color(c), a.irgb, int(a.key))))
        return
    words = [parse_word(w) for w in a.words]
    if a.cmd == "decode":
        print("\n".join(map(describe, words)))
    else:
        top = [word_rgb(w) for w in words for _ in range(32)]
        low = [RGBI[w >> 12] for w in words for _ in range(32)]
        write_png(a.output, [top] * 32 + [low] * 16)
        print(f"wrote {a.output}")


if __name__ == "__main__":
    run(main)
