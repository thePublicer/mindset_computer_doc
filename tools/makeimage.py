#!/usr/bin/env python3
"""Convert pictures to and from the Mindset's packed-pixel frame buffer.

  makeimage.py screen photo.png -o photo.com      full screen, runs on the Mindset
  makeimage.py screen photo.png --mode 6 -o p.png preview of what it will look like
  makeimage.py sprite ship.png -o ship.h          BLT COPY bitmap for C, or .asm
  makeimage.py screen photo.png -o photo.bas      program for the Mindset's BASIC, and photo.pic
  makeimage.py testcard -o card.com               16-color test pattern
  makeimage.py dump vram.bin --mode 2 -o vram.png view a frame buffer dump

screen and testcard write .com, .h, .asm, .bas, .png (preview) or .bin (raw pixels). pictures.html does
the same in a web browser, with any kind of picture. dump also reads files that BASIC wrote with BSAVE.
"""
import argparse
import math
import os
import re
import struct
from collections import Counter
from itertools import combinations_with_replacement

from mindset import (MODES, Com, ToolError, c_array, c_name, dist, expand3, pack_rows,
                     palette_word, read_png, run, to3, unpack_rows, word_rgb, write_png)

# The dual-monitor palette from docs/programming-guide.md
DEFAULT_PALETTE = [0x0000, 0x10C0, 0x2018, 0x30D8, 0x4003, 0x50C3, 0x601B, 0x70DB,
                   0x8049, 0x91C0, 0xA038, 0xB1F8, 0xC007, 0xD1C7, 0xE03F, 0xF1FF]


def default_palette(bpp):
    return {1: [0x0000, 0xF1FF], 2: [0x0000, 0xB1F8, 0xD1C7, 0xF1FF]}.get(bpp, DEFAULT_PALETTE)


def choose_palette(pixels, n):
    """Pick up to n of the 512 TV colors by weighted k-means."""
    hist = Counter((to3(p[0]), to3(p[1]), to3(p[2])) for p in pixels)
    colors = {c: tuple(map(expand3, c)) for c in hist}
    picks = [hist.most_common(1)[0][0]]
    while len(picks) < min(n, len(hist)):
        picks.append(max(hist, key=lambda c: hist[c] ** 0.5
                         * min(dist(colors[c], tuple(map(expand3, p))) for p in picks)))
    if len(hist) > n:
        for _ in range(8):
            groups = {}
            for c in hist:
                best = min(picks, key=lambda p: dist(colors[c], tuple(map(expand3, p))))
                groups.setdefault(best, []).append(c)
            new = []
            for members in groups.values():
                total = sum(hist[c] for c in members)
                mean = tuple(to3(sum(colors[c][i] * hist[c] for c in members) / total)
                             for i in range(3))
                if mean not in new:
                    new.append(mean)
            if new == picks:
                break
            picks = new
    return [palette_word(*c) for c in sorted(picks, key=sum)]


def mixing_palette(pixels, n=4):
    """Pick n colors whose dots mix well. With so few, the most common ones are often all gray or
    brown, and a small colorful thing in the picture loses its color. This looks at what mixes of
    four dots can show instead, and counts strong colors more than gray ones."""
    hist = Counter((to3(p[0]), to3(p[1]), to3(p[2])) for p in pixels)
    if len(hist) <= n:
        return choose_palette(pixels, n)
    wanted = sorted((-math.sqrt(count) * (1 + 6 * (max(c) - min(c)) / 7), c) for c, count in hist.items())[:64]
    wanted = [(-weight, tuple(map(expand3, c))) for weight, c in wanted]
    levels = [expand3(v) for v in (0, 2, 5, 7)]
    choices = [(r, g, b) for r in levels for g in levels for b in levels]
    mixes = [[m.count(i) / 4 for i in range(n)] for m in combinations_with_replacement(range(n), 4)]

    def score(picks, limit):                    # smaller is better
        seen = []
        for m in mixes:
            mean = [sum(m[i] * picks[i][k] for i in range(n)) for k in range(3)]
            # dots that differ a lot look rough
            seen.append((mean, 0.03 * sum(m[i] * dist(picks[i], mean) for i in range(n))))
        total = 0
        for weight, c in wanted:
            total += weight * min(dist(mean, c) + rough for mean, rough in seen)
            if total >= limit:
                break
        return total
    picks = [(0, 0, 0), (255, 255, 255), (182, 0, 0), (0, 182, 0)][:n]
    best, before = score(picks, math.inf), None
    while best != before:                       # change one color at a time while that helps
        before = best
        for i in range(n):
            for c in choices:
                if c not in picks:
                    new = picks[:i] + [c] + picks[i + 1:]
                    value = score(new, best)
                    if value < best:
                        best, picks = value, new
    return [palette_word(*map(to3, c)) for c in sorted(picks, key=sum)]


def resize(rows, width, height, stretch):
    """Area-average to width x height. The screen is 4:3 in every mode, so pixels
    are not square; keep the picture's shape and add black bars unless stretching."""
    sh, sw = len(rows), len(rows[0])
    dw, dh = width, height
    if not stretch:
        scale = min(4 / sw, 3 / sh)
        dw = max(1, round(width * sw * scale / 4))
        dh = max(1, round(height * sh * scale / 3))
    left, top = (width - dw) // 2, (height - dh) // 2
    out = [[(0, 0, 0)] * width for _ in range(height)]
    for y in range(dh):
        y0 = y * sh // dh
        y1 = max(y0 + 1, (y + 1) * sh // dh)
        for x in range(dw):
            x0 = x * sw // dw
            x1 = max(x0 + 1, (x + 1) * sw // dw)
            r = g = b = 0
            for row in rows[y0:y1]:
                for p in row[x0:x1]:       # blend transparency onto black
                    r += p[0] * p[3]
                    g += p[1] * p[3]
                    b += p[2] * p[3]
            n = (y1 - y0) * (x1 - x0) * 255
            out[top + y][left + x] = (r // n, g // n, b // n)
    return out


def quantize(rows, words, dither):
    pal = [word_rgb(w) for w in words]
    cache = {}

    def nearest(c):
        if c not in cache:
            cache[c] = min(range(len(pal)), key=lambda i: dist(pal[i], c))
        return cache[c]
    if not dither:
        return [[nearest(p) for p in row] for row in rows]
    out, width = [], len(rows[0])          # Floyd-Steinberg
    err = [[0.0] * 3 for _ in range(width + 2)]
    for row in rows:
        nxt, line = [[0.0] * 3 for _ in range(width + 2)], []
        for x, p in enumerate(row):
            want = tuple(min(255, max(0, round(p[i] + err[x + 1][i]))) for i in range(3))
            k = nearest(want)
            line.append(k)
            for i in range(3):
                e = want[i] - pal[k][i]
                err[x + 2][i] += e * 7 / 16
                nxt[x][i] += e * 3 / 16
                nxt[x + 1][i] += e * 5 / 16
                nxt[x + 2][i] += e / 16
        out.append(line)
        err = nxt
    return out


def testcard(mode):
    """Color bars, a grid of dots and a border: checks palette, packing and edges."""
    w, h, bpp = MODES[mode]
    n = 1 << bpp
    rows = [[x * n // w for x in range(w)] for _ in range(h)]
    for y in range(h):
        for x in range(w):
            if x in (0, w - 1) or y in (0, h - 1):
                rows[y][x] = n - 1
            elif y > h * 3 // 4:
                rows[y][x] = (x // 8 + y // 8) % 2 * (n - 1)
            elif y > h // 2:
                rows[y][x] = (x + y) % n
    return rows


def screen_com(mode, words, pixels):
    c = Com()
    c.b(0xB8, mode, 0x00, 0xCD, 0xEF)                       # Set Screen Mode
    c.b(0x0E, 0x07, 0xBB).w("palette")                      # es:bx = palette
    c.b(0xB9).w(len(words)).b(0x31, 0xD2)                   # cx = count, dx = 0
    c.b(0xB8, 0x00, 0x0A, 0xCD, 0xEF)                       # Set Palette, border 0
    c.b(0xB4, 0x0E, 0xCD, 0xEF, 0x8E, 0xC3)                 # Get Buffer Info / es = bx
    c.b(0x31, 0xFF, 0xBE).w("pixels").b(0xB9).w(len(pixels) // 2)
    c.b(0xFC, 0xF3, 0xA5)                                   # rep movsw
    c.b(0x31, 0xC0, 0xCD, 0x16)                             # wait for a key
    c.b(0xB8, 0x03, 0x00, 0xCD, 0x10).exit()                # back to 80-column text
    c.label("palette")
    for word in words:
        c.w(word)
    return c.label("pixels").data(pixels).build()


# SCREEN numbers of the Mindset's BASIC for the BIOS modes 0 to 6
BASIC_SCREENS = [3, 1, 4, 2, 5, 6, 7]


def basic_name(path):
    """The name of the picture file on the Mindset's disk."""
    name = os.path.splitext(os.path.basename(path))[0].upper()
    if not re.fullmatch(r"[A-Z0-9_-]{1,8}", name):
        raise ToolError("for BASIC, use a name of 1 to 8 letters and digits")
    return name


def bsaved(data, segment=0):
    """A file for BLOAD, as BSAVE writes it: a head of 7 bytes, the data, and 1Ah."""
    return struct.pack("<BHHH", 0xFD, segment, 0, len(data)) + data + b"\x1a"


def basic_files(name, mode, words, index, sprite=False):
    """A program that loads the picture and shows it, and the picture: a whole screen, or an array for PUT."""
    sw, sh, bpp = MODES[mode]
    n, h, w = 1 << bpp, len(index), len(index[0])
    pixels, dim = pack_rows(index, bpp, even=True), ""
    if sprite:
        if w > sw or h > sh:
            raise ToolError(f"too large for this screen of {sw} x {sh} dots")
        pixels = struct.pack("<2H", w * bpp, h) + pixels            # what GET puts before the dots
        while 0x1A in divmod(len(pixels), 256):                     # BLOAD hangs if the length has a byte 1Ah
            pixels += b"\0\0"
        dim = f",A%({len(pixels) // 2 - 1})"
        show = [f'DEF SEG:BLOAD D$+"{name}.PIC",VARPTR(A%(0)):ON ERROR GOTO 0', f"PUT ({(sw - w) // 2},{(sh - h) // 2}),A%,PSET"]
    else:
        show = [f'DEF SEG=&HB800:POKE &H774,1:BLOAD D$+"{name}.PIC",0:DEF SEG:ON ERROR GOTO 0']
    # push es; push ds; pop es; mov bx,P%; mov cx,n; xor dx,dx; mov ax,0A00h; int EFh; pop es; retf
    code = bytes.fromhex(f"061E07BB0000B9{n:02X}0031D2B8000ACDEF07CB")
    numbers = [struct.unpack("<h", struct.pack("<H", v))[0] for v in words + [0] * (n - len(words))]
    data = [numbers[i:i + 8] for i in range(0, n, 8)] + [struct.unpack("<9h", code)]
    lines = [f"REM {name}: FOR MINDSET BASIC. NEEDS {name}.PIC",
             f'KEY OFF:SCREEN {BASIC_SCREENS[mode]}:CLS:I=0:ADR%=0:D$="":K$=""',
             f"DIM P%({n - 1}),Q%(8){dim}",
             f"FOR I=0 TO {n - 1}:READ P%(I):NEXT:FOR I=0 TO 8:READ Q%(I):NEXT",
             "Q%(2)=VARPTR(P%(0)):ADR%=VARPTR(Q%(0)):CALL ADR%:ON ERROR GOTO 200", *show,
             "K$=INPUT$(1):PALETTE:SCREEN 0:END",
             *("DATA " + ",".join(map(str, d)) for d in data)]
    text = "".join(f"{10 + i * 10} {line}\r\n" for i, line in enumerate(lines))
    text += ("200 ' not on this drive: look on A: and then on B:\r\n"
             '210 IF D$<>"B:" THEN D$=CHR$(65-(D$="A:"))+":":RESUME 60\r\n'
             "220 PALETTE:SCREEN 0:ON ERROR GOTO 0\r\n")
    return text.encode(), bsaved(pixels, 0 if sprite else 0xB800)


def save_basic(path, *picture, **kind):
    program, data = basic_files(basic_name(path), *picture, **kind)
    save(path, program)
    save(os.path.splitext(path)[0] + ".pic", data)
    print(f"wrote {os.path.splitext(path)[0]}.pic ({len(data)} bytes)")


def save(path, blob):
    with open(path, "w" if isinstance(blob, str) else "wb") as f:
        f.write(blob)


def preview(path, index_rows, words):
    pal = [word_rgb(w) for w in words]
    write_png(path, [[pal[i] for i in row] for row in index_rows])


def asm_data(name, words, pixels, stride):
    """The palette and the pixels for yasm or nasm."""
    def lines(kind, data, digits, per):
        return "".join(f"        {kind}      " + ",".join(f"0x{v:0{digits}X}" for v in data[i:i + per]) + "\n"
                       for i in range(0, len(data), per))
    return (f"        align   2\n{name}_palette:\n" + lines("dw", words, 4, 8)
            + f"{name}_pixels:                ; {stride} bytes for each line\n" + lines("db", pixels, 2, 16))


def write_screen(path, mode, words, index_rows):
    kind = os.path.splitext(path)[1].lower()
    name = c_name(os.path.splitext(os.path.basename(path))[0])
    bpp = MODES[mode][2]
    words = words + [0] * ((1 << bpp) - len(words))
    pixels = pack_rows(index_rows, bpp)
    if kind == ".png":
        preview(path, index_rows, words)
    elif kind == ".com":
        save(path, screen_com(mode, words, pixels))
    elif kind == ".bas":
        save_basic(path, mode, words, index_rows)
    elif kind == ".bin":
        save(path, pixels)
        print("palette:", " ".join(f"{w:04X}" for w in words))
    elif kind == ".h":
        save(path, f"/* Mindset screen, INT EFh mode {mode} */\n"
             + "static const " + c_array(f"{name}_palette", words, "unsigned short", 8)
             + "static const " + c_array(f"{name}_pixels", pixels))
    elif kind == ".asm":
        save(path, f"; Mindset screen, INT EFh mode {mode}\n"
             + asm_data(name, words, pixels, MODES[mode][0] * bpp // 8))
    else:
        raise ToolError("output must end in .com, .h, .asm, .bas, .png or .bin")


def make_sprite(rows, bpp):
    """Color 0 is what a transparent BLT COPY skips, so it is kept for clear pixels."""
    solid = [p for row in rows for p in row if p[3] >= 128]
    if not solid:
        raise ToolError("the sprite is completely transparent")
    words = [0] + choose_palette(solid, (1 << bpp) - 1)
    index = quantize([[p[:3] for p in row] for row in rows], words[1:], False)
    return words, [[i + 1 if p[3] >= 128 else 0 for i, p in zip(ir, row)]
                   for ir, row in zip(index, rows)]


def sprite_header(name, words, index, bpp):
    data, h, w = pack_rows(index, bpp, even=True), len(index), len(index[0])
    return (f"/* {bpp} bpp sprite; color 0 is transparent. BLT COPY needs it word-aligned. */\n"
            f"#define {name.upper()}_WIDTH {w}\n#define {name.upper()}_HEIGHT {h}\n"
            f"#define {name.upper()}_STRIDE {len(data) // h}\n"
            + "static const " + c_array(f"{name}_palette", words, "unsigned short", 8)
            + "static const " + c_array(f"{name}_pixels", data))


def sprite_asm(name, words, index, bpp):
    data, h, w = pack_rows(index, bpp, even=True), len(index), len(index[0])
    return (f"; {bpp} bpp sprite; color 0 is transparent\n"
            f"{name}_width equ {w}\n{name}_height equ {h}\n{name}_stride equ {len(data) // h}\n"
            + asm_data(name, words, data, len(data) // h))


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("screen", help="PNG to a full screen")
    s.add_argument("file")
    s.add_argument("--no-dither", action="store_true")
    s.add_argument("--colors", choices=("mixed", "common"), default="mixed",
                   help="for 4 colors: ones that mix well (the default), or the most common ones")
    s.add_argument("--stretch", action="store_true", help="fill the screen, ignoring shape")
    sub.add_parser("testcard", help="color bars and patterns")
    s = sub.add_parser("dump", help="raw frame buffer to PNG")
    s.add_argument("file")
    s.add_argument("--palette", help="comma-separated hex palette words")
    for s in sub.choices.values():
        s.add_argument("--mode", type=int, choices=MODES, default=2,
                       help="INT EFh screen mode (default 2, 320x200x16)")
    s = sub.add_parser("sprite", help="PNG to a BLT COPY bitmap, no scaling")
    s.add_argument("file")
    s.add_argument("--bpp", type=int, choices=(1, 2, 4), default=4)
    for s in sub.choices.values():
        s.add_argument("-o", "--output", required=True)
    a = p.parse_args()

    if a.cmd == "sprite":
        if not a.output.lower().endswith((".h", ".asm", ".bas", ".png")):
            raise ToolError("sprite output must end in .h, .asm, .bas or .png")
        words, index = make_sprite(read_png(a.file), a.bpp)
        if a.output.lower().endswith(".png"):
            preview(a.output, index, words)
        elif a.output.lower().endswith(".bas"):
            save_basic(a.output, {1: 0, 2: 1, 4: 2}[a.bpp], words, index, sprite=True)
        else:
            name = c_name(os.path.splitext(os.path.basename(a.output))[0])
            write = sprite_asm if a.output.lower().endswith(".asm") else sprite_header
            save(a.output, write(name, words, index, a.bpp))
    elif a.cmd == "dump":
        w, h, bpp = MODES[a.mode]
        words = default_palette(bpp)
        if a.palette:
            try:
                words = [int(x, 16) for x in a.palette.split(",")]
            except ValueError:
                raise ToolError("--palette takes hex words such as 0000,F1FF") from None
            if len(words) < 1 << bpp:
                raise ToolError(f"mode {a.mode} needs {1 << bpp} palette words")
        if not a.output.lower().endswith(".png"):
            raise ToolError("dump output must end in .png")
        with open(a.file, "rb") as f:
            data = f.read()
        if data[:1] == b"\xfd" and len(data) - 7 >= struct.unpack("<H", data[5:7].ljust(2, b"\0"))[0] > 0:
            data = data[7:]                                         # saved with BSAVE
        preview(a.output, unpack_rows(data, w, h, bpp), words)
    elif a.cmd == "testcard":
        write_screen(a.output, a.mode, default_palette(MODES[a.mode][2]), testcard(a.mode))
    else:
        w, h, bpp = MODES[a.mode]
        rows = resize(read_png(a.file), w, h, a.stretch)
        # Two averaged colors look muddy; black and white dither far better.
        flat = [p for row in rows for p in row]
        if bpp == 1:
            words = default_palette(1)
        elif bpp == 2 and a.colors == "mixed" and not a.no_dither:
            words = mixing_palette(flat)
        else:
            words = choose_palette(flat, 1 << bpp)
        write_screen(a.output, a.mode, words, quantize(rows, words, not a.no_dither))
    print(f"wrote {a.output} ({os.path.getsize(a.output)} bytes)")


if __name__ == "__main__":
    run(main)
