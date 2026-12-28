# Graphics

[← All tools](../README.md)

Pictures, fonts, animations and game levels, and how fast a Mindset draws. Run the commands in the `tools` folder.

## Pictures

```bash
./makeimage.py screen photo.png --mode 2 -o preview.png
./makeimage.py screen photo.png --mode 2 -o photo.com
./makeimage.py sprite ship.png -o ship.h
./makeimage.py dump vram.bin --mode 2 -o vram.png
```

`--mode` is the `INT EFh` screen mode, 0-6. Input must be PNG; on a Mac, `sips -s format png in.jpg --out in.png` converts other formats. Sprites keep color 0 for transparent pixels, as a transparent `BLT COPY` expects.

## Fonts

```bash
./makefont.py examples/font.png --size 8x8 --proportional --text "Hello, Mindset!" -o hello.png
./makefont.py examples/font.png --size 8x8 --proportional --text "Hello, Mindset!" -o hello.com
./makefont.py digits.png --size 16x24 --chars 0123456789 -o digits.h
```

Draw the characters in a grid of equal cells, reading left to right and then down. They are taken as ASCII starting with the space unless you list them with `--chars`. The most common color is the paper. `--proportional` trims each character to its own width. A font only suits screen modes with the same number of colors as its `--mode`; the default is mode 2.

## Animations

```bash
./animate.py examples/ball.png --sheet 8x1 --motion bounce --color 0000aa -o ball.gif
./animate.py examples/ball.png --sheet 8x1 --motion bounce --color 0000aa -o ball.com
./animate.py walk1.png walk2.png walk3.png --fps 8 --motion across --background street.png -o walk.com
./animate.py cat.gif --width 80 -o cat.com
```

`-o` picks the output: `.gif` (preview), `.com` (runs on the Mindset until you press a key) or `.h` (frames, timing and palette for C). `--motion` is `still`, `bounce` or `across`, and `--speed` is in pixels every 1/30 second.

- Everything must fit in one 64 KB `.COM`. In mode 2 that is about 25 frames of 64x64, or half as many with a background picture. `--width` shrinks large frames.
- The sprite and the background share one palette. With a background picture, the sprite gets up to 7 of the 16 colors.
- Very large sprites can tear while moving, because copying them takes longer than the screen's blank period.

To move pictures and a mouse pointer over any background without flicker, see [Sprites and the Mouse Pointer](../../docs/sprites-and-pointer.md) and its example [`pointer.asm`](../examples/pointer.asm).

## Levels

Open `leveleditor.html` in a web browser. It works offline, straight from your copy of this folder, and starts with a sample level.

- **Draw** tiles of 16x16 or 8x8 pixels, up to 256 of them, with 16 colors of your choice.
- **Paint** the level with single tiles, rectangles or fills. The right mouse button picks up the tile under it.
- **Import a picture** to add its tiles, or to make a whole level from it. Repeated tiles are stored once.
- **Type** is a number from 0 to 255 for each tile. Your game decides what it means, such as 1 for solid ground.

| Button | What you get |
| :--- | :--- |
| Save .COM | A program that shows the level on the Mindset. The arrow keys scroll and Esc quits |
| Save .ASM, Save .H | Colors, tiles, types and map, for assembly or C |
| Save project | A `.json` file that the editor can open again |

[`examples/levelview.asm`](../examples/levelview.asm) is the source of that program, and shows how a game can draw a level with `BLT Copy`. `makelevel.py` makes the same files from a project, plus a picture of the whole level:

```bash
./makelevel.py examples/level.json -o level.com
./makelevel.py examples/level.json -o level.png
```

[Your Second Game](../../docs/second-game.md) builds a platform game around a level.

One project holds one level. Tiles and map must fit in about 63 KB.

## Graphics speed

```bash
./gfxspeed.py gfxspeed.com        # or gfxspeed.bin for a cartridge
```

This program times 22 kinds of drawing in all seven screen modes on the Mindset itself. It takes about a minute. The [Graphics Speed Guide](../../docs/graphics-speed.md) has the results from the emulator and explains them. Numbers from a real Mindset would be very welcome.
