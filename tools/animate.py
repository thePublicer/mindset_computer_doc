#!/usr/bin/env python3
"""Turn pictures into an animated sprite, drawn by the Mindset's graphics chip.

  animate.py walk1.png walk2.png walk3.png -o walk.com    one PNG per frame
  animate.py examples/ball.png --sheet 8x1 --motion bounce -o ball.com
  animate.py cat.gif --width 80 --motion across --background street.png -o cat.com

The -o extension picks the output: .com runs on the Mindset, .gif is a preview,
.h and .asm hold the frames and palette for C and assembly. Transparent pixels show the background.
"""
import argparse
import os
import struct
from itertools import cycle, islice

import gif
from makeimage import asm_data, choose_palette, quantize, resize, save
from mindset import (MODES, Com, ToolError, c_array, c_name, pack_rows, palette_word, read_png,
                     run, word_rgb)
from palette import parse_color

TICK_HZ = 59.94 / 2                         # the sprite moves every second display frame
PREVIEW_TICKS = 300


# ---------------------------------------------------------------- frames

def load(paths, sheet=None):
    """Return ([rows of (r, g, b, a)], [seconds each frame lasts] or None)."""
    pictures, delays = [], []
    for path in paths:
        if path.lower().endswith(".gif"):
            for rows, delay in gif.read(path):
                pictures.append(rows)
                delays.append((delay if delay > 1 else 10) / 100)   # as browsers do
        else:
            pictures.append(read_png(path))
    if delays and len(delays) != len(pictures):
        raise ToolError("use either GIFs or PNGs, not both")
    if sheet:
        if delays or len(pictures) != 1:
            raise ToolError("--sheet takes one PNG")
        cols, rows = sheet
        big = pictures[0]
        w, h = len(big[0]) // cols, len(big) // rows
        if not w or not h or len(big[0]) % cols or len(big) % rows:
            raise ToolError(f"a {len(big[0])}x{len(big)} picture does not divide into "
                            f"{cols}x{rows} equal frames")
        pictures = [[line[c * w:(c + 1) * w] for line in big[r * h:(r + 1) * h]]
                    for r in range(rows) for c in range(cols)]
    if not pictures:
        raise ToolError("no frames found")
    if len({(len(p), len(p[0])) for p in pictures}) > 1:
        raise ToolError("every frame must be the same size")
    return pictures, delays or None


def shrink(rows, width, height):
    """Area-average, keeping transparency."""
    sh, sw, out = len(rows), len(rows[0]), []
    for y in range(height):
        band = rows[y * sh // height:max(y * sh // height + 1, (y + 1) * sh // height)]
        line = []
        for x in range(width):
            x0 = x * sw // width
            block = [p for row in band for p in row[x0:max(x0 + 1, (x + 1) * sw // width)]]
            alpha = sum(p[3] for p in block)
            line.append((*(sum(p[i] * p[3] for p in block) // alpha for i in range(3)),
                         alpha // len(block)) if alpha else (0, 0, 0, 0))
        out.append(line)
    return out


# ---------------------------------------------------------------- the animation

class Animation:
    """Everything the program needs, worked out in advance.

    Each tick the program builds the area around the sprite in memory (background,
    then sprite) and copies it to the screen in one blit. The area has a border as
    wide as one step, so the copy also covers the place the sprite just left."""

    def __init__(self, mode, words, frames, holds, xs, ys, border, background):
        self.mode, self.words, self.frames, self.holds = mode, words, frames, holds
        self.border, self.background = border, background
        self.width = len(frames[0][0]) + 2 * border
        self.height = len(frames[0]) + 2 * border
        sw, sh, _ = MODES[mode]
        self.xs = [self.clip(x - border, self.width, sw) for x in xs]
        self.ys = [self.clip(y - border, self.height, sh) for y in ys]

    @staticmethod
    def clip(at, size, limit):
        """(place on the screen, offset into the area, length) of the visible part."""
        off = max(0, -at)
        start = max(0, at)
        return start, off, min(size - off, limit - start)


def path(motion, size, limit, speed, start=0):
    """One axis of a looping route, one position per tick."""
    room = limit - size
    if motion == "still" or room <= 0 and motion == "bounce":
        return [room // 2]
    if motion == "across":
        return list(range(-size, limit + speed, speed))
    out = [*range(0, room, speed), *range(room, 0, -speed)]
    k = len(out) * start // 100
    return out[k:] + out[:k]


def build(pictures, delays, mode=2, motion="still", speed=2, fps=None, background=None,
          color=None):
    sw, sh, bpp = MODES[mode]
    h, w = len(pictures[0]), len(pictures[0][0])
    border = 0 if motion == "still" else speed
    if w > sw or h > sh:
        raise ToolError(f"the frames are {w}x{h}, but mode {mode} is {sw}x{sh}; try --width")
    solid = [p for rows in pictures for row in rows for p in row if p[3] >= 128]
    if not solid:
        raise ToolError("every frame is completely transparent")

    # Color 0 marks transparent pixels, so the sprite uses the others. A background
    # picture shares them, and may use color 0 as well.
    base = palette_word(*(color or (0, 0, 0)))
    n = (1 << bpp) - 1
    sprite = choose_palette(solid, max(1, n // 2) if background else n)
    words = [base] + sprite
    behind = None
    if background:
        flat = [p for row in background for p in row]
        words += choose_palette(flat, max(1, 1 + n - len(words)))
        words = words[:n + 1]
        behind = quantize(background, words, True)
    index = [quantize([[p[:3] for p in row] for row in rows], sprite, False) for rows in pictures]
    frames = [[[i + 1 if p[3] >= 128 else 0 for i, p in zip(ir, row)] for ir, row in zip(ix, rows)]
              for ix, rows in zip(index, pictures)]
    words += [0] * (n + 1 - len(words))

    if fps or not delays:
        delays = [1 / (fps or 10)] * len(frames)
    holds, clock, done = [], 0.0, 0
    for d in delays:                        # round the running total, so timing never drifts
        clock += d * TICK_HZ
        holds.append(min(255, max(1, round(clock) - done)))
        done += holds[-1]
    xs = path(motion, w, sw, speed)
    ys = path("bounce" if motion == "bounce" else "still", h, sh, speed, 30)
    return Animation(mode, words, frames, holds, xs, ys, border, behind)


def ticks(anim):
    """What the program shows: (x clip, y clip, frame number) for each tick, forever."""
    order = [i for i, hold in enumerate(anim.holds) for _ in range(hold)]
    return zip(cycle(anim.xs), cycle(anim.ys), cycle(order))


def compose(anim, x, y, frame):
    """The visible part of the area around the sprite, as rows of colors."""
    (sx, ox, w), (sy, oy, h), b = x, y, anim.border
    behind = anim.background
    out = [behind[sy + j][sx:sx + w] if behind else [0] * w for j in range(h)]
    for j, row in enumerate(anim.frames[frame], b - oy):
        if 0 <= j < h:
            for i, c in enumerate(row, b - ox):
                if c and 0 <= i < w:
                    out[j][i] = c
    return out


# ---------------------------------------------------------------- output

def animation_com(anim, title):
    sw, sh, bpp = MODES[anim.mode]
    pixels = [pack_rows(f, bpp, even=True) for f in anim.frames]
    sprite_w, sprite_h = len(anim.frames[0][0]), len(anim.frames[0])
    stride = len(pixels[0]) // sprite_h
    area_stride = (anim.width * bpp + 15) // 16 * 2
    c = Com()

    def bios(ah, *setup):                   # setup bytes, then INT EFh with AH
        c.b(*setup, 0xB4, ah, 0xCD, 0xEF)

    c.b(0xFC, 0xB8, anim.mode, 0x00, 0xCD, 0xEF)            # cld / Set Screen Mode
    c.b(0x0E, 0x07, 0xBB).w("palette").b(0xB9).w(len(anim.words)).b(0x31, 0xD2)
    c.b(0xB8, 0x00, 0x0A, 0xCD, 0xEF)                       # Set Palette, border color 0
    bios(0x05)                                              # Get Destination Buffer
    c.b(0x89, 0x1E).w("screen").b(0x8C, 0x06).w("screenseg")
    if anim.background:
        c.b(0x89, 0xDF, 0xBE).w("behind").b(0xB9).w(sw * sh * bpp // 16)
        c.b(0xF3, 0xA5)                                     # rep movsw
    c.b(0x8C, 0xC8)                                         # mov ax,cs: fill in segments
    for block in ("under", "sprite", "show"):
        c.b(0xA3).w(block + "seg")
    c.hook_frames()

    c.label("tick")
    # Next position. Each entry is: place on screen, offset into the area, length.
    for axis, field in (("x", 0), ("y", 2)):
        c.b(0x8B, 0x36).w(axis + "at")                      # mov si,[xat]
        for targets in (("under_src", "show_dst"), ("under_dst", "show_src"),
                        ("under_len", "show_len")):
            c.b(0xAD)                                       # lodsw
            for t in targets:
                c.b(0xA3).w(t + axis)
        c.b(0x81, 0xFE).w(axis + "end").b(0x75, 0x03)       # cmp si,end / jne +3
        c.b(0xBE).w(axis + "path").b(0x89, 0x36).w(axis + "at")
    # Next picture. Each entry is: ticks to stay, address.
    c.b(0xFE, 0x0E).w("hold").b(0x75).rel("same")           # dec byte [hold] / jnz
    c.b(0x8B, 0x36).w("frameat").b(0x81, 0xFE).w("frameend").b(0x75, 0x03)
    c.b(0xBE).w("frames_").b(0xAC, 0xA2).w("hold").b(0xAD, 0xA3).w("sprite")
    c.b(0x89, 0x36).w("frameat")
    c.label("same")

    # Build the area in memory: background, then the sprite with transparency.
    c.b(0x0E, 0x07, 0xBB).w("area").b(0xB9).w(area_stride).b(0xBA).w(anim.height)
    bios(0x04)                                              # Set Destination Buffer
    if anim.background:
        c.b(0x31, 0xDB).call("mode").b(0xBB).w("under").call("blit")
    else:
        bios(0x1E, 0x31, 0xDB)                              # Fill Dest Buffer with color 0
        bios(0x18)
    c.b(0xBB).w(0x0100).call("mode").b(0xBB).w("sprite").call("blit")
    # Wait for the tick, then copy the finished area to the screen.
    c.label("wait").b(0xB4, 0x01, 0xCD, 0x16, 0x75).rel("key")
    c.b(0x83, 0x3E).w("frames").b(2, 0x72).rel("wait")
    c.b(0xC7, 0x06).w("frames").w(0)
    c.b(0xC4, 0x1E).w("screen").b(0xB9).w(sw * bpp // 8).b(0xBA).w(sh)   # les bx,[screen]
    bios(0x04)
    c.b(0x31, 0xDB).call("mode").b(0xBB).w("show").call("blit")
    c.jmp("tick")

    c.label("key").b(0x31, 0xC0, 0xCD, 0x16).unhook_frames()
    c.b(0xB8, 0x03, 0x00, 0xCD, 0x10).exit()                # back to 80-column text
    c.label("mode")
    bios(0x02)                                              # Set Transfer Mode bx
    c.b(0xC3)
    c.label("blit").b(0x0E, 0x07, 0xB9).w(1).b(0x31, 0xD2, 0x31, 0xF6, 0x31, 0xFF)
    c.b(0xB8, 0x00, 0x08, 0xCD, 0xEF)                       # BLT Copy the block at es:bx
    bios(0x18)                                              # GCP Wait
    c.b(0xC3).frame_isr()

    # BLT COPY blocks: address, stride, source x y, destination x y, width, height, mask
    def block(name, src, width, names):
        c.label(name).w(src).label(name + "seg").w(0).w(width)
        for item in names:
            if isinstance(item, str):
                c.label(item).w(0)
            else:
                c.w(item)
        c.w(0xFFFF)
    if anim.background:
        block("under", "behind", sw * bpp // 8, ("under_srcx", "under_srcy", "under_dstx",
                                                 "under_dsty", "under_lenx", "under_leny"))
    else:                                   # still written to, never drawn
        block("under", 0, 0, ("under_srcx", "under_srcy", "under_dstx", "under_dsty",
                              "under_lenx", "under_leny"))
    block("sprite", 0, stride, (0, 0, anim.border, anim.border, sprite_w, sprite_h))
    block("show", "area", area_stride, ("show_srcx", "show_srcy", "show_dstx", "show_dsty",
                                        "show_lenx", "show_leny"))
    c.label("screen").w(0).label("screenseg").w(0)
    c.label("xat").w("xpath").label("yat").w("ypath").label("frameat").w("frames_")
    c.label("hold").b(1)
    c.label("palette")
    for word in anim.words:
        c.w(word)
    for axis, entries in (("x", anim.xs), ("y", anim.ys)):
        c.label(axis + "path").data(b"".join(struct.pack("<3H", *e) for e in entries))
        c.label(axis + "end")
    c.label("frames_")
    for i, hold in enumerate(anim.holds):
        c.b(hold).w(f"pic{i}")
    c.label("frameend").message(title)
    if len(c.code) & 1:                     # the graphics chip needs even addresses
        c.b(0)
    for i, blob in enumerate(pixels):
        c.label(f"pic{i}").data(blob)
    if anim.background:
        c.label("behind").data(pack_rows(anim.background, bpp))
    c.label("area").data(bytes(area_stride * anim.height))
    return c.build()


def preview(name, anim):
    sw, sh, _ = MODES[anim.mode]
    colors = [word_rgb(w) for w in anim.words]
    # Stop after whole trips where possible, so the preview loops smoothly.
    trip = max(len(anim.xs), len(anim.ys), sum(anim.holds))
    clock, done, images = 0.0, 0, []
    if anim.background:
        images.append((0, 0, anim.background, 0))
    else:
        images.append((0, 0, [[0] * sw] * sh, 0))
    last = None
    for x, y, frame in islice(ticks(anim), min(trip, PREVIEW_TICKS)):
        clock += 100 / TICK_HZ
        delay, done = round(clock) - done, round(clock)
        if (x, y, frame) == last:           # nothing moved: show the last one longer
            images[-1] = (*images[-1][:3], images[-1][3] + delay)
            continue
        last = x, y, frame
        images.append((x[0], y[0], compose(anim, x, y, frame), delay))
    gif.write(name, sw, sh, colors, images)


def header(anim, name):
    bpp = MODES[anim.mode][2]
    blobs = [pack_rows(f, bpp, even=True) for f in anim.frames]
    h, up = len(anim.frames[0]), name.upper()
    return (f"/* {bpp} bpp animation; color 0 is transparent. Frame n starts at\n"
            f" * {name}_pixels + n * {up}_FRAME_BYTES. BLT COPY needs it word-aligned. */\n"
            f"#define {up}_FRAMES {len(blobs)}\n#define {up}_WIDTH {len(anim.frames[0][0])}\n"
            f"#define {up}_HEIGHT {h}\n#define {up}_STRIDE {len(blobs[0]) // h}\n"
            f"#define {up}_FRAME_BYTES {len(blobs[0])}\n"
            f"/* 60 Hz display frames to show each picture */\n"
            + "static const " + c_array(f"{name}_time", [t * 2 for t in anim.holds], "unsigned short")
            + "static const " + c_array(f"{name}_palette", anim.words, "unsigned short", 8)
            + "static const " + c_array(f"{name}_pixels", b"".join(blobs)))


def assembly(anim, name):
    bpp = MODES[anim.mode][2]
    blobs = [pack_rows(f, bpp, even=True) for f in anim.frames]
    h = len(anim.frames[0])
    stride = len(blobs[0]) // h
    return (f"; {bpp} bpp animation; color 0 is transparent\n"
            f"; Frame n starts at {name}_pixels + n * {name}_frame_bytes\n"
            f"{name}_frames equ {len(blobs)}\n{name}_width equ {len(anim.frames[0][0])}\n"
            f"{name}_height equ {h}\n{name}_stride equ {stride}\n"
            f"{name}_frame_bytes equ {len(blobs[0])}\n"
            f"{name}_time:                  ; 60 Hz display frames to show each picture\n"
            f"        dw      {','.join(str(t * 2) for t in anim.holds)}\n"
            + asm_data(name, anim.words, b"".join(blobs), stride))


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("files", nargs="+", help="PNG frames in order, or a GIF")
    p.add_argument("-o", "--output", required=True, help=".com, .gif, .h or .asm")
    p.add_argument("--sheet", metavar="COLSxROWS", help="cut one PNG into this many frames")
    p.add_argument("--width", type=int, help="resize the frames to this many pixels wide")
    p.add_argument("--fps", type=float, help="pictures per second (default: the GIF's own "
                   "timing, or 10); at most 30")
    p.add_argument("--motion", choices=("still", "bounce", "across"), default="still")
    p.add_argument("--speed", type=int, default=2, help="pixels moved every 1/30 second (default 2)")
    p.add_argument("--background", metavar="PNG", help="picture behind the sprite")
    p.add_argument("--color", help="plain background color such as 000055 (default black)")
    p.add_argument("--mode", type=int, choices=MODES, default=2,
                   help="INT EFh screen mode (default 2, 320x200x16)")
    a = p.parse_args()

    kind = os.path.splitext(a.output)[1].lower()
    if kind not in (".com", ".gif", ".h", ".asm"):
        raise ToolError("output must end in .com, .gif, .h or .asm")
    if os.path.abspath(a.output) in map(os.path.abspath, a.files):
        raise ToolError("the output would overwrite an input file")
    if a.background and a.color:
        raise ToolError("use --background or --color, not both")
    if not 1 <= a.speed <= 32:
        raise ToolError("--speed must be 1-32")
    if a.fps is not None and not 0.2 <= a.fps <= 30:
        raise ToolError("--fps must be 0.2-30")
    sheet = None
    if a.sheet:
        try:
            cols, rows = sheet = tuple(map(int, a.sheet.lower().split("x")))
        except ValueError:
            cols = rows = 0
        if cols < 1 or rows < 1:
            raise ToolError("--sheet looks like 8x1: columns, then rows")
    pictures, delays = load(a.files, sheet)
    sw, sh, _ = MODES[a.mode]
    if a.width is not None:
        if not 1 <= a.width <= sw:
            raise ToolError(f"--width must be 1-{sw}")
        # The screen is 4:3 in every mode, so pixels are not square.
        h = max(1, round(a.width * len(pictures[0]) / len(pictures[0][0]) * (sh / 3) / (sw / 4)))
        pictures = [shrink(rows, a.width, h) for rows in pictures]
    background = resize(read_png(a.background), sw, sh, False) if a.background else None
    color = parse_color(a.color) if a.color else None
    anim = build(pictures, delays, a.mode, a.motion, a.speed, a.fps, background, color)
    name = os.path.splitext(os.path.basename(a.output))[0]
    if kind == ".com":
        try:
            save(a.output, animation_com(anim, name))
        except ToolError as e:
            raise ToolError(f"{e} Try a smaller --width, fewer frames"
                            + (", or no --background" if background else "")) from None
    elif kind == ".gif":
        preview(a.output, anim)
    else:
        save(a.output, (header if kind == ".h" else assembly)(anim, c_name(name)))
    print(f"{len(anim.frames)} frames of {len(anim.frames[0][0])}x{len(anim.frames[0])}")
    print(f"wrote {a.output} ({os.path.getsize(a.output)} bytes)")


if __name__ == "__main__":
    run(main)
