#!/usr/bin/env python3
"""Build, check and split the 38 KB boot.rom that Mindset_MiSTer uses.

  bootrom.py build romdir -o boot.rom   join your own ROM dumps, checking CRC32s
  bootrom.py check boot.rom
  bootrom.py split boot.rom -d outdir

No ROMs are included here.
"""
import argparse
import os
import zlib

from mindset import ToolError, run

ROMS = [  # name, size, CRC32
    ("1.7_lo.u60", 0x4000, 0x00474DC1),
    ("1.7_hi.u59", 0x4000, 0x1434AF10),
    ("253002-001.u17", 0x800, 0x69DA82C9),
    ("253006-001.u16", 0x800, 0x7BEA5EDD),
    ("kbd_v3.0.bin", 0x800, 0x1C6AA433),
]


def join(parts):
    bios = bytearray(0x8000)
    bios[0::2], bios[1::2] = parts[0], parts[1]   # even and odd bytes
    return bytes(bios) + b"".join(parts[2:])


def split(rom):
    if len(rom) != 0x9800:
        raise ToolError(f"boot.rom should be {0x9800} bytes, not {len(rom)}")
    return [rom[0:0x8000:2], rom[1:0x8000:2]] + [rom[a:a + 0x800] for a in (0x8000, 0x8800, 0x9000)]


def report(parts):
    good = True
    for (name, _, want), data in zip(ROMS, parts):
        crc = zlib.crc32(data)
        good &= crc == want
        print(f"{name:16} {crc:08x}  " + ("ok" if crc == want else f"MISMATCH, expected {want:08x}"))
    return good


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("build")
    s.add_argument("dir")
    s.add_argument("-o", "--output", default="boot.rom")
    s.add_argument("--any-crc", action="store_true", help="accept other ROM versions")
    s = sub.add_parser("check")
    s.add_argument("rom")
    s = sub.add_parser("split")
    s.add_argument("rom")
    s.add_argument("-d", "--dir", default=".")
    a = p.parse_args()
    if a.cmd == "build":
        parts = []
        for name, size, _ in ROMS:
            with open(os.path.join(a.dir, name), "rb") as f:
                parts.append(f.read())
            if len(parts[-1]) != size:
                raise ToolError(f"{name} should be {size} bytes, not {len(parts[-1])}")
        if not report(parts) and not a.any_crc:
            raise ToolError("CRC mismatch, nothing written; --any-crc overrides")
        with open(a.output, "wb") as f:
            f.write(join(parts))
        print(f"wrote {a.output}")
        return
    with open(a.rom, "rb") as f:
        parts = split(f.read())
    good = report(parts)
    if a.cmd == "check":
        raise SystemExit(0 if good else 1)
    os.makedirs(a.dir, exist_ok=True)
    paths = [os.path.join(a.dir, name) for name, _, _ in ROMS]
    for path in paths:
        if os.path.exists(path):
            raise ToolError(f"{path} exists, nothing written")
    for path, data in zip(paths, parts):
        with open(path, "wb") as f:
            f.write(data)
    print(f"wrote {len(paths)} files to {a.dir}")


if __name__ == "__main__":
    run(main)
