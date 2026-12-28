#!/usr/bin/env python3
"""Turn a picture of letters into a font for the Mindset's BLT STRING command.

  makefont.py examples/font.png --size 8x8 -o font.h              for C programs
  makefont.py examples/font.png --size 8x8 -o demo.com            shows every letter
  makefont.py letters.png --size 16x16 --chars ABC123 --proportional --text "CAB 21" -o p.png

The picture is a grid of equal cells, read left to right and then down. The most
common color is the paper; anything clearly different is ink. The -o extension
picks the output: .com runs on the Mindset, .png is a preview, .h is for C and .asm for assembly.
"""
import argparse
import os
import struct
from collections import Counter

from makeimage import default_palette, preview, save
from mindset import MODES, Com, ToolError, c_array, c_name, pack_rows, read_png, run


class Font:
    """glyphs: {character code: rows of 0/1}. Proportional glyphs vary in width."""

    def __init__(self, glyphs, width, height, proportional, spacing):
        self.glyphs, self.width, self.height = glyphs, width, height
        self.proportional, self.spacing = proportional, spacing
        self.first, self.last = min(glyphs), max(glyphs)

    def advance(self, code):
        """Pixels from this character to the next."""
        glyph = self.glyphs.get(code) if self.proportional else None
        return (len(glyph[0]) if glyph else self.width) + self.spacing

    def raster(self):
        """All the glyphs side by side -> (rows, {code: pixel offset})."""
        rows, at = [[] for _ in range(self.height)], {}
        for code in range(self.first, self.last + 1):
            glyph = self.glyphs.get(code)
            if not glyph:
                if self.proportional:       # marked as missing instead
                    continue
                glyph = [[0] * self.width] * self.height
            at[code] = len(rows[0])
            for row, part in zip(rows, glyph):
                row += part
        return rows, at


def ink(rows):
    """Picture -> rows of 0/1."""
    if any(p[3] < 128 for row in rows for p in row):
        return [[int(p[3] >= 128) for p in row] for row in rows]
    paper = Counter(p for row in rows for p in row).most_common(1)[0][0]

    def far(p):
        return sum(abs(a - b) for a, b in zip(p[:3], paper))
    limit = max(far(p) for row in rows for p in row) / 2
    if not limit:
        raise ToolError("the picture is a single color")
    return [[int(far(p) > limit) for p in row] for row in rows]


def cut(rows, width, height, chars, proportional=False, spacing=None):
    """Cut a grid of width x height cells into a Font."""
    pw, ph = len(rows[0]), len(rows)
    if pw % width or ph % height:
        raise ToolError(f"a {pw}x{ph} picture does not divide into {width}x{height} cells")
    dots, cols, glyphs = ink(rows), pw // width, {}
    cells = cols * (ph // height)
    if chars is None:
        chars = "".join(map(chr, range(32, min(256, 32 + cells))))
    if len(chars) > cells:
        raise ToolError(f"{len(chars)} characters, but the picture has only {cells} cells")
    for n, char in enumerate(chars):
        code = ord(char)
        if code > 255:
            raise ToolError(f"{char!r} has no 8-bit character code")
        if code in glyphs:
            raise ToolError(f"{char!r} is listed twice")
        x, y = n % cols * width, n // cols * height
        glyph = [row[x:x + width] for row in dots[y:y + height]]
        if proportional:
            used = [i for i in range(width) if any(row[i] for row in glyph)]
            glyph = [row[used[0]:used[-1] + 1] for row in glyph] if used else \
                [[0] * max(1, width // 2)] * height
        glyphs[code] = glyph
    if spacing is None:
        spacing = int(proportional)
    return Font(glyphs, width, height, proportional, spacing)


def descriptor(font, bpp):
    """The data for SET FONT POINTER, before and after the 4-byte bitmap address,
    and the bitmap itself."""
    rows, at = font.raster()
    bits = pack_rows([[p * ((1 << bpp) - 1) for p in row] for row in rows], bpp, even=True)
    if len(bits) > 0xF000:
        raise ToolError("the font is too big; use fewer or smaller characters")
    head = struct.pack("<BbHHH", font.proportional, font.spacing, font.width, font.height,
                       len(bits) // font.height)
    tail = struct.pack("<BB", font.first, font.last)
    if font.proportional:
        for code in range(font.first, font.last + 1):
            wide = len(font.glyphs[code][0]) if code in at else font.width
            tail += struct.pack("<HBB", at.get(code, 0xFFFF), wide, font.height)
    return head, tail, bits


def layout(font, text, width, height):
    """Break text into lines: [(x, y, character codes)]."""
    if text is None:
        text = "".join(chr(c) for c in sorted(font.glyphs))
    for char in text:
        if ord(char) not in font.glyphs and char not in "\n ":
            raise ToolError(f"the font has no {char!r}")
    lines = []
    for part in text.split("\n"):
        line, x = [], 0
        for code in map(ord, part):
            if x + font.advance(code) > width and line:
                lines.append(line)
                line, x = [], 0
            line.append(code)
            x += font.advance(code)
        lines.append(line)
    step = font.height + 2
    if len(lines) * step - 2 > height or len(lines) > 255:
        raise ToolError("the text does not fit on the screen")
    return [(0, i * step, line) for i, line in enumerate(lines) if line]


def spaced(font):
    """A font without its own space gets an empty one, so text can use it."""
    if 32 not in font.glyphs and font.proportional:
        font.glyphs[32] = [[0] * max(1, font.width // 2)] * font.height
        font.first = min(font.first, 32)
    elif 32 not in font.glyphs:
        font.glyphs[32] = [[0] * font.width] * font.height
        font.first = min(font.first, 32)
    return font


def draw(font, lines, mode, color):
    """What the Mindset will show, as rows of color numbers."""
    w, h, _ = MODES[mode]
    screen = [[0] * w for _ in range(h)]
    for x, y, codes in lines:
        for code in codes:
            for j, row in enumerate(font.glyphs[code]):
                for i, dot in enumerate(row):
                    if dot and x + i < w:
                        screen[y + j][x + i] = color
            x += font.advance(code)
    return screen


def font_com(font, lines, mode, color):
    bpp = MODES[mode][2]
    head, tail, bits = descriptor(font, bpp)
    fill = color
    while bpp < 8:                          # repeat the color through the whole byte
        fill |= fill << bpp
        bpp *= 2
    c = Com()
    c.b(0xFC, 0xB8, mode, 0x00, 0xCD, 0xEF)                 # Set Screen Mode
    palette = default_palette(MODES[mode][2])
    c.b(0x0E, 0x07, 0xBB).w("palette").b(0xB9).w(len(palette)).b(0x31, 0xD2)
    c.b(0xB8, 0x00, 0x0A, 0xCD, 0xEF)                       # Set Palette
    c.b(0x8C, 0xC8, 0xA3).w("bitsseg")                      # fill in our segment
    c.b(0xBF).w("strings").b(0xB9).w(len(lines))
    c.label("seg").b(0x89, 0x45, 0x08, 0x83, 0xC7, 0x0A, 0xE2).rel("seg")
    c.b(0xBB, 0x00, 0x01, 0xB4, 0x02, 0xCD, 0xEF)           # transparent, COPY
    c.b(0xBB).w("font").b(0xB4, 0x1F, 0xCD, 0xEF)           # Set Font Pointer
    c.b(0xBB).w("strings").b(0xB9, 0x00, len(lines))        # ch = strings, cl = skip none
    c.b(0xBA, fill, 0x00, 0x31, 0xF6, 0x31, 0xFF)           # dl = color, dh = left to right
    c.b(0xB8, 0x00, 0x21, 0xCD, 0xEF, 0xB4, 0x18, 0xCD, 0xEF)   # BLT String / GCP Wait
    c.b(0x31, 0xC0, 0xCD, 0x16)                             # wait for a key
    c.b(0xB8, 0x03, 0x00, 0xCD, 0x10).exit()                # back to 80-column text
    c.label("palette")
    for word in palette:
        c.w(word)
    c.label("strings")
    for i, (x, y, codes) in enumerate(lines):
        c.w(x).w(y).w(len(codes)).w(f"text{i}").w(0)
    c.label("font").data(head).w("bits").label("bitsseg").w(0).data(tail)
    for i, (_, _, codes) in enumerate(lines):
        c.label(f"text{i}").data(bytes(codes))
    if len(c.code) & 1:                     # the bitmap must be word-aligned
        c.b(0)
    return c.label("bits").data(bits).build()


def font_header(font, bpp, name):
    head, tail, bits = descriptor(font, bpp)
    return (f"/* Mindset font for {bpp} bit per pixel screens, characters {font.first}-{font.last}.\n"
            f" * {name}_font is the data area for SET FONT POINTER (INT EFh/1Fh). First store the\n"
            f" * far address of {name}_bits in its bytes 8-11 (offset, then segment). The bitmap\n"
            f" * must be word-aligned, so it is an array of words. */\n"
            f"#define {name.upper()}_HEIGHT {font.height}\n"
            + "static " + c_array(f"{name}_font", head + bytes(4) + tail)
            + "static const " + c_array(f"{name}_bits", struct.unpack(f"<{len(bits) // 2}H", bits),
                                        "unsigned short"))


def font_asm(font, bpp, name):
    head, tail, bits = descriptor(font, bpp)

    def data(blob):
        return "".join("        db      " + ",".join(f"0x{v:02X}" for v in blob[i:i + 16]) + "\n"
                       for i in range(0, len(blob), 16))
    return (f"; Mindset font for {bpp} bit per pixel screens, characters {font.first}-{font.last}.\n"
            f"; {name}_font is the data area for SET FONT POINTER (INT EFh/1Fh). First store the\n"
            f"; segment of this data in {name}_segment.\n"
            f"{name}_height equ {font.height}\n        align   2\n{name}_font:\n" + data(head)
            + f"        dw      {name}_bits\n{name}_segment:\n        dw      0\n" + data(tail)
            + f"        align   2\n{name}_bits:                  ; {len(bits) // font.height} bytes for each line\n"
            + data(bits))


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("file", help="PNG grid of characters")
    p.add_argument("-o", "--output", required=True, help=".com, .png, .h or .asm")
    p.add_argument("--size", required=True, metavar="WxH", help="size of one cell, such as 8x8")
    p.add_argument("--chars", help="the characters in the picture, in order "
                   "(default: ASCII, starting with the space)")
    p.add_argument("--proportional", action="store_true",
                   help="trim each character to its own width")
    p.add_argument("--spacing", type=int, metavar="N",
                   help="extra pixels between characters (default 0, or 1 if proportional)")
    p.add_argument("--text", help="what .com and .png show (default: every character); "
                   "\\n starts a new line")
    p.add_argument("--color", type=int, help="color number for .com and .png (default: the last)")
    p.add_argument("--mode", type=int, choices=MODES, default=2,
                   help="INT EFh screen mode; a font only suits modes with the same number "
                   "of colors (default 2, 320x200x16)")
    a = p.parse_args()
    kind = os.path.splitext(a.output)[1].lower()
    if kind not in (".com", ".png", ".h", ".asm"):
        raise ToolError("output must end in .com, .png, .h or .asm")
    if os.path.abspath(a.output) == os.path.abspath(a.file):
        raise ToolError("the output would overwrite the input")
    try:
        cw, ch = map(int, a.size.lower().split("x"))
    except ValueError:
        cw = ch = 0
    if not (1 <= cw <= 127 and 1 <= ch <= 127):
        raise ToolError("--size looks like 8x8; each side can be 1-127")
    if a.spacing is not None and not 0 <= a.spacing <= 127:
        raise ToolError("--spacing must be 0-127")
    sw, sh, bpp = MODES[a.mode]
    color = (1 << bpp) - 1 if a.color is None else a.color
    if not 0 <= color < 1 << bpp:
        raise ToolError(f"--color must be 0-{(1 << bpp) - 1} in mode {a.mode}")
    font = cut(read_png(a.file), cw, ch, a.chars, a.proportional, a.spacing)
    name = c_name(os.path.splitext(os.path.basename(a.output))[0])
    if kind in (".h", ".asm"):
        save(a.output, (font_header if kind == ".h" else font_asm)(font, bpp, name))
    else:
        text = a.text.replace("\\n", "\n") if a.text is not None else None
        if text is not None and " " in text:
            spaced(font)
        lines = layout(font, text, sw, sh)
        if not lines:
            raise ToolError("there is no text to show")
        if kind == ".com":
            save(a.output, font_com(font, lines, a.mode, color))
        else:
            preview(a.output, draw(font, lines, a.mode, color), default_palette(bpp))
    print(f"{len(font.glyphs)} characters")
    print(f"wrote {a.output} ({os.path.getsize(a.output)} bytes)")


if __name__ == "__main__":
    run(main)
