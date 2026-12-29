# Programming Guide (C & Assembly)

[← Back to README](../README.md)

Modern software development for the 1984 Mindset Personal Computer typically targets **16-bit real-mode MS-DOS** (`80186` ISA) using **OpenWatcom C** (`wcc` / `wcl`) together with the C BIOS bindings in [`thePublicer/mindset-c`](https://github.com/thePublicer/mindset-c) (forked from Thom Cherryhomes's `tschak909/mindset-c`) and the demo programs in [`tschak909/mindset-examples`](https://github.com/tschak909/mindset-examples).

---

## Toolchain & Libraries

### Recommended Compiler: OpenWatcom C (16-bit DOS)

- Target **16-bit DOS** with **80186 instructions enabled** (`-1` flag in OpenWatcom `wcc`), using a memory model with far pointers where needed (`__far`, `MK_FP`, `FP_SEG`, `FP_OFF` from `<i86.h>`).
- Turbo C 2.0 / Borland C++ and MASM / NASM / WASM also work cleanly because all Mindset ROM BIOS services follow standard x86 register-based software interrupt conventions (`INT EEh` and `INT EFh`).

### Without a Library: the C Starter Kit

The [C Starter Kit](c-starter-kit.md) is a small game library with an example game. It uses `ia16-elf-gcc` and needs no C library. The [C Cookbook](c-cookbook.md) has 16 short programs for it.

> **Assembly with Yasm or NASM:** `cpu 186` does not stop Yasm from turning a conditional jump to a distant label into a 386 instruction (`0F 8x`), which hangs an 80186. Jump around a plain `jmp` instead, and look for `0F8` in a listing (`-l`).

> **In assembly:** the [BIOS Cookbook](bios-cookbook.md) has 16 short, tested examples for drawing, text, sprites, movement, mouse, joystick, sound and more.

### `mindset-c` Libraries

| Library | Header | Coverage |
| :--- | :--- | :--- |
| **`libmindset_gfx`** | `libmindset_gfx.h` | Complete C wrappers for `INT EFh` (`0x00–0x26`) and display-related `INT EEh` (`0x02–0x07`) calls, plus parameter structs (`CopyWordParams`, `PolyPointParams`, `PolyLineParams`, `PolygonParams`, `Font`, `Text`) |
| **`libmindset_rs232`** | `libmindset_rs232.h` | C wrappers for `INT 14h` (`0x00`, `0x03`) and `INT EEh` (`0x28–0x31`) buffered RS-232-C & modem calls, plus bitfield unions (`ComPortStatus`, `ModemStatus`, `ComPortParams`, `CommCtrlFlags`, `IntEnableFlags`, `ModemEquipment`) |

---

## Essential Programming Patterns

### 1. Setting Graphics Mode & Dual Monitor/TV Palette

Every 16-bit palette word simultaneously defines an **RGBI Monitor color** (bits `15:12` = `IRGB`) and a **9-bit TV/Analog RGB color** (bits `8:6` = `B`, `5:3` = `G`, `2:0` = `R`, plus bit `9` = genlock key).

```c
#include <libmindset_gfx.h>
#include <conio.h>

/* Helper macro: IRGB monitor nibble (0..15) + 3-bit R, G, B (0..7) + genlock key (0..1) */
#define MINDSET_COLOR(irgb, r, g, b, key) \
    ((((unsigned short)(irgb) & 0x0F) << 12) | \
     (((unsigned short)(key)  & 0x01) <<  9) | \
     (((unsigned short)(b)    & 0x07) <<  6) | \
     (((unsigned short)(g)    & 0x07) <<  3) | \
     (((unsigned short)(r)    & 0x07)))

unsigned short palette[16] = {
    0x0000, /* 0: Black         */
    0x10C0, /* 1: Dark Blue     */
    0x2018, /* 2: Dark Green    */
    0x30D8, /* 3: Dark Cyan     */
    0x4003, /* 4: Dark Red      */
    0x50C3, /* 5: Dark Magenta  */
    0x601B, /* 6: Dark Yellow   */
    0x70DB, /* 7: Light Grey    */
    0x8049, /* 8: Dark Grey     */
    0x91C0, /* 9: Light Blue    */
    0xA038, /* 10: Light Green  */
    0xB1F8, /* 11: Light Cyan   */
    0xC007, /* 12: Light Red    */
    0xD1C7, /* 13: Light Magenta*/
    0xE03F, /* 14: Yellow       */
    0xF1FF  /* 15: White        */
};
```

### 2. Instant Hardware Rectangle Fills (`BLT COPY WORD`)

Batch multiple rectangles in a single `CopyWordParams` array so the GCP blitter draws all of them in one `INT EFh` call (`colorbars` pattern from `mindset-examples`):

```c
/* In 320x200x16 (4 bpp), one 16-bit word holds 4 pixels (e.g., 0x4444 = four color-4 pixels) */
CopyWordParams bars[2] = {
    /* pattern, x,  y, width, height */
    { 0x4444,   0,  0,   160,    100 },
    { 0xEEEE, 160,  0,   160,    100 }
};

void draw_demo(void) {
    mindset_gfx_set_mode(2);                   /* 320x200, 16 colors */
    mindset_gfx_set_palette(0, 16, 0, palette);
    mindset_gfx_blt_copy_word(0, 2, 0, 0, bars);
}
```

### 3. Drawing Sprites with the Blitter (`BLT COPY`, `INT EFh / AH=08h`)

The Mindset has no hardware sprites. A "sprite" is a picture that the graphics chip copies into the frame buffer, and your program must put the background back when it moves. [Sprites and the Mouse Pointer](sprites-and-pointer.md) shows how.

Source bitmaps must be **word-aligned** and have an **even byte stride** (`source_width` in bytes), though the blitted sub-rectangle `(x_src, y_src, width, height)` and destination `(x_dst, y_dst)` can be on **any pixel boundary**.

Each 20-byte `BLT COPY` parameter block contains 10 words:

| Word | Field | Notes |
| :---: | :--- | :--- |
| `0` | `FP_OFF(src)` | Source bitmap offset |
| `1` | `FP_SEG(src)` | Source bitmap segment |
| `2` | `src_stride` | Source width in **bytes** (must be even; e.g., `8` for a 16-pixel-wide 4-bpp sprite) |
| `3` | `x_src` | Source X offset in pixels |
| `4` | `y_src` | Source Y offset in pixels |
| `5` | `x_dst` | Destination X offset relative to `X-ORIGIN` |
| `6` | `y_dst` | Destination Y offset relative to `Y-ORIGIN` |
| `7` | `width` | Blit width in pixels |
| `8` | `height` | Blit height in pixels |
| `9` | `src_mask` | 16-bit mask ANDed with source data (`0xFFFF` = unmodified) |

- Call `mindset_gfx_set_transfer_mode(1, 0)` for **transparent COPY** (source pixels whose bits are all `0` leave the background untouched).
- Batch erase + redraw operations into a single `BLT COPY` array (see `mindset-examples/pacman-cutscene` and `mindset-examples/mouse`).

### 4. Synchronizing Animation with the Display Interrupt (VBlank)

The Mindset BIOS calls your Display Interrupt handler (registered with `INT EFh / AH=0Fh`) via a **`FAR CALL`**, **not** an interrupt vector. Therefore:

1. **Save & restore all modified registers** (on the 80186, `PUSHA` / `POPA` saves all eight 16-bit general registers cleanly; also save/restore `DS` if your handler accesses globals in a small/medium-data model).
2. **Return with `RETF`** — **never `IRET`** (so standard C `__interrupt` functions cannot be used directly without care!).
3. **Disable the handler (`0:0`) before exiting to DOS**, or the next frame's VBlank will jump into freed memory and crash the machine!

```c
#include <i86.h>
#include <libmindset_gfx.h>

volatile unsigned short frame_cnt = 0;
volatile unsigned char  frame_done = 0;

/* NOTE: Use 16-bit pusha/popa on real 80186 (not 32-bit pushad) */
void __far vblank_handler(void) {
    /* Preserve registers & set DS to program data segment if needed */
    frame_cnt++;
    frame_done = 1;
}
/* In OpenWatcom, verify the generated prologue/epilogue preserves all
 * registers and ends with RETF, or write the tiny ISR stub in assembly:
 *
 *   _vblank_isr PROC FAR
 *       pusha
 *       push ds
 *       mov  ax, seg _frame_cnt
 *       mov  ds, ax
 *       inc  word ptr _frame_cnt
 *       mov  byte ptr _frame_done, 1
 *       pop  ds
 *       popa
 *       retf
 *   _vblank_isr ENDP
 */

/* Always unregister before returning to DOS! */
/* mindset_gfx_set_display_int_address(0); */
```

> **Graphics modes only:** BIOS 1.07 never calls this handler in character modes (BIOS 2.10 does), so a DOS program waiting on it from the text screen hangs. For a 60 Hz tick in any mode, hook the late VBLANK vector (`INT 0Dh`) with DOS `AH=35h`/`25h`, count, and jump to the old handler ([`tools/mindset.py`](../tools/mindset.py) does this).

> **Timing Tip:** By default, the Display Interrupt fires on scanline `199` (early VBlank), giving ~1 ms before Late VBlank (`INT1`), which is when the BIOS commits `SET PALETTE` and `SWITCH ACTIVE BUFFER` updates flicker-free.

### 5. Polling Mouse & Joystick (`INT EEh / AH=1Fh`)

```c
#include <i86.h>

void poll_mouse_a(short *dx, short *dy, unsigned char *buttons) {
    union REGS r;
    r.h.ah = 0x1F;
    int86(0xEE, &r, &r);
    *dx = (short)r.w.bx;          /* Relative X delta since last call */
    *dy = (short)r.w.cx;          /* Relative Y delta since last call */
    *buttons = (~r.h.al) & 0x3F;  /* Active-low -> active-high: bits 4,5 = B1,B2 */
}
```

### 6. Double Buffering (Modes 0, 1, and 3)

In double-buffered modes (`320×200×2`, `320×200×4`, `640×200×2`):
1. Call `INT EFh / AH=0Eh` (`GET BUFFER INFO`) to obtain Frame Buffer 1 (`BX:0000`) and Frame Buffer 2 (`DX:0000`).
2. Point the GCP at the **hidden** buffer via `INT EFh / AH=04h` (`SET DESTINATION BUFFER`).
3. Render the next frame with `BLT COPY` / `BLT POLYGON` / `BLT STRING`, then wait for completion (`GCP WAIT`, `AH=18h`).
4. Call `INT EFh / AH=11h` (`SWITCH ACTIVE BUFFER`) and wait for VBlank so the swap occurs cleanly during vertical flyback.
5. Swap your hidden-buffer target pointer and repeat.

---

## Reference Catalog: `tschak909/mindset-examples`

| Example Directory | Techniques Demonstrated |
| :--- | :--- |
| `colorbars/` | Mode 2 (`320×200×16`), 16-entry dual RGBI/9-bit palette, batched `BLT COPY WORD` |
| `boxes/` | Hardware rectangle drawing & clipping |
| `copy/` | `BLT COPY` bitmap transfer (`pacman.h` sprite data) |
| `destbuff/` | Off-screen destination buffers (`SET DESTINATION BUFFER`) & buffer-to-screen blitting |
| `fbdump/` | Reading / inspecting Mindset frame buffer memory |
| `font/` | Custom user-defined font descriptor (`SET FONT POINTER` + `BLT STRING`) |
| `sysfont/` | Querying & using built-in ROM character bitmaps (`GET CHAR BITMAP ADDRESS`) |
| `mouse/` | `INT EEh / AH=1Fh` mouse delta polling + software cursor erase/plot via `BLT COPY` |
| `pacman-cutscene/` | 60 Hz VBlank-synchronized multi-sprite BOB animation (`vblank_handler` + batched `BLT COPY`) |
| `polygon/` | Filled polygons with even/odd color dithering (`BLT POLYGON`) |
| `polyline/` | Chained & paired vector lines (`BLT POLYLINE`) |
| `vbi/` | Minimal Display Interrupt (`INT EFh / AH=0Fh`) palette-cycling demo |

---

## Common Pitfalls & Best Practices

- **Always clear user ISR vectors before exiting** (`Display Int`, `Collision/Clip/Done`, `RTC Alarm`, `Module Int`), otherwise DOS will crash on the next interrupt.
- **Keep `N ≤ 16` parameter blocks per BLT call** if you plan to inspect per-object collision/clip bitmasks via `GCP WAIT` (`AH=18h`), which returns 16-bit masks.
- **Avoid `INT 09h` hooks**: They work, but joystick and mouse packets arrive there as well as keys. Use `INT 16h` (or DOS input) for keyboard and `INT EEh / AH=1Fh` for joystick/mouse.
- **Do not combine both controller ports**: a port with a mouse at rest reports all four directions as pressed. Read directions from one port, and ignore them when all four are on.
- **Reentrant GCP in ISRs**: If a Display Interrupt handler calls GCP blitter functions while the main thread also blits, wrap the ISR's blitter calls with `SAVE GCP` (`AH=1Ch`) and `RESTORE GCP` (`AH=1Dh`) using a stack buffer.
- **Non-square pixel aspect ratio**: In `320×200` mode, circles require a `Y_RADIUS : X_RADIUS` ratio of **`5 : 6`** (`4/3 × 200/320 = 5/6`).
- **Verify `libmindset_gfx.c` pointer out-params**: Note that in older versions of `mindset-c`, `mindset_gfx_get_buffer_info` and `mindset_get_destination_buffer` take `void __far *` by value rather than `void __far **` — if you need the returned buffer segment pointers in C, pass pointer-to-far-pointer or call `int86` / `int86x` directly (`INT EFh / AH=0Eh` returns FB1 segment in `BX`, FB2 segment in `DX`, size in `CX`).

---

## See Also

- [Memory and Port Map](memory-and-ports.md)
- [Developer Workflow](developer-workflow.md): building, debugging and testing with the tools here
- [Your First Game](first-game.md), [Your Second Game](second-game.md) and [Your Third Game](third-game.md): step-by-step tutorials
- [Graphics Speed Guide](graphics-speed.md): how long each graphics call takes
- [Processor Speed Guide](processor-speed.md): how long each instruction takes
- [Graphics Subsystem (VDP & GCP)](graphics-vdp-gcp.md)
- [Sound Subsystem (CSP & Stereo)](sound-processor.md)
- [ROM BIOS Reference](bios-reference.md)
