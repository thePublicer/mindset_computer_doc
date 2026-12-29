# C Cookbook

Short C programs to change into your own: draw, write, move, make a sound, read the mouse. They are the examples of the [BIOS Cookbook](bios-cookbook.md), which has them in assembly. They use the small library of the [C Starter Kit](c-starter-kit.md).

**See them run:** the [cookbook disk](../tools/guides/cartridges.md#the-cookbook-disk) shows all 16 from a menu, with their sources. You can [download it](https://github.com/thePublicer/mindset_computer_doc/releases/download/cookbook-1.0/cookbook.img).

| Draw | Move and react | Sound, time and data |
| :--- | :--- | :--- |
| [A box](#a-box) | [Move something smoothly](#move-something-smoothly) | [Play a tone](#play-a-tone) |
| [Dots and lines](#dots-and-lines) | [Draw behind the scenes](#draw-behind-the-scenes) | [Beep](#beep) |
| [A triangle and a circle](#a-triangle-and-a-circle) | [Did two things touch?](#did-two-things-touch) | [Read the clock](#read-the-clock) |
| [Text, the quick way](#text-the-quick-way) | [Read the mouse](#read-the-mouse) | [Talk over the cable](#talk-over-the-cable) |
| [Text at any place](#text-at-any-place) | [Read the joystick](#read-the-joystick) | [A file on a RAM cartridge](#a-file-on-a-ram-cartridge) |
| [A sprite](#a-sprite) | | |

---

## How to Use Them

Each example is a whole program. You need the compiler and the files of the [C Starter Kit](c-starter-kit.md#what-you-need).

1. Save the example in the folder `examples/c-starter`, for example as `mine.c`.
2. Type `make GAME=mine`. This makes `mine.com`.
3. `make GAME=mine disk` puts it on a floppy image, `make GAME=mine cart` in a cartridge image.

When `main` ends, the library switches the sound off and goes back to text.

### Calling the BIOS

The library does the common things. Everything else goes through `ms_bios`. Fill in the registers, call it, and read the answers from the same place:

- The first number is `0xEF` for graphics and `0xEE` for the rest. The high byte of `ax` chooses the call. The [BIOS Reference](bios-reference.md) lists them.
- Set `es` to `ms_segment()` when a register holds the address of your data.
- Drawing calls come back before the drawing is finished. Use `ms_wait_chip()` before you change or leave the data.
- In mode 2, the color is needed for every dot of a byte or word. Color 14 (`E`) is `color * 0x11` = `EE` in a byte and `color * 0x1111` = `EEEE` in a word.

---

## A Box

```c
#include "mindset.h"

int main(void)
{
    ms_screen(2);                               /* 320x200, 16 colors */
    ms_palette(ms_colors, 0, 16);
    ms_box(40, 30, 100, 60, 14);                /* x, y, width, height, color */
    ms_box(180, 100, 80, 80, 9);
    ms_wait_key();
    return 0;
}
```

---

## Dots and Lines

```c
#include "mindset.h"

static void dot(int x, int y, int color)
{
    int point[2] = { x, y };
    ms_regs r = { .ax = 0x0C00, .bx = (unsigned)point, .cx = 1, .dx = color * 0x1100 };

    r.es = ms_segment();
    ms_bios(0xEF, &r);
    ms_wait_chip();
}

static void line(int x1, int y1, int x2, int y2, int color)
{
    int points[4] = { x1, y1, x2, y2 };
    ms_regs r = { .ax = 0x0D00, .bx = (unsigned)points, .cx = 2, .dx = color * 0x1100 };

    r.es = ms_segment();
    ms_bios(0xEF, &r);
    ms_wait_chip();
}

int main(void)
{
    ms_screen(2);
    ms_palette(ms_colors, 0, 16);
    dot(20, 20, 14);
    dot(30, 20, 14);
    dot(40, 20, 14);
    line(60, 40, 260, 40, 10);
    line(260, 40, 160, 150, 10);
    line(160, 150, 60, 40, 10);
    ms_wait_key();
    return 0;
}
```

Many lines are faster in one call: put all the points in one list, and their number in `cx`.

---

## A Triangle and a Circle

```c
#include "mindset.h"

/* The corners are x, y, x, y and so on. */
static void polygon(const int *corners, int count, int color)
{
    ms_regs r = { .ax = 0x1900, .bx = (unsigned)corners, .cx = count, .dx = color * 0x1111 };

    r.es = ms_segment();
    ms_bios(0xEF, &r);
    ms_wait_chip();
}

static void ellipse(int x, int y, int across, int down, int color)
{
    int shape[8] = { x, y, across, down };      /* four zeros: all of it */
    ms_regs r = { .ax = 0x1A00, .bx = (unsigned)shape, .cx = 1, .dx = color * 0x1111 };

    r.es = ms_segment();
    ms_bios(0xEF, &r);
    ms_wait_chip();
}

int main(void)
{
    static const int triangle[] = { 80, 30, 140, 150, 20, 150 };

    ms_screen(2);
    ms_palette(ms_colors, 0, 16);
    polygon(triangle, 3, 12);
    ellipse(230, 100, 60, 50, 11);
    ms_wait_key();
    return 0;
}
```

- The dots of the screen are not square. A round circle needs a height of 5/6 of its width.
- With `0x1B00` in place of `0x1A00` you get only the outline.

---

## Text, the Quick Way

```c
#include "mindset.h"

static void text(int column, int row, const char *words, int color)
{
    ms_regs cursor = { .ax = 0x0200, .dx = row << 8 | column };
    ms_regs r = { .ax = 0x0000, .bx = color, .si = (unsigned)words };

    ms_bios(0x10, &cursor);
    while (words[r.cx])                         /* cx = the length */
        r.cx++;
    r.es = ms_segment();
    ms_bios(0xEE, &r);
}

int main(void)
{
    ms_screen(2);
    ms_palette(ms_colors, 0, 16);
    ms_text(12, 8, "In white: ms_text");
    text(12, 10, "Hello, Mindset!", 14);
    ms_wait_key();
    return 0;
}
```

In 320×200 there are 40 letters on a line and 25 lines.

---

## Text at Any Place

The quick way only writes in columns of 8 dots. This one writes anywhere and leaves the background alone. It needs a font with all letters side by side, and makes one from the letters in the ROM.

```c
#include "mindset.h"

static unsigned letters[8][96 * 2];             /* 8 lines, 96 letters, 4 bytes for each */

static struct {
    char type, gap;                             /* 0: all letters are equally wide */
    int width, height, row;
    const void *picture;
    unsigned segment;
    unsigned char first, last;
} font = { 0, 0, 8, 8, 96 * 4, letters, 0, 32, 127 };

static void make_font(void)
{
    ms_regs r = { .ax = 0x2500 };
    const unsigned char __far *rom;
    unsigned char *to;
    int letter, line, dot;

    ms_bios(0xEF, &r);                          /* es:si = the letters of the ROM */
    rom = (const unsigned char __far *)((unsigned long)r.es << 16 | (r.si + 32 * 8));
    for (letter = 0; letter < 96; letter++)
        for (line = 0; line < 8; line++) {
            unsigned bits = *rom++;

            to = (unsigned char *)letters[line] + letter * 4;
            for (dot = 0; dot < 8; dot++, bits <<= 1)
                if (bits & 0x80)
                    to[dot / 2] |= dot & 1 ? 0x0F : 0xF0;
        }
    font.segment = r.es = ms_segment();
    r.ax = 0x1F00;
    r.bx = (unsigned)&font;
    ms_bios(0xEF, &r);
}

static void text_at(int x, int y, const char *words, int color)
{
    struct { int x, y, length; const char *words; unsigned segment; } line = {
        x, y, 0, words, ms_segment() };
    ms_regs r = { .ax = 0x0200, .bx = 0x0100 }; /* color 0 is see-through */

    while (words[line.length])
        line.length++;
    ms_bios(0xEF, &r);
    r = (ms_regs){ .ax = 0x2100, .bx = (unsigned)&line, .cx = 0x0100, .dx = color * 0x11,
                   .es = line.segment };
    ms_bios(0xEF, &r);
    ms_wait_chip();
    r = (ms_regs){ .ax = 0x0200 };              /* back to normal */
    ms_bios(0xEF, &r);
}

int main(void)
{
    ms_screen(2);
    ms_palette(ms_colors, 0, 16);
    make_font();                                /* after ms_screen */
    text_at(83, 57, "Hello, Mindset!", 12);
    ms_wait_key();
    return 0;
}
```

`__far` is the compiler's word for a pointer with a segment of its own.

---

## A Sprite

```c
#include "mindset.h"

MS_PIXELS face[] = {                            /* one digit for each dot */
    0x00, 0xEE, 0xEE, 0x00,
    0x0E, 0xEE, 0xEE, 0xE0,
    0xEE, 0x1E, 0xE1, 0xEE,
    0xEE, 0xEE, 0xEE, 0xEE,
    0xEE, 0xEE, 0xEE, 0xEE,
    0xEE, 0x1E, 0xE1, 0xEE,
    0x0E, 0x11, 0x11, 0xE0,
    0x00, 0xEE, 0xEE, 0x00 };

int main(void)
{
    ms_sprite sprite = MS_SPRITE(face, 4, 150, 90, 8, 8);   /* 4 bytes a line, x, y, size */

    ms_screen(2);
    ms_palette(ms_colors, 0, 16);
    ms_sprites(&sprite, 1);
    ms_wait_key();
    return 0;
}
```

The [sprite editor](https://thepublicer.github.io/mindset_computer_doc/tools/spriteeditor.html) writes the lines of numbers for you.

---

## Move Something Smoothly

```c
#include "mindset.h"

int main(void)
{
    int x = 0;

    ms_screen(2);
    ms_palette(ms_colors, 0, 16);
    while (!ms_key()) {
        ms_frame();                             /* 60 times a second */
        ms_box(x, 90, 20, 20, 0);               /* paint over the old one */
        if (++x == 300)
            x = 0;
        ms_box(x, 90, 20, 20, 14);
    }
    return 0;
}
```

---

## Draw Behind the Scenes

Modes 0, 1 and 3 have room for two pictures. Draw the hidden one, then show it: nothing flickers, however long the drawing takes.

```c
#include "mindset.h"

static unsigned shown, hidden;                  /* the segments of the two pictures */

static unsigned on_screen(void)                 /* changes when the other one is shown */
{
    ms_regs r = { .ax = 0x0100 };

    ms_bios(0xEF, &r);
    return r.bx & 0x0400;
}

static void draw_hidden(void)                   /* all drawing goes there now */
{
    ms_regs r = { .ax = 0x0400, .cx = 80, .dx = 200, .es = hidden };

    ms_bios(0xEF, &r);
}

static void show(void)
{
    ms_regs r = { .ax = 0x1100 };
    unsigned old = on_screen();

    ms_wait_chip();
    ms_bios(0xEF, &r);
    while (on_screen() == old)                  /* at the end of the picture */
        ;
    old = shown;
    shown = hidden;
    hidden = old;
}

int main(void)
{
    static const unsigned colors[] = { 0x0000, 0x91C0, 0xE03F, 0xF1FF };
    ms_regs r = { .ax = 0x0E00 };
    int x = 0;

    ms_screen(1);                               /* 320x200, 4 colors */
    ms_palette(colors, 0, 4);
    ms_bios(0xEF, &r);                          /* where are they? */
    shown = r.bx;
    hidden = r.dx;
    while (!ms_key()) {
        draw_hidden();
        ms_clear(0);
        ms_box(x, 60, 80, 80, 2);
        show();
        x = (x + 2) % 240;
    }
    return 0;
}
```

Always ask for the two addresses, as here. On a Mindset II the second picture is in another place.

---

## Did Two Things Touch?

The graphics chip can tell you if a drawing covered a certain color.

```c
#include "mindset.h"

static void watch(int color)                    /* -1 to stop */
{
    ms_regs r = { .ax = 0x1200, .bx = 0xFF00 | color * 0x11 };

    if (color >= 0)
        ms_bios(0xEF, &r);
    r = (ms_regs){ .ax = color >= 0 ? 0x1602 : 0x1601 };
    ms_bios(0xEF, &r);
}

/* Like ms_box, but tells whether the box covered the color */
static int box_touches(int x, int y, int width, int height, int color)
{
    int box[5] = { color * 0x1111, x, y, width, height };
    ms_regs r = { .ax = 0x0900, .bx = (unsigned)box, .cx = 1, .es = ms_segment() };

    ms_bios(0xEF, &r);
    r.ax = 0x1800;
    ms_bios(0xEF, &r);                          /* bx: one bit for each box */
    return r.bx & 1;
}

int main(void)
{
    ms_screen(2);
    ms_palette(ms_colors, 0, 16);
    ms_box(150, 40, 20, 120, 12);               /* a red wall */
    watch(12);
    if (box_touches(140, 90, 16, 16, 14))
        ms_text(0, 0, "Hit!");
    if (!box_touches(60, 90, 16, 16, 14))
        ms_text(0, 1, "Missed.");
    watch(-1);
    ms_wait_key();
    return 0;
}
```

---

## Read the Mouse

```c
#include "mindset.h"

/* Steps since the last call. Down is positive. Returns 1 while a button is pressed. */
static int mouse(int *x, int *y)
{
    ms_regs r = { .ax = 0x1F00 };

    ms_bios(0xEE, &r);
    *x += (int)r.bx + (int)r.dx;                /* one of them is the mouse, */
    *y += (int)r.cx + (int)r.si;                /* the other is an empty port */
    return (r.ax & r.ax >> 8 & 0x30) != 0x30;
}

int main(void)
{
    int x = 160, y = 100;

    ms_screen(2);
    ms_palette(ms_colors, 0, 16);
    while (!ms_key()) {
        int pressed = mouse(&x, &y);

        x = x < 0 ? 0 : x > 316 ? 316 : x;      /* stay on the screen */
        y = y < 0 ? 0 : y > 196 ? 196 : y;
        ms_box(x, y, 4, 4, pressed ? 12 : 14);
    }
    return 0;
}
```

It leaves a line, like a pen. For a pointer that does not flicker, see [Sprites and the Mouse Pointer](sprites-and-pointer.md).

---

## Read the Joystick

```c
#include "mindset.h"

int main(void)
{
    int x = 160, y = 100;

    ms_screen(2);
    ms_palette(ms_colors, 0, 16);
    while (!ms_key()) {
        int stick = ms_joystick();

        ms_frame();
        if (stick & MS_UP && y > 0)
            y--;
        if (stick & MS_DOWN && y < 196)
            y++;
        if (stick & MS_LEFT && x > 0)
            x--;
        if (stick & MS_RIGHT && x < 316)
            x++;
        ms_box(x, y, 4, 4, stick & (MS_BUTTON1 | MS_BUTTON2) ? 12 : 11);
    }
    return 0;
}
```

---

## Play a Tone

```c
#include "mindset.h"

int main(void)
{
    ms_screen(2);
    ms_play(1, 440, 200, 0);                    /* voice, Hz, volume, 0 = no end */
    ms_wait_key();
    return 0;                                   /* this makes it silent */
}
```

With a number of frames in place of the last 0, `ms_frame()` ends the tone for you. That needs a program that calls `ms_frame()` all the time.

---

## Beep

```c
#include "mindset.h"

static void beeper(int on)
{
    ms_regs r = { .ax = 0x3800 | on };

    ms_bios(0xEE, &r);
}

int main(void)
{
    int i;

    ms_screen(2);
    beeper(1);
    for (i = 0; i < 12; i++)                    /* 0.2 seconds */
        ms_frame();
    beeper(0);
    ms_wait_key();
    return 0;
}
```

It stays silent if the user has switched the beeper off in the settings.

---

## Read the Clock

```c
#include "mindset.h"

int main(void)
{
    ms_screen(2);
    ms_palette(ms_colors, 0, 16);
    ms_text(0, 0, "  :  :  ");
    while (!ms_key()) {
        ms_regs r = { .ax = 0x0C00 };

        ms_bios(0xEE, &r);
        ms_number(0, 0, r.cx & 0xFF, 2);        /* hours */
        ms_number(3, 0, r.bx >> 8, 2);          /* minutes */
        ms_number(6, 0, r.bx & 0xFF, 2);        /* seconds */
        ms_frame();
    }
    return 0;
}
```

---

## Talk over the Cable

This sends everything you type to the first serial port and shows what comes back. `Esc` ends it.

```c
#include "mindset.h"

static unsigned arrived[64];                    /* a word for each character */
static unsigned char leaving[64];

static ms_regs serial(unsigned ax, unsigned bx, unsigned cx)
{
    ms_regs r = { .ax = ax, .bx = bx, .cx = cx, .es = ms_segment() };   /* dx = 0: first port */

    ms_bios(0xEE, &r);
    return r;
}

int main(void)
{
    ms_regs speed = { .ax = 0x00E3 };           /* 9600 baud, 8 bits, no parity, 1 stop bit */
    int key;

    ms_screen(2);
    ms_palette(ms_colors, 0, 16);
    ms_bios(0x14, &speed);
    serial(0x2C00, (unsigned)arrived, 64);
    serial(0x2D00, (unsigned)leaving, 64);
    serial(0x2E03, 3, 0);                       /* ready, and use both */
    while ((key = ms_key()) != MS_KEY_ESC) {
        if (key && key < 256)
            serial(0x2800 | key, 0, 0);
        if (!(serial(0x2B00, 0, 0).ax & 0x0100)) {      /* something has arrived */
            ms_regs show = { .ax = 0x0E00 | (serial(0x2900, 0, 0).ax & 0xFF), .bx = 14 };

            ms_bios(0x10, &show);
        }
    }
    serial(0x2E00, 0, 0);                       /* off again: important */
    return 0;
}
```

It needs an [RS-232 module](peripherals-and-storage.md). Switch the port off before the program ends, because the BIOS would go on writing into your memory.

---

## A File on a RAM Cartridge

> **This erases the cartridge in the right slot.** Use an empty one.

```c
#include "mindset.h"

static unsigned cartridge(unsigned ax, unsigned bx, unsigned cx, unsigned dx, void *data)
{
    ms_regs r = { ax | 1, bx, cx, dx, (unsigned)data, 0, ms_segment() };    /* 1: right slot */

    ms_bios(0xEE, &r);
    return r.ax;                                /* 0 = it worked */
}

static void format(void)
{
    ms_regs r = { .ax = 0x1501, .bx = 4 << 8 | 127, .cx = 0x0122, .dx = 256, .si = 8 };

    /* 4 files, 128 blocks (minus 1) of 256 bytes, 8 x 4 KB */
    ms_bios(0xEE, &r);
}

int main(void)
{
    static char name[20] = "HISCORE DAT";
    static char out[256] = "Saved for later!", back[256];

    ms_screen(2);
    ms_palette(ms_colors, 0, 16);
    cartridge(0x1400, 0, 0, 0, 0);              /* look at the slot first */
    format();
    cartridge(0x1700, 0, 0, 0, name);           /* name file 0 */
    if (cartridge(0x1900, 0, 1, 0, out) == 0 && /* write a block, read it back */
        cartridge(0x1800, 0, 1, 0, back) == 0)
        ms_text(0, 0, back);
    else
        ms_text(0, 0, "No luck");
    ms_wait_key();
    return 0;
}
```

Format only once. After that, `0x1400` returns 1, and you can use the files at once. The file number is in the high byte of `bx`, the block in the low byte.

---

## What Has Been Tested

- All 16 programs were built with `ia16-elf-gcc` 6.3.0, with every warning counted as an error.
- Each ran in Mindset_Rust on BIOS 1.07 and 2.10, as a cartridge and from MS-DOS 2.11, and gave the DOS prompt back at its end. We looked at every picture.
- The mouse, the joystick and the keys were simulated. The recorded tone had the right pitch, and the beep the right length.
- The cable example ran with a plug that sends everything back, not with a second computer.
- **Nothing was run on a real Mindset.**

---

## See Also

- [BIOS Cookbook](bios-cookbook.md): the same examples in assembly
- [C Starter Kit](c-starter-kit.md): the library, and a whole game
- [BIOS Reference](bios-reference.md): all calls with their registers
- [Graphics Speed Guide](graphics-speed.md): how much fits into one picture
