# Graphics Subsystem (VDP & GCP)

[← Back to README](../README.md)

The Mindset's defining feature is its dual-chip custom VLSI graphics engine:

1. **Video Display Processor (VDP)** (`I/O 0x8320–0x8323`): Reads the 32 KB dual-ported VRAM (`0xB8000–0xBFFFF`), translates packed 1/2/4-bpp pixels through a 16-entry palette, generates NTSC composite / RGB video timing, supports external video genlock, and fires vertical blank (`INT1`) and programmable scanline (`INT2`) interrupts.
2. **Graphics Co-Processor (GCP)** (`I/O 0x8300–0x8301`): A bus-master hardware **BitBLT (bit-block transfer)** engine that executes 14-word blit descriptors anywhere in the 1 MB address space — supporting pattern fills, fast word copies, barrel-shifted arbitrary pixel alignment, 8 logical raster operations (ROPs), read/write bitmasks, and pixel-level transparency.

> **Software vs. Hardware Access:** Mindset's *Software Developers Guide* strongly recommends accessing graphics via **`INT EFh`** and **`INT EEh`** ROM BIOS entry points (with direct frame buffer access permitted for pixel manipulation). Both the low-level hardware registers and the BIOS abstractions are documented below.

---

## Native & IBM Display Modes

### Mindset Native Graphics Modes (`INT EFh`, `AH = 00h`)

All native Mindset modes store scanlines **linearly** from top (row `0`) to bottom (row `199` or `399`). Pixel `(0, 0)` is at the upper-left corner, packed **MSB-first** within each byte/word (leftmost pixel in the most significant bits).

| Mode (`AL`) | Resolution | Bits/Pixel | Colors | Bytes / Scanline | Frame Size | Buffering | Interlaced |
| :---: | :---: | :---: | :---: | :---: | :---: | :--- | :---: |
| **`0`** | `320 × 200` | 1 bpp | 2 | 40 B | 8,000 B | Single or Double | No |
| **`1`** | `320 × 200` | 2 bpp | 4 | 80 B | 16,000 B | Single or Double | No |
| **`2`** | `320 × 200` | 4 bpp | 16 | 160 B | 32,000 B | Single only | No |
| **`3`** | `640 × 200` | 1 bpp | 2 | 80 B | 16,000 B | Single or Double | No |
| **`4`** | `640 × 200` | 2 bpp | 4 | 160 B | 32,000 B | Single only | No |
| **`5`** | `320 × 400` | 2 bpp | 4 | 80 B | 32,000 B | Single only | Yes |
| **`6`** | `640 × 400` | 1 bpp | 2 | 80 B | 32,000 B | Single only | Yes |

> **Double Buffering:** In modes `0`, `1`, and `3`, each frame buffer uses ≤ 16,000 bytes, so the 32 KB VRAM (`0xB8000–0xBFFFF`) splits into **Frame Buffer 1** (`0xB800:0000`, offset `0`) and **Frame Buffer 2** (`+16,000` bytes / `+8,000` words, segment `0xBBE8:0000`). On a Mindset II, BIOS 2.10 puts the second one at `0xB000:0000`, so do not use a fixed address. Use `INT EFh / AH=0Eh` (`GET BUFFER INFO`) to query exact buffer segments and `INT EFh / AH=11h` (`SWITCH ACTIVE BUFFER`) to flip cleanly at late VBlank.

> **Mindset II (`M1500`) Note:** With 128 KB VRAM, Mindset II adds a primary `640 × 400` 4-color **double-buffered** mode. It has no mode number: [a program puts it together](#640400-with-4-colors-on-the-mindset-ii).

### 640×400 with 4 Colors on the Mindset II

There is no single BIOS call for this mode. A program shows two pictures of 640×200 in turn, one with the even lines and one with the odd lines:

1. Set mode 4 with `INT EFh`, `AX=0004h`, and then the palette.
2. Give the BIOS a routine to call in each frame: `INT EFh`, `AH=0Fh`, `ES:BX` = its address.
3. Turn on interlacing with `INT EEh`, `AX=0604h`.

The routine gets a status word in `AX`. Bit 8 says which lines come next:

```asm
frame:  push    ax
        test    ax,100h
        mov     ax,4210h        ; bit 8 is 0: show the odd lines next
        jz      .show
        inc     ax              ; 4211h: show the even lines
.show:  int     0EEh
        pop     ax
        retf
```

| Lines | Segment | Offset of line `y` |
| :--- | :--- | :--- |
| Even: 0, 2, 4 … 398 | `B800h` | `y / 2 × 160` |
| Odd: 1, 3, 5 … 399 | `A800h` | `(y - 1) / 2 × 160` |

- **Before you leave:** take the routine away with `AH=0Fh` and `ES:BX` = `0:0`, and call `INT EEh` with `AX=0600h`. Then set the next mode.
- **The graphics chip** draws into one half at a time. Choose it with `INT EFh`, `AH=04h`: `CX=160`, `DX=200`, `ES:BX` = `B800h:0` or `A800h:0`.
- **Is it a Mindset II?** Call `INT EEh` with `AX=4000h`. BIOS 2.10 answers `0A02h`, and BIOS 1.07 leaves `AX` alone.
- **How it works:** `INT EEh`, `AH=42h` makes the BIOS write 0 or 1 to port `8200h` in its next display interrupt. With 1 the display reads from `B0000h` to `BFFFFh`, as usual. With 0 it reads 64 KB lower.
- `B000h` and `A000h` are free, 32 KB each. They should do for a second picture. We did not try that.
- Mode 2 with the same routine gives 320×400 with 16 colors. PC Paintbrush has a driver for it. We did not run it.

We found this in PC Paintbrush II for the Mindset and in the code of BIOS 2.10. Our [GEM driver](../tools/guides/pc-programs.md#screen-driver-for-gem) uses it too, and is a complete example. In Mindset_Rust 0.1.7, PC Paintbrush and GEM both show all 400 lines. Older versions do not know port `8200h` and always show the even lines. **Nobody has checked it on a real Mindset II.** [A schematic changed by hand](mindset-ii.md#a-schematic-changed-by-hand) shows the same choice between the two halves, but with another output instead of port `8200h`.

### IBM PC Compatible Modes (`INT 10h`)

- **Character Modes** (40×25 and 80×25): Emulated by the BIOS using a character+attribute buffer rendered into the frame buffer during early VBlank. Because Mindset character modes use 2 colors (black/white, redefinable via `SET PALETTE`), reverse video and blink are supported while 16-color/intensity attributes are collapsed; page counts are half of IBM CGA (4 pages in 40-col, 2 pages in 80-col).
- **IBM APA Graphics Modes**: `320×200×4` and `640×200×2` with hardware **IBM `0x2000`-byte even/odd scanline interleaving** (`dispctrl[13] = 1`): even scanlines (`0, 2, 4, …`) at `+0x0000`, odd scanlines (`1, 3, 5, …`) at `+0x2000`.

---

## Color Palette Format

The Mindset maintains a **16-entry palette** (indices `0–15`) plus a **Border Color Index** (`0–15`). Each palette entry is passed to `INT EFh / AH=0Ah` (`SET PALETTE`) as a **16-bit word** that encodes **both** TTL RGBI Monitor colors and 9-bit TV/Analog RGB colors simultaneously:

```
Bit:   15   14   13   12   11   10    9    8    7    6    5    4    3    2    1    0
      +----+----+----+----+----+----+----+----+----+----+----+----+----+----+----+----+
      | MI | MR | MG | MB |  U |  U |  K | B2 | B1 | B0 | G2 | G1 | G0 | R2 | R1 | R0 |
      +----+----+----+----+----+----+----+----+----+----+----+----+----+----+----+----+
      |<-- TTL Monitor -->| Unused  |Key |<--- Blue --->|<--- Green -->|<--- Red ---->|
                                         |<--------- 9-bit TV / Analog RGB ---------->|
```

| Bit(s) | Field | Description |
| :---: | :---: | :--- |
| `15` | `MI` | TTL Monitor **Intensity** (0 = normal, 1 = bright) |
| `14` | `MR` | TTL Monitor **Red** |
| `13` | `MG` | TTL Monitor **Green** |
| `12` | `MB` | TTL Monitor **Blue** |
| `11:10` | `U` | Unused (set to 0) |
| `9` | `K` | **Genlock Key Bit**: when genlock is enabled, `K = 1` displays the Mindset color opaque; `K = 0` makes pixels with this palette index **transparent**, letting external video show through |
| `8:6` | `B[2:0]` | TV / Analog RGB **Blue** intensity (`0–7`, 3 bits) |
| `5:3` | `G[2:0]` | TV / Analog RGB **Green** intensity (`0–7`, 3 bits) |
| `2:0` | `R[2:0]` | TV / Analog RGB **Red** intensity (`0–7`, 3 bits) |

- **512-Color Expansion**: Each 3-bit channel `c` (`0..7`) expands linearly to 8-bit RGB via `{c, c, c[2:1]}` (`0x00, 0x24, 0x49, 0x6D, 0x92, 0xB6, 0xDB, 0xFF`).
- **Low-Color Palette Slot Mapping (VDP Hardware)**:
  When writing directly to VDP registers (bypassing BIOS), note how sub-4bpp modes map pixel values to hardware palette indices:
  - **4 bpp** (`320×200×16`): direct `0..15`
  - **2 bpp (`320×200×4`, `320×400×4`, IBM `320×200×4`)**: pixel `{0, 1, 2, 3}` → hardware palette indices **`{0, 1, 4, 5}`**
  - **2 bpp (`640×200×4`)**: pixel `{0, 1, 2, 3}` → hardware palette indices **`{0, 4, 8, 12}`**
  - **1 bpp (`320×200×2`)**: pixel `{0, 1}` → hardware palette indices **`{0, 1}`**
  - **1 bpp (`640×200×2`, `640×400×2`, IBM `640×200×2`)**: pixel `{0, 1}` → hardware palette indices **`{0, 4}`**
  *(The ROM BIOS `SET PALETTE` routine transparently remaps logical colors `0..N-1` into the appropriate hardware slots for the active mode.)*

---

## Video Display Processor (VDP) Hardware Registers

The VDP exposes two 16-bit I/O ports: **`0x8322`** (`dispctrl`) and **`0x8320`** (`dispreg`).

### `0x8322` — Display Control Register (`dispctrl`, 16-bit R/W)

| Bit(s) | Field | Description |
| :---: | :--- | :--- |
| `14` | `bank_sel` | Frame buffer bank select: `0` = Bank 0 (`+0`), `1` = Bank 1 (`+16,000` bytes / `+8,000` words) |
| `13` | `ibm_mode` | `1` = IBM CGA `0x2000`-interleaved scanline addressing; `0` = linear Mindset addressing |
| `11` | `interleave` | `1` = 400-line interlaced mode; `0` = 200-line non-interlaced mode |
| `10:9` | `ppb_order` | Pixels-per-byte density (`0` = densest bpp for width, `1` = half bpp, `2` = quarter bpp) |
| `8` | `large_pixels` | `1` = 320-pixel wide (double-wide pixels); `0` = 640-pixel wide |
| `6:4` | `rreg` | Selects which internal VDP register is read from `0x8320` |
| `2:0` | `wreg` | Selects which internal VDP register is written via `0x8320` |

### `0x8320` — Multiplexed Display Register (`dispreg`, 16-bit R/W)

#### Write Operations (selected by `dispctrl[2:0] = wreg`)

| `wreg` | Function | Data Format |
| :---: | :--- | :--- |
| **`0`** | **Screen Position** | `data[15:12]` = Y offset nibble (`0–15`, top to bottom within border); `data[11:8]` = X offset nibble (`0–15`, left to right within border) |
| **`1`** | **Border / Palette Index** | `data[11:8]` = 4-bit palette index (`0–15`). Sets both the border color and the starting index for subsequent `wreg=4` palette writes |
| **`2`** | **Interrupt Scanline / Readback Position** | `data[7:0]` = `199 - target_scanline` (so `0` triggers at bottom scanline `199`, early VBlank); `data[15:8]` = `159 - (x / (2 or 4))` used to compute VRAM readback byte address `intaddr` for `rreg=1` |
| **`4`** | **Palette RAM Write (auto-increment)** | Byte-swapped 10-bit entry `{data[1:0], data[15:8]}` writes `palette[borderidx]` (`[8:0]` RGB) and `pal_genlock[borderidx]` (`[9]` key bit), then increments `borderidx` modulo 16 |
| **`5`** | **Genlock Control** | External video synchronization, genlock enable, interlaced sync, fixed-phase control |

#### Read Operations (selected by `dispctrl[6:4] = rreg`)

| `rreg` | Function | Returned Value |
| :---: | :--- | :--- |
| **`1`** | **VRAM Readback** | Reads VRAM word at `intaddr` (latched by `wreg=2`), shifts left by 4 and byte-swaps (used by BIOS diagnostics / VDP test) |
| **`5`** | **VDP Status / Field Ready** | Returns `0x0080` when field / palette upload is ready |

### Raster Timing & Video Interrupts

- **Frame Rate**: `59.940 Hz` NTSC, with `15.734 kHz` for the lines in all modes (the composite output shares the sync, see [What the signal is](modern-screens-and-drives.md#what-the-signal-is)). Emulators often draw 525 lines per frame instead, at `31.4685 kHz`; active frame period `~16.7 ms`, vertical blanking period `~4 ms`.
- **Display Interrupt (`INT2`, Vector `0x0E`)**: Fires when raster reaches the scanline configured via `wreg=2` (BIOS `INT EEh / AH=07h`, default scanline `199` = early VBlank). Calls the user's handler registered with `INT EFh / AH=0Fh` via **`FAR CALL`** (must end with **`RETF`**, not `IRET`). Approximately `1 ms` elapses between line 199 (early VBlank) and late VBlank.
- **Late VBLANK Interrupt (`INT1`, Vector `0x0D`)**: Fires at the start of vertical flyback (~100 µs pulse). The BIOS uses this interrupt to commit pending palette changes and perform double-buffer switches flicker-free.

---

## Graphics Co-Processor (GCP) Hardware Blitter

The GCP is a bus-master BitBLT engine triggered by any **16-bit write to I/O port `0x8300`**.

### Hardware Mailbox (`0xBFD74–0xBFD7B`)

Before triggering `0x8300`, the BIOS (or bare-metal code) places a mailbox header in the top reserved area of VRAM (note: words are stored **big-endian / byte-swapped** relative to x86 little-endian):

| Physical Address | Size | Field (Big-Endian) | Description |
| :--- | :---: | :--- | :--- |
| `0xBFD74` | 16-bit | `status` | Completion status word; GCP reads and writes back `status \| 0x0700` when done |
| `0xBFD76` | 16-bit | `global_mode` | Operation selector (`0x0005` or `0x0101` executes a 14-word blit packet) |
| `0xBFD78` | 16-bit | `packet_adr` | 16-bit offset of the 14-word blit descriptor packet |
| `0xBFD7A` | 16-bit | `packet_seg` | 16-bit segment of the 14-word blit descriptor packet (`phys = (packet_seg << 4) + packet_adr`) |

### 14-Word Hardware Blit Descriptor Packet

Each word in the packet at `packet_seg:packet_adr` is fetched **byte-swapped** (`{lo, hi}`):

| Word Index | Offset | Field | Description |
| :---: | :---: | :--- | :--- |
| `0` | `+0x00` | `mode` | Blit mode flags, ROP selector, transparency, and pixel depth (see bit table below) |
| `1` | `+0x02` | `src_adr` | Source starting offset (16-bit) |
| `2` | `+0x04` | `src_sft` | Source bit shift / starting bit position within word (`0–15`) |
| `3` | `+0x06` | `dst_adr` | Destination starting offset (16-bit) |
| `4` | `+0x08` | `dst_sft` | Destination bit shift / starting bit position within word (`0–15`) |
| `5` | `+0x0A` | `width` | Blit width in **bits** (or bytes×2 for pattern fill) |
| `6` | `+0x0C` | `height` | Blit height in scanlines |
| `7` | `+0x0E` | `sy` | Source row stride in bytes (added to `src_adr` each scanline) |
| `8` | `+0x10` | `dy` | Destination row stride in bytes (added to `dst_adr` each scanline) |
| `9` | `+0x12` | `rmask` | 16-bit **Read / Source Mask** (ANDed with shifted source word before ROP) |
| `10` | `+0x14` | `src_seg` | Source buffer segment (`phys = (src_seg << 4) + src_cadr`) |
| `11` | `+0x16` | `dst_seg` | Destination buffer segment (`phys = (dst_seg << 4) + dst_cadr`) |
| `12` | `+0x18` | `wmask` | 16-bit **Write Mask** (rotated by `15 - dst_sft[3:0]`; `1` = allow destination bit write) |
| `13` | `+0x1A` | `kmask` | Collision / key mask |

### Blit `mode` Word Bit Definitions

| Bit(s) | Function | Details |
| :---: | :--- | :--- |
| `15` | **Keep Settings?** | Set by the BIOS while it writes text, for every packet that differs from the one before only in addresses, source shift and depth. No document explains it, and no emulator uses it. [What we know](accuracy-test.md#6-undocumented-the-graphics-chip) |
| `14` | **Fast Word Copy** | `1` = Word-aligned raw copy without shifting, ROP, or transparency (used for fast double-buffer blits) |
| `12:11` | **Pixel Depth (for Transparency)** | `0` = 1 bpp, `1` = 2 bpp, `2` = 4 bpp, `3` = 8 bpp |
| `9` | **Pattern Fill** | `1` = Reads 1 raw word from `src_seg:src_adr` and writes it `width / 2` times sequentially to `dst_seg:dst_adr` (used by `FILL DEST BUFFER`) |
| `8` | **Source Increment** | `1` = Advance `src_cadr` across words & rows; `0` = Fixed source word (used by `BLT COPY WORD` rectangle fill) |
| `6` | **Transparent Mode** | `1` = Do not modify destination pixels where the source pixel (before ROP/NOT) has all bits equal to `0` |
| `4:2` | **Logical Operation (ROP)** | 3-bit raster operation combining shifted/masked source (`S`) and destination (`D`): |

#### GCP Raster Operations (`mode[4:2]`)

| Value | Operation | Formula |
| :---: | :--- | :--- |
| `0` | **COPY** (Replace) | `S` |
| `1` | **AND** | `S & D` |
| `2` | **OR** | `S \| D` |
| `3` | **XOR** | `S ^ D` |
| `4` | **NOT COPY** | `~S` |
| `5` | **NOT AND** | `(~S) & D` |
| `6` | **NOT OR** | `(~S) \| D` |
| `7` | **NOT XOR** | `(~S) ^ D` |

### Barrel Shifter & Edge Masking

For General Bit-Shifted ROP Blits (`mode[14]=0`, `mode[9]=0`):
- When `dst_sft > src_sft`, the GCP performs a **preload read** of the initial source word into `prev_src` before the scanline loop so bits crossing word boundaries shift seamlessly across `{prev_src, cur_src} >> ((src_sft - dst_sft) & 0xF)`.
- Left-edge (`swmask`), interior (`mwmask`), and right-edge (`ewmask`) masks preserve pixels outside the exact bit boundaries of the target rectangle, intersected with the rotated `wmask` and (when `mode[6]=1`) the per-pixel transparency mask.
- **Unaligned Bus Accesses**: Both source and destination word accesses transparently split into two byte cycles when an address is odd.

---

## BIOS High-Level Graphics Primitives (`INT EFh`)

On top of the raw GCP blitter, the 32 KB BIOS ROM provides hardware-accelerated primitives:
- **Rectangle Blits & Fills**: `BLT COPY` (`08h`), `BLT COPY WORD` (`09h`), `FILL DEST BUFFER` (`1Eh`) — supporting batched parameter arrays (up to 16 groups for `GCP WAIT` polling) or linked-list parameter blocks (`SET PARAM BLOCK MODE`, `22h`).
- **Vector & Shape Primitives**: `BLT POLYPOINT` (`0Ch`), `BLT POLYLINE` (`0Dh` — chained or paired, fast horizontal/vertical spans), `BLT POLYGON` (`19h` — scanline filled with 2-color even/odd `X+Y` dithering), `BLT FILLED ELLIPSES` (`1Ah` — ellipses & pie sectors with dithering), `BLT HOLLOW ELLIPSES` (`1Bh` — outlines & arcs).
- **Custom Fonts**: `SET FONT POINTER` (`1Fh`) + `BLT STRING` (`21h`) supporting fixed-width or proportional fonts in 4 orientations (L→R, R→L, T→B, B→T).
- **Collision & Clip Detection**: Hardware/BIOS clipping rectangle (`14h`), destination pixel collision pattern + don't-care mask (`12h`), and either polling (`GCP WAIT`, `18h`) or interrupt callback (`16h`).
- **Reentrant Interrupt Safety**: `SAVE GCP` (`1Ch`) and `RESTORE GCP` (`1Dh`) allow an ISR (like a Display Interrupt handler) to save and restore GCP state on the stack.

### Font Descriptor

`SET FONT POINTER` (`INT EFh / AH=1Fh`) takes `ES:BX` → this block. [`tools/makefont.py`](../tools/makefont.py) builds it from a picture.

| Offset | Size | Field |
| :---: | :---: | :--- |
| `0` | byte | Type: `0` fixed, `1` proportional |
| `1` | signed byte | Extra pixels between characters |
| `2` | word | Character width in pixels (unused if proportional) |
| `4` | word | Character height in pixels, which is also the bitmap's height |
| `6` | word | Bitmap row width in bytes (must be even) |
| `8` | far pointer | Bitmap address (must be word-aligned) |
| `12` | byte | First character code |
| `13` | byte | Last character code |
| `14` | 4 bytes per character | Proportional only: **word** pixel offset into the bitmap (`0xFFFF` = no picture), then width and height as signed bytes |

All the characters sit side by side in one bitmap, at the screen's bits per pixel, with every bit of an ink pixel set: the color in `DL` is ANDed with it.

> The *Developers Guide* calls the pixel offset a doubleword, but also says each entry is 4 bytes long. On the real BIOS in [Mindset_Rust](https://github.com/thePublicer/Mindset_Rust) it is a word.

---

## See Also

- [Packed-Pixel ("Chunky") Graphics](graphics-packed-pixel.md) — Detailed bit/byte layouts, endianness, and why Mindset chose packed pixels over bitplanes
- [Graphics Speed Guide](graphics-speed.md) — How long each call takes, and what fits into a frame
- [Accuracy Test](accuracy-test.md) — Checks an emulator or FPGA core against what the manuals say
- [ROM BIOS Reference](bios-reference.md) — Full register-by-register `INT EFh` reference
- [Programming Guide](programming-guide.md) — Working C examples for palettes, blits, and VBI handlers
