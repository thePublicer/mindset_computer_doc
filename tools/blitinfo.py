#!/usr/bin/env python3
"""Explain a 14-word GCP blit descriptor, from hex or from a memory dump.

  blitinfo.py 0500 0000 0000 ...              14 words, as the GCP reads them
  blitinfo.py --file ram.bin --offset 0x1234  28 bytes in memory order
"""
import argparse
import struct

from mindset import ToolError, run

FIELDS = ["mode", "src_adr", "src_sft", "dst_adr", "dst_sft", "width", "height",
          "sy", "dy", "rmask", "src_seg", "dst_seg", "wmask", "kmask"]
ROPS = ["COPY", "AND", "OR", "XOR", "NOT COPY", "NOT AND", "NOT OR", "NOT XOR"]


def explain(words):
    d = dict(zip(FIELDS, words))
    m = d["mode"]
    bpp = 1 << (m >> 11 & 3)
    lines = [f"{name:8} {value:04X}" for name, value in d.items()]
    lines.append("")
    if m >> 14 & 1:
        lines.append("operation    fast word copy (no shift, ROP or transparency)")
    elif m >> 9 & 1:
        lines.append("operation    pattern fill from one source word")
    else:
        source = "bitmap" if m >> 8 & 1 else "one fixed word (rectangle fill)"
        lines.append(f"operation    {ROPS[m >> 2 & 7]}, source is {source}")
        lines.append(f"transparent  {'yes, all-zero pixels are skipped' if m >> 6 & 1 else 'no'}")
        lines.append(f"size         {d['width'] / bpp:g} x {d['height']} pixels at {bpp} bpp")
    for side, name in (("src", "source"), ("dst", "destination")):
        at = (d[side + "_seg"] * 16 + d[side + "_adr"]) & 0xFFFFF
        vram = "  (video RAM)" if 0xB8000 <= at <= 0xBFFFF else ""
        lines.append(f"{name:12} {at:05X}h bit {d[side + '_sft'] & 15}{vram}")
    return "\n".join(lines)


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("words", nargs="*")
    p.add_argument("--file")
    p.add_argument("--offset", type=lambda s: int(s, 0), default=0)
    a = p.parse_args()
    if a.file:
        with open(a.file, "rb") as f:
            f.seek(max(0, a.offset))
            raw = f.read(28)
        if len(raw) < 28:
            raise ToolError("fewer than 28 bytes at that offset")
        words = struct.unpack(">14H", raw)  # the GCP byte-swaps each word it fetches
    else:
        try:
            words = [int(w, 16) for w in a.words]
        except ValueError:
            raise ToolError("words must be hex") from None
        if len(words) != 14 or not all(0 <= w <= 0xFFFF for w in words):
            raise ToolError("give exactly 14 hex words, or --file")
    print(explain(words))


if __name__ == "__main__":
    run(main)
