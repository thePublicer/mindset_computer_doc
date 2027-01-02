# Graphics

[← All tools](../README.md)

Pictures, fonts, animations and game levels, and how fast a Mindset draws. Run the commands in the `tools` folder.

## Picture converter

Open `pictures.html` in a web browser, or choose it on the start page, `start.html`. It works offline, straight from your copy of this folder, and your picture stays on your computer.

1. **Open, drop or paste a picture** of any kind the browser can show, such as JPEG, PNG, WebP or GIF (its first frame).
2. **Compare the seven screen modes** in the row below the picture, and click one.
3. **Adjust** the shape, brightness, contrast and color, and how dots are mixed. *Scattered dots* suits photos. *Regular pattern* looks calmer and suits drawings.
4. **Change single colors** if you like: click one and move the sliders. *Choose them again* goes back.
5. **Try it** shows it on the [emulated Mindset](../../docs/emulator-guide.md#in-the-browser). **Save** it as `.COM`, a program that shows the picture on the Mindset; as `.ASM` or `.H` for your own program; as `.BAS` and `.PIC` [for BASIC](#pictures-for-basic); or as `.PNG`.

- **In the 4-color modes** the converter picks colors whose dots mix well, so small colorful things keep their color next to a lot of gray. Black can become a very dark color then, also in the bars beside the picture. *Most common ones* keeps closer to the overall look, and is often better for a drawing on black.
- **Which screen do you have?** A TV or analog monitor shows 512 colors. A digital RGB monitor has only 16 fixed ones, so choose it under *For a*: the converter then picks from those.
- **Sprite** makes a small picture for `BLT COPY`. Clear parts of a PNG stay see-through. For a picture without them, *Make the color of the upper left corner see-through* removes a plain background. Choose a mode with the number of colors that your game uses.

With the same settings it writes the same files as `makeimage.py`, which is better for build scripts.

### Pictures for BASIC

`Save .BAS` and `Save .PIC` belong together: a program for the [Mindset's own BASIC](../../docs/basic-guide.md#pictures-from-a-file), and the picture that it loads.

1. Click both. Give the picture a name of up to 8 letters first.
2. Put both files on a floppy image with the [Disk Builder](disks-and-cable.md) or `makedisk.py`.
3. Start BASIC on the Mindset and type `RUN "PHOTO"`. A 16-color screen takes about three seconds to load. A key ends the program.

The program looks for the picture on the current drive, then on `A:` and `B:`. It sets your colors first, so the picture appears in them.

With *Sprite* you get a small picture in an array, which `PUT` draws. For something that moves by itself, use the [sprite editor](#sprites) instead.

## Pictures

```bash
./makeimage.py screen photo.png --mode 2 -o preview.png
./makeimage.py screen photo.png --mode 2 -o photo.com
./makeimage.py screen photo.png -o photo.bas    # for BASIC, with photo.pic
./makeimage.py sprite ship.png -o ship.h        # or ship.asm, ship.bas
./makeimage.py dump vram.bin --mode 2 -o vram.png
```

`--mode` is the `INT EFh` screen mode, 0-6. `--colors common` takes the most common colors in the 4-color modes, instead of ones that mix well. Input must be PNG; on a Mac, `sips -s format png in.jpg --out in.png` converts other formats. Sprites keep color 0 for transparent pixels, as a transparent `BLT COPY` expects. `dump` also reads a screen that BASIC saved with `BSAVE`.

### Palette calculator in the browser

Open `palette.html` in a web browser, or choose it on the start page, `start.html`. A color on the Mindset is one number with two colors in it: one for a TV or analog monitor (512 to choose from) and one for a digital monitor (16). This page builds that number.

1. Click one of the 16 colors.
2. Move the sliders for red, green and blue. The closest monitor color is chosen for you. Untick **Auto-match RGB** to choose another.
3. Copy the single number, or all 16 as a table for assembly or C.

Type a number such as `E03F` into **Hex** to see what it means. The **K** bit matters only if you [mix in outside video](../../docs/genlock-and-video.md#2-per-color-keying-with-the-palette-k-bit). The standard colors are those of our other tools. The BIOS starts with slightly different ones.

## Fonts

```bash
./makefont.py examples/font.png --size 8x8 --proportional --text "Hello, Mindset!" -o hello.png
./makefont.py examples/font.png --size 8x8 --proportional --text "Hello, Mindset!" -o hello.com
./makefont.py digits.png --size 16x24 --chars 0123456789 -o digits.h
```

Draw the characters in a grid of equal cells, reading left to right and then down. They are taken as ASCII starting with the space unless you list them with `--chars`. The most common color is the paper. `--proportional` trims each character to its own width. A font only suits screen modes with the same number of colors as its `--mode`; the default is mode 2.

`-o` takes `.png` (preview), `.com` (shows the text on the Mindset), or `.h` and `.asm` (the font for C and assembly).

### Font editor

Open `fonteditor.html` in a web browser, or choose it on the start page, `start.html`. It works offline, or [online](https://thepublicer.github.io/mindset_computer_doc/tools/fonteditor.html), and starts with a whole alphabet that you can change.

- **Choose** a character in the list, or click the list and type it. Then draw. Start on a white dot, or use the right mouse button, to rub out.
- **On the screen** shows your own text as the Mindset will.
- **Each as wide as it is drawn** makes an `i` narrower than an `M`. Without it all letters take the same room.
- **Bolder** and **Twice the size** change all characters at once. A character can have up to 64x64 dots.
- **Import picture** reads a grid of letters, as `makefont.py` does. `Save .PNG` writes one, with clear paper and 16 characters in a line.

`Try it` shows your text in the [browser emulator](../../docs/emulator-guide.md#in-the-browser). `Save .COM`, `.H` and `.ASM` give the same files as `makefont.py`. `Save project` keeps everything in a `.json` file for later. The letters `ä` or `é` are no part of ASCII: their codes from 128 on are up to your program.

## Animations

```bash
./animate.py examples/ball.png --sheet 8x1 --motion bounce --color 0000aa -o ball.gif
./animate.py examples/ball.png --sheet 8x1 --motion bounce --color 0000aa -o ball.com
./animate.py walk1.png walk2.png walk3.png --fps 8 --motion across --background street.png -o walk.com
./animate.py cat.gif --width 80 -o cat.com
```

`-o` picks the output: `.gif` (preview), `.com` (runs on the Mindset until you press a key), or `.h` and `.asm` (frames, timing and palette for C and assembly). `--motion` is `still`, `bounce` or `across`, and `--speed` is in pixels every 1/30 second.

- Everything must fit in one 64 KB `.COM`. In mode 2 that is about 25 frames of 64x64, or half as many with a background picture. `--width` shrinks large frames.
- The sprite and the background share one palette. With a background picture, the sprite gets up to 7 of the 16 colors.
- Very large sprites can tear while moving, because copying them takes longer than the screen's blank period.

To move pictures and a mouse pointer over any background without flicker, see [Sprites and the Mouse Pointer](../../docs/sprites-and-pointer.md) and its example [`pointer.asm`](../examples/pointer.asm).

## Sprites

Open `spriteeditor.html` in a web browser, or choose it on the start page, `start.html`. It works offline, straight from your copy of this folder, and starts with a swimming fish.

- **Draw** up to 32 pictures of 1x1 to 128x128 dots. `Copy` makes the next picture from this one, and *Picture before* shows the last one faintly.
- **Color 0** is see-through. The right mouse button picks up a color. The sliders give the Mindset's 512 TV colors.
- **On the screen** shows the sprite moving as it will in the `.COM` file.
- **Import a picture**, also one with several pictures side by side.
- **Screen** changes the screen mode. With fewer colors, the most used ones stay.

| Button | What you get |
| :--- | :--- |
| Try it | The same program, at once in the [browser emulator](../../docs/emulator-guide.md#in-the-browser) |
| Save .COM | A program that shows the sprite moving, the same as from `animate.py` |
| Save .ASM, Save .H | Colors and dots, for assembly or C. Several pictures also get their timing |
| For BASIC, *One object* | A program for the [Mindset's own BASIC](../../docs/basic-guide.md#objects-sprites-that-move-by-themselves) that makes a moving object, with up to 8 pictures. A bouncing sprite only goes from side to side there |
| For BASIC, *Many sprites at once* | Up to 32 sprites that your BASIC program [moves with one line](../../docs/basic-guide.md#many-sprites-at-once). Save both files: `.SPR` holds the pictures and a small machine program, `.BAS` is an example |
| Save .PNG | All pictures side by side, for `animate.py --sheet` or another program |
| Save project | A `.json` file that the editor can open again |

The `.BAS` files are text. Copy them to a disk with [`makedisk.py`](disks-and-cable.md), start BASIC and type `RUN "FISH"`. *One object* draws each picture once before it starts, which takes a few seconds.

The sprite's 16, 4 or 2 colors are those of the whole screen. If your background needs some of them, leave them unused in the sprite. *Colors from a project* takes the 16 colors of a level or of another sprite; each dot keeps the nearest one.

## Levels

Open `leveleditor.html` in a web browser, or choose it on the start page, `start.html`. It works offline, straight from your copy of this folder, and starts with a sample level.

- **Draw** tiles of 16x16 or 8x8 pixels, up to 256 of them, with 16 colors of your choice.
- **Paint** the level with single tiles, rectangles or fills. The right mouse button picks up the tile under it.
- **Import a picture** to add its tiles, or to make a whole level from it. Repeated tiles are stored once.
- **Type** is a number from 0 to 255 for each tile. Your game decides what it means, such as 1 for solid ground.

| Button | What you get |
| :--- | :--- |
| Try it | The same program, at once in the [browser emulator](../../docs/emulator-guide.md#in-the-browser) |
| Save .COM | A program that shows the level on the Mindset. The arrow keys scroll and Esc quits |
| Save .ASM, Save .H | Colors, tiles, types and map, for assembly or C |
| For BASIC | A level that a program in the [Mindset's own BASIC](../../docs/basic-scrolling.md) scrolls with one line, with up to 32 sprites from the sprite editor on top. Save both files: `.LVL` holds the level, `.BAS` is a program to start from |
| Save project | A `.json` file that the editor can open again |

[`examples/levelview.asm`](../examples/levelview.asm) is the source of that program, and shows how a game can draw a level with `BLT Copy`. `makelevel.py` makes the same files from a project, plus a picture of the whole level:

```bash
./makelevel.py examples/level.json -o level.com
./makelevel.py examples/level.json -o level.png
```

[Your Second Game](../../docs/second-game.md) builds a platform game around a level, and [Your Third Game](../../docs/third-game.md) a scrolling one.

One project holds one level. Tiles and map must fit in about 63 KB.

## Graphics speed

```bash
./gfxspeed.py gfxspeed.com        # or gfxspeed.bin for a cartridge
```

This program times 22 kinds of drawing in all seven screen modes on the Mindset itself. It takes about a minute. The [Graphics Speed Guide](../../docs/graphics-speed.md) has the results from the emulator and explains them. Numbers from a real Mindset would be very welcome.

`cpuspeed.py` does the same for the processor: see the [Processor Speed Guide](../../docs/processor-speed.md).
