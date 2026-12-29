#include "mindset.h"

/* ---------------------------------------------------------------- calling the BIOS */

typedef struct { unsigned ax, bx, cx, dx, si, di; } regs;

/* Pointers in the registers mean our own segment, so es = ds. The BIOS may change any register
   except ss and sp. */
#define BIOS(number)                                                        \
    __asm__ volatile("push %%ds; push %%bp; push %%ds; pop %%es; int $" number \
                     "; pop %%bp; pop %%ds"                                 \
                     : "+a"(ax), "+b"(bx), "+c"(cx), "+d"(dx), "+S"(si), "+D"(di) \
                     : : "es", "cc", "memory")

static unsigned graphics(unsigned ax, unsigned bx, unsigned cx, unsigned dx, unsigned si,
                         unsigned di)
{
    BIOS("0xEF");
    return ax;
}

static unsigned mindset(unsigned ax, unsigned bx, unsigned cx, unsigned dx, unsigned si,
                        unsigned di)
{
    BIOS("0xEE");
    return ax;
}

unsigned ms_segment(void)
{
    unsigned segment;

    __asm__("mov %%ds, %0" : "=r"(segment));
    return segment;
}

static unsigned video(unsigned ax, unsigned bx, unsigned cx, unsigned dx)
{
    unsigned si = 0, di = 0;
    BIOS("0x10");
    return ax;
}

/* ---------------------------------------------------------------- screen */

extern char ms_frame_interrupt[];
static unsigned fill;                   /* color 1 in every pixel of a word */
static unsigned text_mode;              /* the one to go back to */

/* Set Display Interrupt Address: es:bx = what to call each frame, 0:0 for nothing. */
static void stop_frames(void)
{
    unsigned ax = 0x0F00, bx = 0;

    __asm__ volatile("push %%ds; push %%bp; mov %%bx, %%es; int $0xEF; pop %%bp; pop %%ds"
                     : "+a"(ax), "+b"(bx) : : "cx", "dx", "si", "di", "es", "cc", "memory");
}

void ms_screen(int mode)
{
    static const unsigned fills[] = { 0xFFFF, 0x5555, 0x1111, 0xFFFF, 0x5555, 0x5555, 0xFFFF };

    if (!fill)
        text_mode = video(0x0F00, 0, 0, 0) & 0xFF;
    graphics(mode, 0, 0, 0, 0, 0);
    fill = fills[mode];
    graphics(0x0F00, (unsigned)ms_frame_interrupt, 0, 0, 0, 0);
}

static void silence(void);

void ms_end(void)
{
    if (!fill)
        return;
    fill = 0;
    stop_frames();
    silence();
    video(text_mode, 0, 0, 0);
}

void ms_palette(const unsigned *colors, int first, int count)
{
    graphics(0x0A00, (unsigned)colors, count, first, 0, 0);
}

const unsigned ms_colors[16] = {        /* black, dark blue, green, cyan, red, magenta, yellow, gray */
    0x0000, 0x10C0, 0x2018, 0x30D8, 0x4003, 0x50C3, 0x601B, 0x70DB,
    0x8049, 0x91C0, 0xA038, 0xB1F8, 0xC007, 0xD1C7, 0xE03F, 0xF1FF };   /* the same, light */

void ms_wait_chip(void)
{
    graphics(0x1800, 0, 0, 0, 0, 0);
}

void ms_clear(int color)
{
    graphics(0x1E00, color * fill, 0, 0, 0, 0);
    ms_wait_chip();
}

void ms_box(int x, int y, int width, int height, int color)
{
    struct { unsigned pattern; int x, y, width, height; } box = {
        color * fill, x, y, width, height };

    if (width <= 0 || height <= 0)
        return;
    graphics(0x0900, (unsigned)&box, 1, 0, 0, 0);
    ms_wait_chip();
}

void ms_sprites(ms_sprite *list, int count)
{
    unsigned segment = ms_segment();
    int i;

    if (count <= 0)
        return;
    for (i = 0; i < count; i++)
        list[i].segment = segment;
    graphics(0x0200, 0x0100, 0, 0, 0, 0);       /* color 0 is transparent, plain copy */
    graphics(0x0800, (unsigned)list, count, 0, 0, 0);
    ms_wait_chip();
    graphics(0x0200, 0x0000, 0, 0, 0, 0);       /* or a box in color 0 would draw nothing */
}

void ms_text(int column, int row, const char *text)
{
    unsigned length = 0;

    while (text[length])
        length++;
    if (!length)
        return;
    video(0x0200, 0, 0, row << 8 | column);
    mindset(0x0000, 0x000F, length, 0, (unsigned)text, 0);
}

void ms_number(int column, int row, unsigned number, int digits)
{
    char text[6];

    if (digits > 5)
        digits = 5;
    text[digits] = 0;
    while (digits--) {
        text[digits] = '0' + number % 10;
        number /= 10;
    }
    ms_text(column, row, text);
}

/* ---------------------------------------------------------------- input */

int ms_joystick(void)
{
    unsigned ports = mindset(0x1F00, 0, 0, 0, 0, 0);
    /* Directions from port A, buttons from either; a switch that is on reads as 0. */
    unsigned bits = ~((ports >> 8 | 0x0F) & ports) & 0x3F;

    if ((bits & 0x0F) == 0x0F)                  /* all four directions: that is a mouse */
        bits &= 0x30;
    return bits;
}

int ms_key(void)
{
    unsigned key;

    __asm__ volatile("mov $0x100, %%ax; int $0x16; jnz 1f; xor %%ax, %%ax; jmp 2f;"
                     "1: xor %%ah, %%ah; int $0x16; 2:"
                     : "=a"(key) : : "bx", "cx", "dx", "cc", "memory");
    return key & 0xFF ? key & 0xFF : key ? 0x100 | key >> 8 : 0;
}

int ms_wait_key(void)
{
    int key;

    while (!(key = ms_key()))
        ;
    return key;
}

/* ---------------------------------------------------------------- sound */

static union { unsigned char b[26]; unsigned w[13]; } sound;    /* Set Sound Registers' table */
static int time_left[4];
static unsigned char sound_on;

static void silence(void)
{
    int i;

    if (!sound_on)
        return;
    for (i = 0; i < 4; i++)
        ms_play(i + 1, 0, 0, 0);
}

void ms_play(int voice, unsigned hz, int volume, int frames)
{
    int v = voice - 1;

    if (v & ~3)
        return;
    if (!sound_on) {
        mindset(0x2401, 1, 0, 0, 0, 0);         /* built-in chip, mode 1: four sine voices */
        sound_on = 1;
    }
    if (hz > 4999)                              /* as high as this mode goes */
        hz = 4999;
    sound.w[1 + v] = (unsigned long)hz * 65536UL / 10000;
    sound.b[10 + v] = volume;
    mindset(0x2501, 0x0044 << v, 0, 0, (unsigned)sound.b, 0);
    time_left[v] = frames;
}

/* ---------------------------------------------------------------- time and chance */

void ms_frame(void)
{
    unsigned now = ms_frames;
    int i;

    while (now == ms_frames)
        ;
    for (i = 0; i < 4; i++)
        if (time_left[i] && --time_left[i] == 0)
            ms_play(i + 1, 0, 0, 0);
}

unsigned ms_random(unsigned below)
{
    static unsigned seed = 1;

    seed += ms_frames;                          /* the player's timing changes every game */
    if (!seed)
        seed = 1;
    seed = seed >> 1 ^ (seed & 1 ? 0xB400 : 0);
    return (unsigned long)seed * below >> 16;
}
