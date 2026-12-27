#!/usr/bin/env python3
"""Turn a level made with leveleditor.html into files for the Mindset.

  makelevel.py level.json -o level.com     runs on the Mindset: arrows scroll, Esc quits
  makelevel.py level.json -o level.asm     data for yasm or nasm
  makelevel.py level.json -o level.h       data for C
  makelevel.py level.json -o level.png     picture of the whole level

The editor saves the first three itself. This does the same from a build script.
"""
import argparse
import json
import os
import struct

from mindset import (Com, ToolError, c_array, c_name, pack_rows, run, unpack_rows, word_rgb,
                     write_png)

SPARE = 1024                    # memory the viewer uses after the level
# examples/levelview.asm up to its data; tests assemble it to check that this is current
VIEWER = bytes.fromhex(
    "fcb80200cdefbb8802b9100031d2b8000acdef31dbb402cdefb8400131d2f736ac02a37902b8c80031d2f736ac02"
    "a37b02a1ac02f7e0d1e8a37d028b3eb4024783e7fe893e7f0231c0b94000f3ab893e810231db8c4d02a1ac028945"
    "0ed1e889450431c0894506894508895d0a89450cc74512ffff83c714031eac0281fb400172d2c70683020000a183"
    "02f726ac02a38502bbc80029c376723b1eac0276048b1eac0231eda17702030683023b06aa0273168b2ea8022b2e"
    "7502f726a802030675020306b20289c68b3e81028b0e7902a17f024d780bacb400f7267d020306ae028905895d10"
    "83c714e2e58b1e81028b0e790231d231f68b3e8502b80008cdefb418cdefff068302e97dffb400cd163c1b745880"
    "fc48743180fc50743a80fc4b741980fc4d75e4a17502030679023b06a80273d7ff067502e947ff833e75020074c9"
    "ff0e7502e939ff833e77020074bbff0e7702e92bffa1770203067b023b06aa0273a7ff067702e917ffb80300cd10"
    "b8004ccd2100000000000000000000000000000000000090")


class Level:
    """tile: 8 or 16 pixels; palette: 16 words; tiles: packed pictures; types: a number for each
    tile; map: tile numbers, row by row"""

    def __init__(self, tile, palette, tiles, types, width, height, cells):
        def whole(values, top, low=0):
            return all(type(v) is int and low <= v <= top for v in values)
        if not whole([tile, width, height], 256, 1) or tile not in (8, 16):
            raise ToolError("a level is 1 to 256 tiles wide and high, with tiles of 8 or 16 pixels")
        if len(palette) != 16 or not whole(palette, 0xFFFF):
            raise ToolError("the palette needs 16 color words")
        if not 1 <= len(tiles) <= 256 or any(len(t) != tile * tile // 2 for t in tiles):
            raise ToolError("a level needs 1 to 256 tiles, all of the same size")
        if len(types) != len(tiles) or not whole(types, 255):
            raise ToolError("every tile needs a type from 0 to 255")
        if len(cells) != width * height or max(cells) >= len(tiles):
            raise ToolError("the map does not match the level's size and tiles")
        self.tile, self.palette, self.tiles, self.types = tile, palette, tiles, types
        self.width, self.height, self.map = width, height, cells


def load(text):
    try:
        d = json.loads(text)
        return Level(d["tile"], d["palette"], [bytes.fromhex(t) for t in d["tiles"]], d["types"],
                     d["width"], d["height"], bytes.fromhex("".join(d["map"])))
    except (ValueError, KeyError, TypeError) as e:
        raise ToolError("this is not a level saved by leveleditor.html") from e


def level_com(level):
    tiles, at = b"".join(level.tiles), 0x100 + len(VIEWER) + 46
    types_at = at + len(tiles)
    map_at = types_at + len(level.types)
    end = map_at + len(level.map)
    if end - 0x100 > Com.MAX - SPARE:
        raise ToolError(f"program would be {end - 0x100} bytes; it can have {Com.MAX - SPARE}. "
                        "Use fewer tiles or a smaller map.")
    com = VIEWER + struct.pack("<23H", *level.palette, level.width, level.height, level.tile,
                               at, types_at, map_at, end)
    return com + tiles + bytes(level.types) + level.map


def level_asm(level, name="level"):
    def lines(kind, data, per):
        digits = 4 if kind == "dw" else 2
        return "".join(f"        {kind}      " + ",".join(f"0x{v:0{digits}X}" for v in data[i:i + per]) + "\n"
                       for i in range(0, len(data), per))
    return (f"; Mindset level: {level.width} x {level.height} tiles of {level.tile} x {level.tile} pixels, "
            f"16 colors\n        align   2\n{name}_palette:\n" + lines("dw", level.palette, 8)
            + f"{name}_width: dw {level.width}\n{name}_height: dw {level.height}\n{name}_tile: dw {level.tile}\n"
            + "".join(f"{name}_{part}_at: dw {name}_{part}\n" for part in ("tiles", "types", "map", "end"))
            + f"{name}_tiles:                 ; {len(level.tiles[0])} bytes for each tile\n"
            + lines("db", b"".join(level.tiles), level.tile // 2)
            + f"{name}_types:                 ; one byte for each tile\n" + lines("db", level.types, 16)
            + f"{name}_map:                   ; one byte for each square, row by row\n"
            + "".join(lines("db", level.map[i:i + level.width], level.width)
                      for i in range(0, len(level.map), level.width))
            + f"{name}_end:\n")


def level_header(level, name="level"):
    up = name.upper()
    return (f"/* Mindset level: {level.width} x {level.height} tiles of {level.tile} x {level.tile} pixels, "
            "16 colors. BLT COPY needs the tiles word-aligned. */\n"
            f"#define {up}_WIDTH {level.width}\n#define {up}_HEIGHT {level.height}\n"
            f"#define {up}_TILE {level.tile}\n#define {up}_TILES {len(level.tiles)}\n"
            + "static const " + c_array(f"{name}_palette", level.palette, "unsigned short", 8)
            + "static const " + c_array(f"{name}_tiles", b"".join(level.tiles))
            + "static const " + c_array(f"{name}_types", level.types)
            + "static const " + c_array(f"{name}_map", level.map))


def picture(level):
    """Rows of color numbers for the whole level."""
    tiles = [unpack_rows(t, level.tile, level.tile, 4) for t in level.tiles]
    return [[c for n in level.map[y * level.width:(y + 1) * level.width] for c in tiles[n][line]]
            for y in range(level.height) for line in range(level.tile)]


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("level", help="a .json file saved by leveleditor.html")
    p.add_argument("-o", "--output", required=True)
    a = p.parse_args()
    with open(a.level, encoding="utf-8") as f:
        level = load(f.read())
    base, ext = os.path.splitext(a.output)
    name = c_name(os.path.basename(base))
    if ext.lower() == ".png":
        colors = [word_rgb(w) for w in level.palette]
        write_png(a.output, [[colors[i] for i in row] for row in picture(level)])
    elif ext.lower() in (".com", ".asm", ".h"):
        make = {".com": level_com, ".asm": lambda v: level_asm(v, name),
                ".h": lambda v: level_header(v, name)}[ext.lower()]
        blob = make(level)
        with open(a.output, "wb") as f:
            f.write(blob if isinstance(blob, bytes) else blob.encode("ascii"))
    else:
        raise ToolError("output must end in .com, .asm, .h or .png")
    print(f"wrote {a.output} ({os.path.getsize(a.output)} bytes)")


if __name__ == "__main__":
    run(main)
