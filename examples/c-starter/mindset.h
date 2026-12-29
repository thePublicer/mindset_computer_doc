/* A small library for Mindset games in C. See docs/c-starter-kit.md */
#ifndef MINDSET_H
#define MINDSET_H

/* ---- Screen. Mode 2 is 320x200 with 16 colors; docs/graphics-packed-pixel.md has the rest. */

void ms_screen(int mode);               /* set a graphics mode and clear the screen */
void ms_end(void);                      /* silence, and back to text; also done when main ends */
void ms_frame(void);                    /* wait for the next frame (60 per second) */
extern volatile unsigned ms_frames;     /* counts them */

/* One color works twice: irgb (0-15) for an RGB monitor; r, g, b (0-7) for a TV. */
#define MS_COLOR(irgb, r, g, b) ((unsigned)(irgb) << 12 | (b) << 6 | (g) << 3 | (r))
void ms_palette(const unsigned *colors, int first, int count);  /* color 0 is the border too */

extern const unsigned ms_colors[16];     /* 16 good colors: ms_palette(ms_colors, 0, 16) */

void ms_clear(int color);
void ms_box(int x, int y, int width, int height, int color);
void ms_text(int column, int row, const char *text);            /* in color 15 or the highest */
void ms_number(int column, int row, unsigned number, int digits);

/* ---- Sprites. The graphics chip draws them; pixels of color 0 are see-through.
   makeimage.py makes the pixels from a PNG file. They must be word-aligned: use MS_PIXELS. */

#define MS_PIXELS static const __attribute__((aligned(2))) unsigned char

typedef struct {
    const void *pixels;
    unsigned segment;                   /* ms_sprites fills this in */
    unsigned stride;                    /* bytes per row, even */
    int from_x, from_y;                 /* where in the picture to start */
    int x, y;                           /* where on the screen */
    int width, height;
    unsigned mask;                      /* 0xFFFF */
} ms_sprite;                            /* the BIOS's own BLT Copy block */

#define MS_SPRITE(pixels, stride, x, y, width, height) \
    { pixels, 0, stride, 0, 0, x, y, width, height, 0xFFFF }
void ms_sprites(ms_sprite *list, int count);    /* draw them in this order */

/* ---- Input */

enum { MS_UP = 1, MS_DOWN = 2, MS_LEFT = 4, MS_RIGHT = 8, MS_BUTTON1 = 16, MS_BUTTON2 = 32 };
int ms_joystick(void);                  /* these bits added up; 0 without a joystick */

enum { MS_KEY_ESC = 27, MS_KEY_UP = 0x148, MS_KEY_DOWN = 0x150,
       MS_KEY_LEFT = 0x14B, MS_KEY_RIGHT = 0x14D };
int ms_key(void);                       /* next key: ASCII, 256 + scan code, or 0 for none */

int ms_wait_key(void);                  /* the same, but waits for one */

/* ---- Sound: four voices, 1 to 4 */

void ms_play(int voice, unsigned hz, int volume, int frames);   /* ms_frame ends the note */

/* ---- Other */

unsigned ms_random(unsigned below);     /* 0 to below - 1 */

/* ---- Any other BIOS call. docs/bios-reference.md lists them. */

typedef struct { unsigned ax, bx, cx, dx, si, di, es; } ms_regs;
void ms_bios(int number, ms_regs *r);   /* 0xEF graphics, 0xEE general. The answers are in r. */
unsigned ms_segment(void);              /* for es, when bx or si holds the address of your data */
void ms_wait_chip(void);                /* until the graphics chip has finished drawing */

#endif
