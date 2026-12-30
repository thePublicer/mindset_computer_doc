#!/usr/bin/env python3
"""Make PC games work that hang or ignore the keyboard on the Mindset.

  gameloader.py patch FS2.IMD -o fs2-mindset.imd    a copy of your game disk that starts by itself
  gameloader.py boot loader.img                     a start-up disk, to use with the game's own disk
  gameloader.py boot loader.bin                     the same as a cartridge image
  gameloader.py dos PCGAME.COM                      for games that run under MS-DOS: PCGAME PRINCE CGA

The first three are for games that start from their own disk, the last is for the others. Such games
take over interrupts that the Mindset needs, or use PC ports in a way that makes its BIOS hang. The
loader starts first, stays in memory and puts that right. It cannot help with other differences from
a PC. No games are included; patch never changes its input.
"""
import argparse
import base64
import os
import struct
import zlib

import imd
import makecart
from mindset import ToolError, run

# examples/pcload.asm, compressed; tests assemble it to check that this is current
PROGRAM = zlib.decompress(base64.b64decode(
    "eNr784KBIa75HQufvOGBX30X9jDU/O47oPafT5jlrNDBB2x9Bwz/72Rg/LyULUOX4TQfu+GBvhu/9ikw7Gdg2inA8HnpPh+GpUv3"
    "cQAJPvmeE/sEmPZrMO1kAUrsF2A6zvqEodOV6bgry0YgzfZiOcPvBrtfjAwlovtmM65pOVDCuYVvNzvDWYHXnwwPnBXbz8JgeKnv"
    "0G6Gmm6+P4w7GJnOChdzAiWE/Uufvz4LlLr1iqGGgeFFAoPefz0dphcRDAFBuzT+v+VpeB8VMUfvv5wC05xfECGVeqDQ3FNMDMG7"
    "VZheswTv1mAKCgoI7XwKkux0Y+OZ+H6X0v8dPAzvYyOigFrlf0UHBQDlOm+8j4iKPp8gx/YHFB7AgDjOxsFwj0Gth4+LAcj2YdgJ"
    "Yvsx7OMAepRhJw/IowoMPSfUukOZLA+ViDf+YvhQLDhpsRHTjkxGtXbWxQZMap2hTOzyiYf1GuxOMzKUqur9YzvNCHKuAdMvvX98"
    "pxmBTtb5/3YFYwk7yE0cDECnnwf6kIGJlyugtEShJCNVIT0xN1UhJbM4WyEzTyGlKLMsVcFRITEvRaGgKLW4WCFRITu1Uo+BRMAI"
    "hKGrAFKpumk="))
# examples/pcgame.asm, the same way
DOS_PROGRAM = zlib.decompress(base64.b64decode(
    "eNotUk1oG1cQnl29XdmypKbQhBZs6cm4mwTMpoISaCNsgq2Y1LErpIoKu4Fs40USiXcV7S7Fpzq4hy5STQI9uodWEYQ0ORR0sKWw"
    "ayoauY0VHdKDwSEpKYEV+XFJS2Nk1epbO4dh5n0z833vzbxmnLLOAd/ht5GVgEi0fKTz3D2/NZVY4ju+Z2iptQ8NfEmg736jIVb5"
    "Cz1Fsco/KBqNxPUndlI/xbqvbpX7O8tu2DqbmCKt/tZ0NEJy+sZWYmq6cc7Htr3+4OriKldju+A9ist7XUDiM9Bjx5Ng/I7MI7Di"
    "hr+LJob8GpeL01yuz9junDh0D2nsCd86Uo/qDy+/eER98LPqzx0P0wu7b6uOhTtd+lIb6d/uom+WHlGc3sfpYVonaadfqMYqbdR8"
    "B67EKohpvml7N9Pstv1bTJOCK60In3PyhV6Gz43RfMHHJKb5+aFRGrR3+V12lLan0Mu0+F3vKE0mMdh5fp1SnfZTu4BMpEEG18vA"
    "dicSi5e8FSfUD5ydTjSCq4327a7uylUofVQPGJfhZgirO6Fu9VXIo7HlDUfzKzBfssHNEK/R+k7oM40Obt4gRV+8mLzDgD40wOi+"
    "fsa8xAZ/vXkj5FEdJ5+++tqbYY1LrMmxy9TResAc3/f5tYKJClVUqKHvB6FQQdYMLAz1M6AdMu45rGNgvQ+Kf2Gb1nqM+w7LD9YA"
    "KG9YP0H5Aip11wPL1Jl6wPoBShP1QImEOSJeLF6r6hxmyi/ZSgUtw3g90MrfXbzP5wi4s7i5WG1XWbLNjVbwX5NjVubJ1rx+4xRj"
    "rqOVA+RgZBnzGSoWDZ5wGQ9IVCzm12rsA3ScKjxENfYP5KAKj5H9IwzDsYLgll67xeUOcj1xWnX5uF/65ocbfg39yOU9j/+0jP92"
    "nHuKqy2DY4KdPUUCXYMx+jp8St8mtg5xmh/5eAL4cCIMkZGxkxNhnBIvZhQcGcFJYVZUsJoSVJwSpCSWsx5XOinJWZGAIr4gzn0u"
    "C9kZLEtYwBNpaUYRVd7j+mQuI+J9rsG9QpvnsIIl4rAgzeC0qnhcckZNy5IyiBXtfAoLyoevW3AkenpyJIzJweMaeI2dFyRJVrGi"
    "Cll1/0KZrJzMCrM8Pk24bJE99mw6mVKHCWbrkmuKkqwlU3hWnJWzc8OEDyDDAnDExon9D1Xid5I="))
ASK, SECTOR = 506, 508          # settings at the end of the program
KEPT = 77                       # number of the extra sector that keeps the game's boot sector
TRACK_BYTES = 6250 - 146        # room for sectors on a 360 KB drive's track,
SECTOR_BYTES = 62               # and what each needs besides its data


def program(ask=True, sector=1):
    out = bytearray(PROGRAM)
    out[ASK] = ask
    struct.pack_into("<H", out, SECTOR, sector)
    return bytes(out)


def patch(data):
    """An ImageDisk file whose first sector is the loader. The game's own first sector moves to
    an extra one on the same track; everything else stays as it is."""
    data = bytes(data)
    if not list(imd.tracks(data)):              # it also complains about damaged files
        raise ToolError("this ImageDisk file holds no tracks")
    start = data.index(b"\x1A") + 1
    mode, cylinder, head, count, code = data[start:start + 5]
    if cylinder or head & 0x3F:
        raise ToolError("the image does not begin with cylinder 0, side 0")
    pos, lists = start + 5, []
    for present in (True, head & 0x80, head & 0x40):
        lists.append(data[pos:pos + count] if present else None)
        pos += count if present else 0
    ids = lists[0]
    if KEPT in ids:
        raise ToolError("this disk already has the loader")
    if code != 2 or 1 not in ids:
        raise ToolError("the first track has no ordinary boot sector, so a PC could not start it")
    if mode < 3 or (count + 1) * (512 + SECTOR_BYTES) > TRACK_BYTES:
        raise ToolError("the first track has no room for another sector")
    records, boot = [], None
    for n in ids:
        size = 1 if data[pos] == 0 else 2 if data[pos] % 2 == 0 else 513
        record = data[pos:pos + size]
        pos += size
        if n == 1 and boot is None:
            if record[0] not in (1, 2):
                raise ToolError("the boot sector could not be read when the image was made")
            boot = record
            record = b"\x01" + program(ask=False, sector=KEPT)
        records.append(record)
    out = data[:start] + bytes((mode, cylinder, head, count + 1, code))
    for values, extra in zip(lists, (KEPT, 0, 0)):
        if values is not None:
            out += values + bytes([extra])
    return out + b"".join(records) + boot + data[pos:]


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("patch", help="put the loader on a copy of a game disk")
    s.add_argument("disk", help="the game's .imd or .img file")
    s.add_argument("-o", "--output", required=True, help="an .imd file")
    s.add_argument("--force", action="store_true", help="replace an existing file")
    s = sub.add_parser("boot", help="make a start-up disk or cartridge")
    s.add_argument("output", help="an .img or .imd file for a disk, .bin for a cartridge")
    s.add_argument("--force", action="store_true", help="replace an existing file")
    s = sub.add_parser("dos", help="make PCGAME.COM, which starts a game from MS-DOS")
    s.add_argument("output", help="a .com file")
    s.add_argument("--force", action="store_true", help="replace an existing file")
    a = p.parse_args()
    kind = os.path.splitext(a.output)[1].lower()
    if a.cmd == "patch":
        if kind != ".imd":
            raise ToolError("the output must end in .imd; a plain image cannot hold the extra sector")
        if os.path.exists(a.output) and os.path.samefile(a.disk, a.output):
            raise ToolError("choose an output file other than the input")
        with open(a.disk, "rb") as f:
            data = f.read()
        if not imd.is_imd(data):
            data = imd.encode(data, imd.header("PC game disk"))
        out = patch(data)
    elif a.cmd == "dos":
        if kind != ".com":
            raise ToolError("the output must end in .com")
        out = DOS_PROGRAM
    elif kind == ".bin":
        out = makecart.build(program())
    elif kind in (".img", ".imd"):
        out = program() + bytes([imd.FILL]) * (368640 - 512)
        if kind == ".imd":
            out = imd.encode(out, imd.header("PC game loader for the Mindset"))
    else:
        raise ToolError("the output must end in .img or .imd for a disk, or .bin for a cartridge")
    if os.path.exists(a.output) and not a.force:
        raise ToolError(f"{a.output} exists; use --force to replace it")
    with open(a.output, "wb") as f:
        f.write(out)
    print(f"wrote {a.output} ({len(out)} bytes)")


if __name__ == "__main__":
    run(main)
