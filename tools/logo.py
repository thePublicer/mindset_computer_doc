#!/usr/bin/env python3
"""Take the turning MINDSET logo out of the BIOS, or put another one in.

  logo.py extract boot.rom -o logo.gif          the logo turning
  logo.py extract boot.rom -o logo.obj          3D model for Blender and other programs
  logo.py extract boot.rom -o logo.json         everything, to edit and use below
  logo.py make "HELLO" -o hello.gif             preview a logo of your own
  logo.py replace boot.rom "HELLO" -o new.rom   a boot.rom with that logo
  logo.py replace boot.rom logo.json -o new.rom

The logo appears when there is nothing to start from. It can have 7 characters. Needs your own
dump of BIOS 1.07 or 2.10; the input file is never changed and no ROMs are included here.
"""
import argparse
import json
import os
import struct

import biospatch
import gif
from disasm import bios_of
from mindset import ToolError, palette_word, run, to3, word_rgb, write_png

LETTERS = 7                             # the BIOS has room for this many,
SPACE = 1762                            # and this many bytes: a count, and 13 for each face
RAM_START, RAM_END = 0x3F0, 0x1840      # turned letter, then all letters as words
VIEWS = 36                              # a full turn, 10 degrees each
WIDTH, HEIGHT, SCREEN = 120, 33, (100, 85)      # the logo's window, and its place on the screen
ORIGIN = (53, 16)                       # the turning axis inside the window
SINE = [0, 17, 34, 50, 64, 77, 87, 94, 98, 100]
SINE += SINE[-2::-1]
SINE += [-v for v in SINE[1:-1]]
SIDES, TOP, FRONT = 1, 2, 3             # color numbers of the faces
COLORS = ("sides", "top", "front", "bottom", "back")

# Where things are: BIOS 1.07 has the code and tables of 2.10 0x2C further on, the models 0x30.
# Each entry: address, the bytes that must be there, and the value that follows them.
VERSIONS = {0x8000: 0x2C, 0x10000: 0}
PLACES = {
    "letters2": (0x1B30, "83FD", 1), "letters4": (0x1B59, "83FD", 1), "letters": (0x1B61, "B9", 2),
    "letters4b": (0x1BC7, "83FA", 1),
    "bottom": (0x1C44, "C7060200", 2), "top": (0x1C54, "C7060200", 2),
    "back": (0x1C64, "C7060200", 2), "front": (0x1C74, "C7060200", 2),
}
PALETTE, TABLE, POINTERS, MODELS = 0x1D2F, 0x1D37, 0x1D53, 0x2080

# Our own block letters, as pieces with four corners. Across 0 to 7 or so, down 0 to 10. Two
# numbers for each corner, or left, top, right, bottom for an upright rectangle.
_L, _R, _T, _B = "0 0 2 10", "5 0 7 10", "2 0 5 2", "2 8 5 10"
_S = "0 0 7 2; 0 2 2 4; 0 4 7 6; 5 6 7 8; 0 8 7 10"
FONT = {
    "A": "0 0 7 2; 0 2 2 10; 5 2 7 10; 2 4 5 6",
    "B": f"{_L}; 2 0 6 2; 2 4 6 6; 2 8 6 10; 5 2 7 4; 5 6 7 8",
    "C": f"{_L}; 2 0 7 2; 2 8 7 10",
    "D": f"{_L}; {_T}; {_B}; 5 0 7 2 7 8 5 10",
    "E": f"{_L}; 2 0 7 2; 2 4 6 6; 2 8 7 10",
    "F": f"{_L}; 2 0 7 2; 2 4 6 6",
    "G": f"{_L}; 2 0 7 2; 2 8 7 10; 5 5 7 8",
    "H": f"{_L}; {_R}; 2 4 5 6",
    "I": _L,
    "J": f"{_R}; {_B}; 0 6 2 10",
    "K": f"{_L}; 2 3.5 4.5 0 7 0 2 5; 2 5 7 10 4.5 10 2 6.5",
    "L": f"{_L}; 2 8 7 10",
    "M": f"{_L}; 6 0 8 10; 2 0 4 3.5 4 6.5 2 3; 6 0 6 3 4 6.5 4 3.5",
    "N": f"{_L}; {_R}; 2 0 5 6.5 5 10 2 3.5",
    "O": f"{_L}; {_R}; {_T}; {_B}",
    "P": f"{_L}; 2 0 7 2; 5 2 7 4; 2 4 7 6",
    "Q": "0 0 2 8; 5 0 7 8; 2 0 5 2; 2 6 5 8; 4 8 7 10",
    "R": f"{_L}; 2 0 7 2; 5 2 7 4; 2 4 7 6; 3 6 5 6 7 10 5 10",
    "S": _S,
    "T": "0 0 7 2; 2.5 2 4.5 10",
    "U": f"{_L}; {_R}; {_B}",
    "V": "0 0 2 0 3.5 6 3.5 10; 5 0 7 0 3.5 10 3.5 6",
    "W": f"{_L}; 6 0 8 10; 2 7 4 3.5 4 6.5 2 10; 6 7 6 10 4 6.5 4 3.5",
    "X": "0 0 2.2 0 7 10 4.8 10; 4.8 0 7 0 4.6 5 3.5 2.70833333; 2.4 5 3.5 7.29166667 2.2 10 0 10",
    "Y": "0 0 2 0 3.5 3 2.5 5; 5 0 7 0 4.5 5 3.5 3; 2.5 5 3.5 3 3.5 10 2.5 10; "
         "3.5 3 4.5 5 4.5 10 3.5 10",
    "Z": "0 0 7 2; 4.6 2 7 2 2.4 8 0 8; 0 8 7 10",
    "0": f"{_L}; {_R}; {_T}; {_B}",
    "1": "2 0 4 10; 0 2 2 0 2 2.5 0 4.5",
    "2": "0 0 7 2; 5 2 7 4; 0 4 7 6; 0 6 2 8; 0 8 7 10",
    "3": f"{_R}; 0 0 5 2; 2 4 5 6; 0 8 5 10",
    "4": f"{_R}; 0 0 2 6; 2 4 5 6",
    "5": _S,
    "6": f"{_L}; 2 0 7 2; 2 4 7 6; 5 6 7 8; 2 8 7 10",
    "7": "0 0 7 2; 4.6 2 7 2 4.2 10 1.8 10",
    "8": f"{_L}; {_R}; {_T}; 2 4 5 6; {_B}",
    "9": f"{_R}; 0 0 5 2; 0 2 2 4; 0 4 5 6; 0 8 5 10",
    "!": "0 0 2 6; 0 8 2 10", "-": "0 4 5 6", ".": "0 8 2 10", "+": "2 2 4 8; 0 4 2 6; 4 4 6 6",
}


class Logo:
    """letters: (x, z, faces) from right to left, the order they are drawn in. A face is a color
    number and four corners (x, y, z), clockwise when seen from outside; y points down.
    colors: palette words by name. top and front change to bottom and back as the logo turns."""

    def __init__(self, letters, colors):
        def small(values):
            return all(type(v) is int and -128 <= v <= 127 for v in values)
        for x, z, faces in letters:
            if not small((x, z)) or not faces or any(
                    c not in (1, 2, 3) or len(p) != 4 or any(len(q) != 3 or not small(q) for q in p)
                    for c, p in faces):
                raise ToolError("a face needs a color from 1 to 3 and four corners of three "
                                "numbers, -128 to 127")
        if set(colors) != set(COLORS) or any(
                type(v) is not int or not 0 <= v <= 0xFFFF for v in colors.values()):
            raise ToolError(f"a logo needs these colors as palette words: {', '.join(COLORS)}")
        self.letters, self.colors = letters, colors


# ---------------------------------------------------------------- the ROM

def places(bios):
    """Addresses of everything the tool changes, after checking that this BIOS has them."""
    move = VERSIONS.get(len(bios))
    found = {}
    for name, (at, code, size) in PLACES.items():
        code, at = bytes.fromhex(code), at + (move or 0)
        if move is None or bios[at:at + len(code)] != code:
            raise ToolError("no logo found; this needs BIOS 1.07 or 2.10")
        found[name] = (at + len(code), size)
    return found, move


def read(bios):
    found, move = places(bios)
    count = int.from_bytes(bios[found["letters"][0]:][:2], "little")
    if not 1 <= count <= LETTERS:
        raise ToolError("the logo in this BIOS is damaged")
    letters = []
    for i in range(count):
        _, x, z = struct.unpack_from("<Hbb", bios, TABLE + move + 4 * i)
        at = struct.unpack_from("<H", bios, POINTERS + move + 2 * i)[0]
        corners, at = bios[at], at + 1
        v = struct.unpack_from(f"<{corners * 3}b", bios, at)
        points = tuple(v[j:j + 3] for j in range(0, len(v), 3))
        color_at = at + corners * 3
        letters.append((x, z, [(bios[color_at + j], points[4 * j:4 * j + 4])
                               for j in range(corners // 4)]))
    pal = struct.unpack_from("<4H", bios, PALETTE + move)
    colors = dict(sides=pal[1], top=pal[2], front=pal[3])
    for name in ("bottom", "back"):
        colors[name] = struct.unpack_from("<H", bios, found[name][0])[0]
    return Logo(letters, colors)


def check_size(logo):
    faces = [len(f) for _, _, f in logo.letters]
    if not 1 <= len(faces) <= LETTERS:
        raise ToolError(f"the logo can have 1 to {LETTERS} characters, not counting spaces")
    used = sum(13 * n + 1 for n in faces)
    if used > SPACE:
        raise ToolError(f"these letters need {sum(faces)} faces and there is room for "
                        f"{(SPACE - len(faces)) // 13}; use fewer letters, or simpler ones "
                        "such as I, L and T")
    # Memory for each letter: in steps of 200 bytes like the original if that fits, or tightly.
    turned = RAM_START + 25 * max(faces) + 2
    for sizes in ([200 * (n // 8 + 1) for n in faces], [25 * n + 2 for n in faces]):
        if max(faces) <= 63 and turned <= RAM_END - sum(sizes):
            return used, sizes
    raise ToolError("one letter has too many faces")


def write(bios, logo):
    (used, sizes), ram = check_size(logo), RAM_END
    found, move = places(bios)
    out, n = bytearray(bios), len(logo.letters)
    models = MODELS + (0x30 if move else 0)

    def put(name, value):
        at, size = found[name]
        out[at:at + size] = value.to_bytes(size, "little")
    put("letters", n)
    put("letters2", 2 * n)
    put("letters4", 4 * n)
    put("letters4b", 4 * n)
    data, end = b"", models + used
    for i, (x, z, faces) in enumerate(logo.letters):
        ram -= sizes[i]
        struct.pack_into("<Hbb", out, TABLE + move + 4 * i, ram, x, z)
        corners = [v for _, p in faces for q in p for v in q]
        data = (bytes([4 * len(faces)]) + struct.pack(f"<{len(corners)}b", *corners)
                + bytes(c for c, _ in faces) + data)        # the last letter comes first
        struct.pack_into("<H", out, POINTERS + move + 2 * i, end - len(data))
    out[models:models + SPACE] = data.ljust(SPACE, b"\xFF")
    struct.pack_into("<4H", out, PALETTE + move, 0, *(logo.colors[c] for c in COLORS[:3]))
    for name in COLORS[1:]:
        put(name, logo.colors[name])
    return biospatch.fix_checksum(out)


# ---------------------------------------------------------------- letters

def outline(pieces):
    """The edges of all pieces, without the parts where two pieces touch."""
    edges = [(p[i], p[(i + 1) % 4]) for p in pieces for i in range(4)]
    out = []
    for a, b in edges:
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = dx * dx + dy * dy
        parts = [(0.0, 1.0)]
        for c, d in edges:
            if (d[0] - c[0]) * dx + (d[1] - c[1]) * dy >= 0:
                continue                # a shared edge runs the other way in the other piece
            if any(abs((q[0] - a[0]) * dy - (q[1] - a[1]) * dx) > 1e-4 for q in (c, d)):
                continue
            hi, lo = (((q[0] - a[0]) * dx + (q[1] - a[1]) * dy) / length for q in (c, d))
            parts = [(s, e) for u, v in parts for s, e in ((u, min(v, lo)), (max(u, hi), v))
                     if e - s > 1e-4]
        out += [((a[0] + s * dx, a[1] + s * dy), (a[0] + e * dx, a[1] + e * dy))
                for s, e in parts]
    joined = True
    while joined:                       # make one edge of two that continue each other
        joined = False
        for i, (a, b) in enumerate(out):
            for j, (c, d) in enumerate(out):
                if i != j and abs(b[0] - c[0]) + abs(b[1] - c[1]) < 1e-4 and abs(
                        (b[0] - a[0]) * (d[1] - c[1]) - (b[1] - a[1]) * (d[0] - c[0])) < 1e-4:
                    out[i] = (a, d)
                    del out[j]
                    joined = True
                    break
            if joined:
                break
    return out


def glyph(char):
    """Pieces with their corners clockwise on the screen, and the width."""
    pieces = []
    for text in FONT[char].split(";"):
        v = [float(n) for n in text.split()]
        if len(v) == 4:
            v = [v[0], v[1], v[2], v[1], v[2], v[3], v[0], v[3]]
        pieces.append([(v[i], v[i + 1]) for i in range(0, 8, 2)])
    return pieces, max(x for p in pieces for x, _ in p)


def solid(pieces, width, scale, depth):
    """Faces of a letter with thickness, around the middle of the letter."""
    def at(q, z):
        return round((q[0] - width / 2) * scale), round((q[1] - 5) * 4), z
    sides = []
    for a, b in outline(pieces):
        flat = abs(b[0] - a[0]) * scale > abs(b[1] - a[1]) * 4
        sides.append((TOP if flat else SIDES,
                      (at(a, depth), at(a, -depth), at(b, -depth), at(b, depth))))
    sides.sort(key=lambda f: -sum(q[0] for q in f[1]))          # the left ones are nearer
    front = [(FRONT, tuple(at(q, depth) for q in p)) for p in pieces]
    back = [(FRONT, tuple(at(q, -depth) for q in reversed(p))) for p in pieces]
    return sides + front + back


def from_text(text, colors):
    text = text.strip().upper()
    bad = sorted(set(text) - set(FONT) - {" "})
    if bad or not text:
        raise ToolError(f"cannot draw {' '.join(bad) or 'an empty text'}; "
                        "there are A-Z, 0-9 and ! - . +")
    count = len(text.replace(" ", ""))
    if count > LETTERS:
        raise ToolError(f"the logo can have {LETTERS} characters, not counting spaces; "
                        f"this has {count}")
    shapes, right = [], 0
    for c in text:
        if c == " ":
            right += 4
            continue
        pieces, width = glyph(c)
        shapes.append((right + width / 2, pieces, width))
        right += width + 1
    total = right - 1
    scale = min(4, 204 / total)         # corners are in half pixels
    letters = []
    for i, (middle, pieces, width) in enumerate(shapes):
        t = i / (count - 1) if count > 1 else 0.5
        # Like the original: letters get thicker and move forward from left to right.
        letters.append((round((middle - total / 2) * scale / 2) + 4, round(6 * t - 3),
                        solid(pieces, width, scale, 4 + round(12 * t))))
    return Logo(letters[::-1], colors)


# ---------------------------------------------------------------- drawing

def divide(a, b):
    """Divide like the processor: toward zero."""
    return -(-a // b) if a < 0 else a // b


def rounded(v, by):
    q = divide(v, by)
    return q + divide(2 * (v - q * by), by)


def view(logo, turn):
    """The color and the corners in the window of every visible face, for one of the 36 views."""
    sin, cos, out = SINE[turn % 36], SINE[(turn + 9) % 36], []
    for lx, lz, faces in logo.letters:
        for color, corners in faces:
            p = []
            for x, y, z in corners:
                x, y, z = divide(x, 2) + lx, divide(y, 2), divide(z, 2) + lz
                p.append((x * 100, y * cos - z * sin, y * sin + z * cos))
            (ax, ay, az), (bx, by, bz) = ([q - r for q, r in zip(p[i + 1], p[i])] for i in (0, 1))
            if (ay * bz - az * by) + (az * bx - ax * bz) - 2 * (ax * by - ay * bx) < 0:
                far = [rounded(z, 200) for _, _, z in p]
                out.append((color, [(rounded(x, 100) + f + ORIGIN[0],
                                     rounded(y, 100) + f + ORIGIN[1])
                                    for (x, y, _), f in zip(p, far)]))
    return out


def edge(a, b):
    """The points of a line, the way the BIOS draws a polygon's edges."""
    if a[1] > b[1]:
        a, b = b, a
    (x0, y0), (x1, y1) = a, b
    dx, dy, way = abs(x1 - x0), y1 - y0, 1 if x1 > x0 else -1
    if dx <= dy:
        return [(x0 + way * ((2 * i * dx + dy) // (2 * dy)) if dy else x0, y0 + i)
                for i in range(dy + 1)]
    return [(x0 + way * i, y0 + (2 * i * dy + dx) // (2 * dx)) for i in range(dx + 1)]


def picture(logo, turn):
    """Rows of color numbers for one view, the same to the pixel as on the screen."""
    rows = [[0] * WIDTH for _ in range(HEIGHT)]
    for color, p in view(logo, turn):
        spans = {}
        for a, b in zip(p, p[1:] + p[:1]):
            for x, y in edge(a, b):
                spans.setdefault(y, []).append(x)
        for y, xs in spans.items():
            if 0 <= y < HEIGHT:
                for x in range(max(0, min(xs)), min(WIDTH - 1, max(xs)) + 1):
                    rows[y][x] = color
    return rows


def palette_at(logo, turn):
    """The colors change one after the other as the logo turns."""
    c = logo.colors
    return (0, c["sides"], c["bottom" if 3 <= turn < 21 else "top"],
            c["back" if 12 <= turn < 30 else "front"])


# ---------------------------------------------------------------- files

def to_json(logo):
    def letter(x, z, faces):
        lines = ",\n".join("   " + json.dumps([c, [list(q) for q in p]]) for c, p in faces)
        return f'  {{"x": {x}, "z": {z}, "faces": [\n{lines}\n  ]}}'
    return ('{\n "colors": ' + json.dumps(logo.colors) + ',\n "letters": [\n'
            + ",\n".join(letter(*v) for v in logo.letters) + "\n ]\n}\n")


def from_json(text):
    try:
        d = json.loads(text)
        return Logo([(v["x"], v["z"], [(c, tuple(tuple(q) for q in p)) for c, p in v["faces"]])
                     for v in d["letters"]], d["colors"])
    except (ValueError, KeyError, TypeError) as e:
        raise ToolError("this is not a logo saved by logo.py") from e


def to_obj(logo):
    """Wavefront .OBJ with y up, one object per letter from left to right."""
    out, n = ["# Mindset logo"], 1
    for i, (lx, lz, faces) in enumerate(reversed(logo.letters)):
        out.append(f"o letter{i + 1}")
        for color, p in faces:
            out += [f"v {x / 2 + lx:g} {-y / 2:g} {z / 2 + lz:g}" for x, y, z in p]
            out += [f"usemtl {COLORS[color - 1]}", f"f {n} {n + 1} {n + 2} {n + 3}"]
            n += 4
    return "\n".join(out) + "\n"


def save(path, logo):
    kind = os.path.splitext(path)[1].lower()
    if kind == ".gif":
        table, images = [], []
        for turn in range(VIEWS):
            colors = [word_rgb(w) for w in palette_at(logo, turn)]
            table += [c for c in colors if c not in table]
            rows = [[table.index(colors[c]) for c in row for _ in "123"]
                    for row in picture(logo, turn) for _ in "123"]
            images.append((0, 0, rows, 10))
        gif.write(path, WIDTH * 3, HEIGHT * 3, table, images)
    elif kind == ".png":
        colors = [word_rgb(w) for w in palette_at(logo, 0)]
        write_png(path, [[colors[c] for c in row for _ in "123"]
                         for row in picture(logo, 0) for _ in "123"])
    elif kind in (".json", ".obj"):
        with open(path, "w", encoding="ascii") as f:
            f.write(to_json(logo) if kind == ".json" else to_obj(logo))
    else:
        raise ToolError("output must end in .gif, .png, .obj or .json")


def color(text):
    try:
        r, g, b = bytes.fromhex(text.lstrip("#"))
        return palette_word(to3(r), to3(g), to3(b))
    except ValueError as e:
        raise ToolError(f"{text} is not a color such as ff8000") from e


def new_logo(a):
    """The logo in a .json file, or made from a text, with the colors asked for."""
    if a.logo.lower().endswith(".json"):
        with open(a.logo, encoding="utf-8") as f:
            logo = from_json(f.read())
    else:
        logo = from_text(a.logo, dict(sides=0x7124, top=0xA072, front=0xB1F0,
                                      bottom=0xD1C7, back=0xE03F))
    for name in COLORS:
        if getattr(a, name):
            logo.colors[name] = color(getattr(a, name))
    check_size(logo)
    return logo


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("extract", "make", "replace"):
        s = sub.add_parser(name)
        if name != "make":
            s.add_argument("rom")
        if name != "extract":
            s.add_argument("logo", help="a text, or a .json file")
            for c in COLORS:
                s.add_argument("--" + c, metavar="RRGGBB")
        s.add_argument("-o", "--output", required=True)
        s.add_argument("--force", action="store_true", help="replace an existing file")
    a = p.parse_args()
    for source in ("rom", "logo"):
        path = getattr(a, source, None)
        if path and os.path.exists(path) and os.path.exists(a.output) and (
                os.path.samefile(path, a.output)):
            raise ToolError("choose an output file other than the input")
    if os.path.exists(a.output) and not a.force:
        raise ToolError(f"{a.output} exists; use --force to replace it")
    if a.cmd != "make":
        with open(a.rom, "rb") as f:
            rom = f.read()
        bios = bios_of(rom)
        if not bios:
            raise ToolError(f"{a.rom} is not a boot.rom or a complete 32 or 64 KB BIOS")
    if a.cmd == "replace":
        new = write(bios, new_logo(a))
        with open(a.output, "wb") as f:
            f.write(new + rom[len(bios):])
    else:
        save(a.output, read(bios) if a.cmd == "extract" else new_logo(a))
    print(f"wrote {a.output}")


if __name__ == "__main__":
    run(main)
