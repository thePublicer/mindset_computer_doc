# C Starter Kit

[← Back to README](../README.md)

A small C library for Mindset games, with an example game to change into your own. The files are in [`examples/c-starter/`](https://github.com/thePublicer/mindset_computer_doc/tree/main/examples/c-starter).

| File | What it is |
| :--- | :--- |
| [`mindset.h`](../examples/c-starter/mindset.h) | Everything you can call |
| [`mindset.c`](../examples/c-starter/mindset.c) | The library, about 240 lines of C |
| [`bricks.c`](../examples/c-starter/bricks.c) | Brick Break, the example game |
| [`start.S`](../examples/c-starter/start.S), [`com.ld`](../examples/c-starter/com.ld), [`Makefile`](../examples/c-starter/Makefile) | Turn it all into a `.COM` program |

**Short programs to start from:** the [C Cookbook](c-cookbook.md) has 16, one for each thing: a box, a circle, a sprite, the mouse, sound and more.

New to the Mindset? [Your First Game](first-game.md) explains frames, sprites and sound step by step, in assembly. The ideas are the same here.

---

## What You Need

- **`ia16-elf-gcc`**, a version of GCC that makes code for 16-bit processors: [gcc-ia16](https://github.com/tkchia/gcc-ia16). Other GCCs do not work, even with `-m16`: their code needs a 386, and the Mindset has an 80186.
- `make`, and Python 3 for the disk and cartridge commands.
- A Mindset, or [Mindset_Rust](https://github.com/thePublicer/Mindset_Rust) with your own BIOS.

The kit does not use a C library, so there is no `printf` or `malloc`. OpenWatcom cannot build it as it is, because the BIOS calls use GCC's way of writing assembly. For OpenWatcom see [`mindset-c`](programming-guide.md#mindset-c-libraries).

---

## Build and Run

```bash
cd examples/c-starter
make                    # bricks.com
make disk               # bricks.img, a floppy image
make cart               # bricks.bin, a cartridge image
mindset --bios boot.rom --cart1 bricks.bin
```

Arrow keys or a joystick move the paddle, and the space bar or a button starts the ball. Any other key stops the paddle. `Esc` ends the game.

To find mistakes, `make` also writes `bricks.map` with the names of the functions, for the [debugger](../tools/guides/programming.md#debugger).

To begin your own game, copy `bricks.c` to `mygame.c` and build it with `make GAME=mygame`.

---

## The Smallest Program

```c
#include "mindset.h"

int main(void)
{
    int x = 0;

    ms_screen(2);                           /* 320x200, 16 colors */
    while (ms_key() != MS_KEY_ESC) {
        ms_frame();                         /* wait for the next frame */
        ms_box(x, 90, 20, 20, 0);           /* rub out */
        x = (x + 1) % 300;
        ms_box(x, 90, 20, 20, 15);          /* draw */
    }
    return 0;                               /* back to text and DOS */
}
```

---

## The Library

| Call | What it does |
| :--- | :--- |
| `ms_screen(mode)` | Start graphics mode 0 to 6 ([list](bios-reference.md#int-efh--mindset-native-graphics--gcp-api)) and clear the screen |
| `ms_frame()` | Wait for the next frame, 60 per second. Also ends notes whose time is up |
| `ms_palette(colors, first, count)` | Set colors. `MS_COLOR(irgb, r, g, b)` makes one for both an RGB monitor and a TV |
| `ms_clear(color)`, `ms_box(x, y, width, height, color)` | Fill the screen or a rectangle |
| `ms_sprites(list, count)` | Draw pictures; color 0 is see-through |
| `ms_text(column, row, text)`, `ms_number(column, row, number, digits)` | Write text |
| `ms_joystick()` | `MS_UP`, `MS_DOWN`, `MS_LEFT`, `MS_RIGHT`, `MS_BUTTON1` and `MS_BUTTON2`, added up |
| `ms_key()` | The next key, or 0 if there is none. Never waits |
| `ms_play(voice, hz, volume, frames)` | Play a note on voice 1 to 4, volume 0 to 255, up to 4999 Hz |
| `ms_wait_key()` | Wait for a key and give it |
| `ms_colors` | The 16 colors that the machine starts with, for `ms_palette` |
| `ms_random(below)` | A number from 0 to `below - 1` |
| `ms_end()` | Silence and back to text. Happens by itself when `main` ends |

For everything else, call the BIOS yourself. [Calling the BIOS](c-cookbook.md#calling-the-bios) shows how:

| Call | What it does |
| :--- | :--- |
| `ms_bios(number, &registers)` | Any BIOS call. `ms_regs` holds the registers before and after |
| `ms_segment()` | The segment of your variables, for calls that want an address |
| `ms_wait_chip()` | Wait until the graphics chip has finished drawing |

### Things to know

- **Draw right after `ms_frame()`.** The screen is not being shown at that moment, so nothing flickers. Work out the movement first.
- **Rub out before you draw.** Nothing does it for you. Fill the old place, then draw the sprite at the new one.
- **Nothing is cut off at the left and top edges.** Keep sprites and boxes on the screen.
- **`int` has 16 bits**: −32768 to 32767. Use `long` for more, but it is slow. So are division and `float`.
- Code, data, variables and the stack share 64 KB.
- In the 640-pixel modes, text has 80 columns.

### Your own sprites

[`makeimage.py`](../tools/guides/graphics.md#pictures) turns a PNG into pixels for C:

```bash
../../tools/makeimage.py sprite ship.png -o ship.h
```

```c
#include "ship.h"

static ms_sprite ship = MS_SPRITE(ship_pixels, SHIP_STRIDE, 100, 50, SHIP_WIDTH, SHIP_HEIGHT);
```

Before the `static const unsigned char ship_pixels` in `ship.h`, add `__attribute__((aligned(2)))`: the graphics chip needs pictures to start at an even address. The colors are in `ship_palette`.

To draw a sprite dot by dot, use the [sprite editor](../tools/guides/graphics.md#sprites) in a web browser. Its `Save .H` gives the same kind of file.

---

## What Has Been Tested

- Built with `ia16-elf-gcc` 6.3.0 on a Mac. No other version or system was tried.
- Brick Break was run in Mindset_Rust on BIOS 1.07 and 2.10, from a disk and as a cartridge, with keyboard and joystick. A copy that plays by itself went through several levels. Leaving it gave back the DOS prompt, without sound left on.
- The 16 programs of the C Cookbook ran on both BIOS versions, as cartridges and from MS-DOS. This found a mistake: after `ms_sprites`, a box in color 0 drew nothing. If you copied `mindset.c` on or before 29 December 2026, take the new one.
- `ms_box`, `ms_sprites` and `ms_text` were looked at in all seven screen modes, on 1.07.
- **Nothing was run on a real Mindset.**

---

## See Also

- [Printing Guide](printing-guide.md#c): text and dots on a printer
- [C Cookbook](c-cookbook.md): 16 short programs
- [Programming Guide](programming-guide.md): the BIOS calls behind the library
- [Your Second Game](second-game.md): levels, walls and enemies
- [Your Third Game](third-game.md): scrolling, music and effects together
- [Tools](../tools/README.md): pictures, fonts, levels, music, disks and cartridges
