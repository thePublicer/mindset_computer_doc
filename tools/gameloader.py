#!/usr/bin/env python3
"""Make PC games that start from their own disk work on the Mindset.

  gameloader.py patch FS2.IMD -o fs2-mindset.imd    a copy of your game disk that starts by itself
  gameloader.py boot loader.img                     a start-up disk, to use with the game's own disk
  gameloader.py boot loader.bin                     the same as a cartridge image

Such games take over interrupts that the Mindset needs for its keyboard, and lose the timer while
they read the disk. The loader starts first, stays at the top of memory and puts both right. It
cannot help with other differences from a PC. No games are included; patch never changes its input.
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
    "eNr784KBIa75HQufvOGBX30X9jDU/O47oPafT5jlrNDBB2x9Bwz/72Rg/LyULUOX4TQfu+GBvhu/9ikw7Gdg2inA8HnpPh+G"
    "pUv3cQAJPvmeE/sEmPZrMO1kAUrsF2A6zvqEodOV6bgry0YgzfZiCcPvBrtfjAwlovtmMK5pOVDCuYVvNzvDWYHXnwwPnBXb"
    "z8JgeKnv0G6Gmm6+P4w7GJnOChdzAiWE/Uufvz4LlLr1iqGGgeFFLIPefz0dphehDAFBuzT+v+VpeB8VMUfvv5wC05xfECGV"
    "eqDQ3FNMDMG7VZheswTv1mAKCgBJ6C02YeKZ+H6X0v8dPAzvI6KA2uR/gaX0FpowAQWizyfIsf0BBQYwFI6zcTDcY1Dr4eNi"
    "ALJ9GHaC2H4M+ziAvmTYyQPypQJDzwm17lAmy0Ml4o2/GD4UC05abMS0I41RrZ11sQGTWmcoE7t84mG9BrsTjAylqnr/2E4w"
    "gtxqwPRL7x/fCUage3X+v13BWMIOchMHA9Dd54HeY2Di5QooLVEoyUhVSE/MTVVIySzOVsjMU0gpyixLVXBUSMxLUSgoSi0u"
    "VkhUyE6t1GMgHTACYegqACggt1o="))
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
