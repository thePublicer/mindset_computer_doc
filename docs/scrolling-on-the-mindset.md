# Why Scrolling Games Need Tricks on the Mindset (Compared to the Amiga)

[← Back to README](../README.md)

On a 1985 **Commodore Amiga**, smooth 60 fps full-screen scrolling — even with two independent parallax layers, a static status bar, and dozens of moving objects — is almost effortless. On a 1984 **Mindset M-1001**, scrolling a 16-color level requires careful engineering and deliberate trade-offs.

This difference has nothing to do with raw CPU clock speed and everything to do with **what the video hardware was built to do** (see also [Proto-Windows Accelerator PC, Not Proto-Amiga](proto-windows-accelerator.md)).

---

## Amiga vs. Mindset: What Happens When You Scroll 1 Pixel

| Scrolling Mechanism | 1985 Commodore Amiga (OCS) | 1984 Mindset M-1001 |
| :--- | :--- | :--- |
| **Display start pointer** | Arbitrary address in 512 KB+ Chip RAM (`BPLxPTH/L`) | Fixed frame buffer (`B800:0000`, or `BBE8:0000` in 16 KB modes) |
| **Virtual playfield wider than screen** | Yes — hardware **modulo** (`BPL1MOD`/`BPL2MOD`) skips off-screen bytes each scanline | **No** — VDP always reads a contiguous linear stride |
| **Fine horizontal pixel scroll** | Yes — `BPLCON1` delays scanout by `0–15` pixels in hardware | **No** — `INT EEh / 03h` only shifts the whole picture inside the border |
| **Cost to scroll the entire screen** | Write a few register words + draw **one thin strip** of new tiles | **Copy or redraw every visible pixel** in the scrolling area |
| **Parallax layers** | Hardware **Dual Playfield** mode + Copper per-scanline splits | Software/blitter only |
| **Static HUD + scrolling playfield** | Copper changes bitplane pointers mid-screen for free | Only scroll a sub-rectangle of the screen |
| **Double buffering in 16 colors** | Yes (plenty of Chip RAM) | **No** on M-1001 (`320×200×16` = 32,000 B of 32 KB VRAM) |
| **Moving objects over background** | 8 hardware sprites + fast planar blitter | Software/GCP blitter only (no hardware sprites) |

---

## The Three Hardware Bottlenecks on the Mindset

### 1. No Hardware Scroll Pointer, Modulo, or Fine-Scroll Register

On an Amiga, scrolling a level means incrementing the bitplane pointers and updating `BPLCON1` during vertical blanking. The existing pixels **never move in memory** — you only draw the narrow column or row of new tiles entering the edge of the screen.

On the Mindset, the Video Display Processor (VDP) always scans linearly from the start of the active frame buffer. There is no hardware register to start scanning 2 bytes to the right or to stride across a wider off-screen map. To move the world by even one pixel, **the pixels themselves must be moved or redrawn in VRAM**.

### 2. Full-Screen 16-Color Bandwidth Exceeds One 60 Hz Frame

A 60 Hz frame lasts **16.7 ms** (16,683 µs). Measured in `Mindset_Rust` (see [Graphics Speed Guide](graphics-speed.md)):

- In **Mode 2 (`320×200`, 16 colors = 32,000 bytes)**, even a flat screen clear (`INT EFh / 1Eh`) takes **26.8 ms** — already more than 1.6 frames.
- Copying a `160×100` quarter-screen picture takes **9.7 ms** (standard `BLT COPY`), **6.4 ms** (fast BLT), or **6.8 ms** (`REP MOVSW`). Scaling that up to a full `320×200` screen takes **~25–39 ms** — leaving zero time for sprites, sound, or game logic at 60 fps.

### 3. No Double Buffering in 16 Colors on Mindset I

The Mindset I (`M1001`) has **32 KB of VRAM** (`0xB8000–0xBFFFF`). Mode 2 (`320×200×16`) consumes **32,000 bytes**, leaving only 768 bytes for BIOS/GCP workspace and **no second frame buffer**.

When you shift or redraw a scrolling background directly in the single visible buffer while the CRT beam is scanning it out, any sprites erased before the scroll or redrawn after it can visibly **flicker or tear** unless you carefully time updates to VBlank (`INT EFh / 0Fh`) or keep the scrolling region small.

*(The 1986 **Mindset II** quadrupled VRAM to 128 KB and added `INT EEh / 42h` bank switching, solving the single-buffer ceiling — though it still has no hardware scroll registers or sprites.)*

---

## Practical Tricks Mindset Games Use

Because brute-force 60 fps full-screen 16-color clearing and scrolling are impossible on an M-1001, Mindset games rely on selective-redraw and bandwidth-saving techniques (demonstrated in [Your Second Game](second-game.md), [Your Third Game](third-game.md), and [Scrolling Levels in BASIC](basic-scrolling.md)):

### 1. Dirty Rectangles & Background Save/Restore (Never Redraw the Whole Screen)

Because the Mindset has **no hardware sprites** and clearing a 16-color screen takes **26.8 ms** (more than 1.6 frames), you **cannot** wipe and redraw the whole frame every tick. Instead, games must use **dirty rectangles**:

- Track only the small bounding boxes where a sprite moved, an explosion happened, or a tile changed.
- Restore **only those dirty rectangles** from the clean background (either by re-blitting the affected background tiles or restoring a saved "under-sprite" patch), then draw the sprites at their new positions.
- On a 320×200 screen, restoring ten `16×16` dirty rectangles touches just **1,280 bytes** instead of **32,000 bytes** — a **25× reduction** in VRAM traffic!
- Even in a scrolling game, when the camera pauses (e.g., inside a player dead-zone margin), falling back to dirty rectangles lets the game run at a crisp 60 fps with minimal work.

### 2. Shrink the Scrolling Viewport (Letterbox + Static HUD)

Instead of scrolling all 200 scanlines, scroll only **120–144 lines** and use the remaining top and bottom bands for the score, lives, radar, or decorative frame:

- `320×128` in 16 colors is **20,480 bytes** instead of 32,000 bytes — cutting copy time by **36%** while giving you a flicker-free static HUD for free (no Copper needed).
- This is the default layout used by the [Level Editor](../tools/guides/graphics.md#levels) (`128` lines starting at scanline `24`).

### 3. Run at 30 fps (Every Second Frame)

Waiting for two VBlanks instead of one doubles your frame budget from **16.7 ms** to **33.3 ms**. On a CRT, a rock-solid 30 fps scroll with zero late frames looks far smoother than a stuttering 60 fps attempt that misses VBlank.

### 4. Use 4-Color Mode 1 (`320×200×4`) for Hardware Double Buffering

Mode 1 uses **2 bits per pixel** (`16,000` bytes per frame):

- **Half the bytes** to copy or redraw compared to Mode 2 (`12.8 ms` full clear instead of `26.8 ms`).
- **Two full frame buffers** fit in 32 KB VRAM (`B800:0000` and `BBE8:0000`), letting you draw the entire next scrolled frame + sprites off-screen and flip cleanly on VBlank with `INT EFh / AH = 11h` — **zero flicker and zero tearing**.
- Because the Mindset still picks those 4 colors from its **512-color palette**, well-chosen 4-color palettes can look surprisingly rich.

### 5. Shift the Existing Screen (`BLT COPY` with Direction) + Draw Only the New Edge

Rather than redrawing every tile in the viewport from scratch, copy the already-drawn viewport over itself shifted by `k` pixels, then draw **only the narrow newly exposed strip** at the leading edge:

- Use `INT EFh / AH = 08h` with the overlap-safe direction in `DX`:
  - `DX = 00h` (or `10h` fast BLT) to scroll **left** or **up**
  - `DX = 03h` (or `13h` fast BLT) to scroll **down**
  - `DX = 0Ch` (or `1Ch` fast BLT) to scroll **right**
- Erase sprites (or restore their dirty rectangles) *before* shifting the viewport, and draw them *after* so they don't leave smeared trails across the screen.

### 6. Scroll in Byte- or Word-Aligned Steps with `REP MOVSW`

In Mode 2 (`4 bpp`), every **2 pixels = 1 byte** and every **4 pixels = 1 word**. Scrolling horizontally by 2 or 4 pixels at a time (or vertically by any number of scanlines) means rows stay byte/word aligned:

- The 80186 can move aligned rows directly with `REP MOVSW` in VRAM, avoiding the 200–450 µs BIOS call overhead and pixel-shifting penalties.
- Wait for the GCP (`INT EFh / 18h`) before touching VRAM with the CPU.

### 7. Batch Sprites, Use Flip-Screen Rooms, or Animate via Palette Cycling

- **Batch all sprites into one `INT EFh / 08h` call:** Every separate `INT EFh` call incurs **200–450 µs** of BIOS setup overhead. Packing all active sprites into a single parameter-block array (`CX = N`) cuts per-sprite overhead roughly in half (~210 µs vs. ~420 µs each).
- **Flip-screen rooms instead of continuous scroll:** Redrawing a room only when the player crosses a screen edge (as in [Your Second Game](second-game.md)) eliminates scrolling bandwidth altogether, leaving the full frame budget for 16-color dirty-rectangle sprites.
- **Palette cycling (`INT EFh / AH = 0Ah`):** Animate waterfalls, lava, glowing lights, or scrolling conveyor bands by rotating a few palette entries during VBlank — **zero VRAM bytes copied**.

---

## What Has Been Checked

- The times come from the [Graphics Speed Guide](graphics-speed.md). They were measured in Mindset_Rust, not on a real Mindset.
- The directions for copying were tried on BIOS 1.07 and 2.10 ([details](bios-reference.md#direction-of-a-copy)).
- The times for a whole scrolled screen are worked out from a smaller picture. The side about the Amiga is general knowledge, and we have not measured it.

---

## See Also

- [Proto-Windows Accelerator PC, Not Proto-Amiga](proto-windows-accelerator.md)
- [Graphics Speed Guide](graphics-speed.md)
- [Sprites and the Mouse Pointer](sprites-and-pointer.md)
- [Your Third Game](third-game.md) (assembly scrolling game)
- [Scrolling Levels in BASIC](basic-scrolling.md)
- [Graphics Subsystem (VDP & GCP)](graphics-vdp-gcp.md)
