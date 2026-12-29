# Packed-Pixel ("Chunky") Graphics on the 1984 Mindset

[← Back to README](../README.md) · [Graphics Subsystem (VDP & GCP)](graphics-vdp-gcp.md)

The **1984 Mindset Personal Computer** uses a **linear packed-pixel (chunky) frame buffer** across all of its native graphics modes — storing all color bits of each pixel contiguously inside a single byte and 16-bit word, ordered **MSB-first (left-to-right)** across sequential memory addresses.

In 1984, when contemporaries such as the **IBM EGA** (late 1984), **Atari ST** (1985), and **Commodore Amiga 1000** (1985) adopted **planar (bitplane)** memory layouts to achieve 16+ colors, the Mindset's ex-Atari engineers deliberately chose **packed pixels** paired with a custom VLSI **Video Display Processor (VDP)** and **Graphics Co-Processor (GCP)** blitter. That decision shaped both the Mindset's programming model and its standout blitting performance.

---

## Packed-Pixel vs. Planar Memory Organization

In a **16-color (4 bits per pixel)** image, every pixel needs 4 bits (`b3 b2 b1 b0`) to select one of 16 palette entries:

- **Planar (Bitplane) layout** *(IBM EGA, Amiga, Atari ST)* splits those 4 bits across **four separate memory planes** (or interleaved plane words). Reading or writing a single pixel requires touching 4 different addresses (or switching hardware plane-mask registers), and blitting a 16-color sprite requires **4 separate blit passes** (plus a 5th mask plane for transparency).
- **Packed-Pixel (Chunky) layout** *(Mindset, IBM CGA, later VGA Mode 13h / modern GPUs)* keeps all 4 bits of a pixel **adjacent in the same byte**:

```
Planar (4 bitplanes, e.g. EGA / Amiga):
  Plane 0: [ P0.b0 | P1.b0 | P2.b0 | P3.b0 | ... ]   (1 bit of 8 pixels)
  Plane 1: [ P0.b1 | P1.b1 | P2.b1 | P3.b1 | ... ]   (separate address / bank)
  Plane 2: [ P0.b2 | P1.b2 | P2.b2 | P3.b2 | ... ]
  Plane 3: [ P0.b3 | P1.b3 | P2.b3 | P3.b3 | ... ]

Packed-Pixel / Chunky (Mindset Mode 2 — 320x200x16, 4 bpp):
  Byte 0:  [ P0 (bits 7..4) | P1 (bits 3..0) ]       (2 complete pixels per byte)
  Byte 1:  [ P2 (bits 7..4) | P3 (bits 3..0) ]       (next 2 complete pixels)
```

---

## Bit & Byte Layout in Mindset VRAM

### Byte Order & 16-Bit Word Endianness

The Mindset's Intel **80186** is a **little-endian** 16-bit CPU, whereas pixels flow **left-to-right** in memory:

- **Within each byte**, the **most significant bits (MSB)** hold the **leftmost** pixel and the **least significant bits (LSB)** hold the **rightmost** pixel.
- **Across consecutive bytes**, **even byte address `N`** holds the leftmost pixels and **odd byte address `N+1`** holds the pixels immediately to their right.
- **Inside the 16-bit VDP and GCP**, when a 16-bit word is fetched from VRAM (`vram_rdata[7:0]` = even/left byte, `vram_rdata[15:8]` = odd/right byte), the hardware **byte-swaps** it (`sw_word = {vram_rdata[7:0], vram_rdata[15:8]}`) so that **bit 15 of `sw_word` is always the leftmost pixel** and **bit 0 is the rightmost pixel** of the 16-bit word:

```
Memory (x86 Little-Endian):       Byte N (Even)          Byte N+1 (Odd)
                                  vram_rdata[7:0]        vram_rdata[15:8]

VDP / GCP Internal 16-bit Word:  [15 14 13 12 11 10 9 8 | 7  6  5  4  3  2  1  0]
                                  <----- Leftmost -----> <----- Rightmost ------>
```

> **Practical C / Assembly Note:** When defining sprite bitmaps as `unsigned char[]` arrays in C (as in `mindset-examples`), bytes are written naturally left-to-right! When passing a 16-bit fill word to `BLT COPY WORD` (`INT EFh / AH=09h`) or `FILL DEST BUFFER` (`AH=1Eh`), remember that the 80186 stores the low byte at the even address (leftmost pixels) and the high byte at the odd address (rightmost pixels) — for solid-color fills like `0x4444` (four color-4 pixels) both bytes are identical, whereas alternating patterns like `0x1234` appear on screen as byte `0x34` followed by `0x12` (pixels `3, 4, 1, 2`).

---

### Pixel Packing by Bit Depth

#### 1. 4 Bits Per Pixel — 16 Colors (`Mode 2: 320×200×16`)

- **2 pixels per byte** (4 pixels per 16-bit word), **160 bytes per scanline**, **32,000 bytes per frame** (single-buffered on M1001).
- Each 4-bit nibble directly indexes palette entries `0..15`.

```
sw_word bit:  15 14 13 12 | 11 10  9  8 |  7  6  5  4 |  3  2  1  0
              +-----------+-------------+-------------+-------------+
Pixel:        |  Pixel 0  |   Pixel 1   |   Pixel 2   |   Pixel 3   |
              +-----------+-------------+-------------+-------------+
Byte offset:  |<---- Byte N (even) ---->|<---- Byte N+1 (odd) ----->|
```

**Real example from `mindset-examples/mouse/cursor.h`** (12-pixel-wide, 4-bpp cursor, 6 bytes/row):
```c
/* Row 3 of mouse cursor: 0x21, 0x12, 0x00, 0x00, 0x00, 0x00 */
/* Byte 0 = 0x21 -> Pixel 0 = color 2 (outline), Pixel 1 = color 1 (fill) */
/* Byte 1 = 0x12 -> Pixel 2 = color 1 (fill),    Pixel 3 = color 2 (outline) */
/* Bytes 2..5 = 0x00 -> Pixels 4..11 = color 0 (transparent when visibility_mode = 1) */
```

#### 2. 2 Bits Per Pixel — 4 Colors (`Mode 1: 320×200`, `Mode 4: 640×200`, `Mode 5: 320×400i`, IBM `320×200`, Mindset II `640×400`)

- **4 pixels per byte** (8 pixels per 16-bit word).
- Scanline stride: **80 bytes** (`320`-wide modes) or **160 bytes** (`640`-wide modes).

```
sw_word bit:  15 14 | 13 12 | 11 10 |  9  8 |  7  6 |  5  4 |  3  2 |  1  0
              +-----+-------+-------+-------+-------+-------+-------+-------+
Pixel:        | P0  |  P1   |  P2   |  P3   |  P4   |  P5   |  P6   |  P7   |
              +-----+-------+-------+-------+-------+-------+-------+-------+
Byte offset:  |<------- Byte N (even) ----->|<------- Byte N+1 (odd) ------>|
```

- **VDP Hardware Palette Remapping**: In raw VDP hardware, 2-bpp pixel values `{0, 1, 2, 3}` index hardware palette slots `{0, 1, 4, 5}` in 320-wide modes (and IBM 320×200) or `{0, 4, 8, 12}` in `640×200×4` mode. The BIOS `SET PALETTE` routine handles this remapping automatically.

#### 3. 1 Bit Per Pixel — 2 Colors (`Mode 0: 320×200`, `Mode 3: 640×200`, `Mode 6: 640×400i`, IBM `640×200`)

- **8 pixels per byte** (16 pixels per 16-bit word).
- Scanline stride: **40 bytes** (`320`-wide) or **80 bytes** (`640`-wide).

```
sw_word bit:  15 14 13 12 11 10  9  8 |  7  6  5  4  3  2  1  0
              P0 P1 P2 P3 P4 P5 P6 P7 | P8 P9 10 11 12 13 14 15
              |<--- Byte N (even) --->|<--- Byte N+1 (odd) --->|
```

- **VDP Hardware Palette Remapping**: 1-bpp pixel values `{0, 1}` index hardware palette slots `{0, 1}` (`320×200×2`) or `{0, 4}` (`640`-wide 1-bpp modes).

#### 4. 8 Bits Per Pixel in GCP Hardware (`mode[12:11] = 3`)

Although the M1001 VDP outputs 1, 2, or 4 bpp, the **GCP hardware blitter** already includes a 2-bit pixel-depth field (`mode[12:11]`) supporting **1 bpp (`0`), 2 bpp (`1`), 4 bpp (`2`), and 8 bpp (`3`)** for hardware pixel-level transparency masking — reflecting a forward-looking chunky-pixel silicon design.

---

### Frame Buffer Address Calculation

- **Mindset Native Linear Modes (`0–6`)** (scanlines stored sequentially `0..199` or `0..399`):
  $$\text{byte offset}(x, y) = y \times \text{stride} + \left\lfloor \frac{x \times \text{bpp}}{8} \right\rfloor$$
  $$\text{bit shift from LSB} = 8 - \text{bpp} - \bigl((x \times \text{bpp}) \bmod 8\bigr)$$
  In double-buffered modes (`0`, `1`, `3`), Frame Buffer 2 begins at `+16,000` bytes (`0xBBE8:0000`, `dispctrl[14] = 1`). On a Mindset II it is at `0xB000:0000`.

- **IBM CGA Compatible Modes** (`dispctrl[13] = 1`, even/odd scanline banks):
  $$\text{byte offset}(x, y) = (y \bmod 2) \times \texttt{0x2000} + \left\lfloor \frac{y}{2} \right\rfloor \times 80 + \left\lfloor \frac{x \times \text{bpp}}{8} \right\rfloor$$

---

## How the VDP & GCP Exploit Packed Pixels

Packed pixels are not just a memory convention on the Mindset — both custom VLSI chips are architected around them:

1. **Single-Fetch VDP Scanout**: The VDP reads one sequential 16-bit word from dual-port VRAM (`0xB8000–0xBFFFF`), byte-swaps it, and extracts 4, 8, or 16 consecutive pixels directly through a multiplexer into the 16-entry palette RAM. No multi-plane gather buffers or interleaved bitplane DMA channels are needed.
2. **Single-Pass Hardware BitBLT**: To copy a 16-color sprite, the GCP reads each source word **once**, barrel-shifts it across word boundaries (`{prev_src, cur_src} >> shift_r`, with automatic preload when `dst_sft > src_sft`), applies the 16-bit source read mask (`rmask`) and 3-bit ROP (`COPY`, `AND`, `OR`, `XOR`, or inverted), masks the left/right edges (`swmask`/`ewmask`) and write mask (`wmask`), and writes the destination word **once**.
3. **Maskless Hardware Transparency (`mode[6] = 1`)**: Because every bit of a pixel sits side-by-side inside `src_shifted`, the GCP determines whether each pixel is transparent (`== 0`) in **pure combinational logic** with zero extra memory fetches:
   - **1 bpp**: each bit tests itself (`src_shifted[i]`)
   - **2 bpp**: 8 two-bit OR-reductions (`|src_shifted[15:14]`, …, `|src_shifted[1:0]`)
   - **4 bpp**: 4 four-bit OR-reductions (`|src_shifted[15:12]`, `|src_shifted[11:8]`, `|src_shifted[7:4]`, `|src_shifted[3:0]`)
   - **8 bpp**: 2 eight-bit OR-reductions (`|src_shifted[15:8]`, `|src_shifted[7:0]`)
   Any all-zero source pixel is masked out of the write enable (`eff_cmask = cmask & tmask_out`), so **sprites do not need a separate 1-bpp transparency mask bitmap** in RAM — saving both memory and blitter bus cycles.
4. **Single-Pass Collision Detection**: Because a pixel's complete color index is present in the destination word during the blit read-modify-write cycle, hardware collision detection (`SET COLLISION PATTERN`, `INT EFh / AH=12h`) can match exact color indices (with a per-bit don't-care mask) in a single pass.

---

## Why Mindset Added Packed-Pixel Graphics

Designing a 1984 personal computer around packed pixels instead of bitplanes was a deliberate engineering trade-off driven by five core goals:

### 1. Native IBM PC / CGA Compatibility
The Mindset was built to run existing **IBM PC MS-DOS software** alongside its own advanced graphics applications. IBM's **CGA** (`320×200×4` and `640×200×2`) was itself a **packed-pixel, MSB-first** display adapter mapped at `0xB8000`. By keeping VRAM at `0xB8000` and using the exact same MSB-first packed-pixel bit order, Mindset's VDP achieved hardware-level IBM CGA graphics compatibility by adding just a single address-interleave switch (`dispctrl[13]`, toggling the `0x2000` odd-line offset) — avoiding any CPU-side format translation.

### 2. Maximum Blitter Throughput on a 6 MHz 80186 Bus
A planar 16-color blitter (such as IBM EGA's software-assisted plane writes or the Amiga's 4-bitplane + 1-mask-plane BOB blits) must traverse memory **4 to 5 times** for every sprite or filled region. Because the Mindset's 16-color mode packed all 4 bits into one nibble and computed transparency directly from those 4 bits, the GCP moved complete 16-color objects in **a single memory pass** — crucial for achieving Mindset's headline claim of updating the screen up to **50× faster than an IBM CGA** while sharing a 6 MHz system bus.

### 3. Lower VRAM Cost, Pin Count, and VLSI Complexity (1984 Constraints)
In 1983–1984, custom VLSI gate budgets and DRAM costs were tight. A packed-pixel architecture allowed the Mindset M1001 to use a **single 32 KB, 16-bit-wide dual-port VRAM bank** (`16K × 16`) for all modes (2, 4, and 16 colors). By contrast, planar 16-color designs required either 4 parallel 8-bit DRAM banks with 32-bit internal latches (like IBM EGA) or complex multi-channel interleaved bitplane DMA (like the Amiga's Agnus/Denise chipset).

### 4. Simple, Fast Direct CPU Access for Graphics & Paint Applications
The *Mindset Software Developers Guide* explicitly permits applications to read and write the frame buffer directly (`0xB8000`) alongside BIOS/GCP calls. With packed pixels, plotting, flood-filling, dithering, and reading back a pixel's color require **one memory access** at a straightforward linear address — without EGA's slow I/O-port plane-selection dance (`0x3C4`/`0x3CE`) or chunky-to-planar conversion loops. This directly benefited flagship Mindset applications like **Time Arts Lumena**, **Mindset Designer**, **Caddraft**, and **PC Paintbrush**.

### 5. Clean Scaling Across Color Depths
With packed pixels, switching between 1 bpp, 2 bpp, and 4 bpp (and supporting 8 bpp in the GCP) required only changing a few multiplexer bits (`ppb_order`, `large_pixels`, and `mode[12:11]`). The same linear addressing model, the same 14-word blit packet format, and the same BIOS `INT EFh` primitives worked identically across every resolution and color depth.

### Architectural Trade-Offs
Packed pixels were not without compromises compared to bitplane systems:
- **Power-of-two bit depths only**: Packed pixels naturally support 1, 2, 4, and 8 bpp (2, 4, 16, 256 colors), whereas bitplane systems could easily offer intermediate depths like 3 bpp (8 colors) or 5 bpp (32 colors) to save RAM.
- **No independent hardware playfields**: Bitplane machines (like the Amiga) could split planes into two independently scrolling layers; Mindset handled layered scenes via fast double-buffered GCP blits (or external video genlock).
- **Sub-byte CPU masking**: Direct CPU pixel plots in 1/2/4-bpp modes still require masking bits within a byte (unlike 8-bpp 1-byte-per-pixel VGA Mode 13h), though the GCP hardware blitter's barrel shifter and edge masks eliminated this burden for sprites, lines, polygons, and text.

---

## Historical Context: Packed vs. Planar in the 1980s

| System | Year | 16-Color Memory Model | Hardware Blitter | Transparency Method |
| :--- | :---: | :--- | :---: | :--- |
| **IBM CGA** | 1981 | Packed-pixel (1 & 2 bpp, interleaved) | None | Software |
| **Mindset M1001** | **1984** | **Packed-pixel (1, 2, 4 bpp, linear)** | **Yes (GCP, single-pass)** | **Hardware zero-pixel detection (no mask plane)** |
| **IBM EGA** | 1984 | Planar (4 bitplanes) | None (latches/ALU only) | Software + plane masks |
| **Commodore Amiga 1000** | 1985 | Planar (1–6 bitplanes) | Yes (Agnus, per-plane) | Separate 1-bpp mask plane (4–5 passes) |
| **Atari ST** | 1985 | Interleaved planar (1, 2, 4 planes) | Optional (1987 BLiTTER) | Separate 1-bpp mask plane |
| **IBM VGA (Mode 13h)** | 1987 | Packed-pixel (8 bpp, linear) | None | Software |

In hindsight, the Mindset's **linear packed-pixel frame buffer + hardware BitBLT + zero-color transparency** anticipated the architecture that the entire PC and workstation graphics industry eventually converged on (VGA Mode 13h, SVGA linear frame buffers, and modern 2D/3D GPUs).

---

## See Also

- [Graphics Subsystem (VDP & GCP)](graphics-vdp-gcp.md) — Full VDP register map and 14-word GCP blit descriptor
- [Programming Guide (C & Assembly)](programming-guide.md) — Practical packed-pixel C examples (`colorbars`, `mouse`, `pacman-cutscene`)
- [Mindset II (`M1000II` / `M1500`)](mindset-ii.md) — How 128 KB VRAM expanded packed-pixel double buffering to `640×400×4`
