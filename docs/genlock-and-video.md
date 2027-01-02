# Genlock & Video Production Guide

[← Back to README](../README.md)

One of the Mindset's defining capabilities in 1984–1987 was **broadcast-grade NTSC genlock and video overlay** — locking the computer's video timing to an external camera, VCR, laserdisc player, or studio sync generator and keying Mindset graphics cleanly over live video. This made the Mindset popular for television titling, cable-access graphics, corporate video, and early desktop video production.

---

## Which Models Support Genlock?

Although every Mindset I (`M1001`) has an **Ext Sync** connector on the rear panel, the base machine does **not** include the genlock hardware:

| Model | Genlock Hardware | Video Output | Notes |
| :--- | :--- | :--- | :--- |
| **M1001** (Base) | None (Ext Sync port unpopulated internally) | TTL RGB, NTSC composite, RF | Cannot lock to external video without upgrade |
| **M1001-S** (*PGS*) | None | Analog RGB, NTSC composite, RF | Full 512-color analog RGB, no genlock |
| **M1001-V** (*VPS*) | Internal **Video Production Module (`M1011`)** daughterboard | TTL RGB, NTSC composite/overlay | Genlock & composite video keying |
| **M1001-VS** (*PVGS*) | Internal **Video Production Module (`M1011`)** daughterboard | Analog RGB, NTSC composite/overlay | Full 512-color analog RGB + genlock |
| **Mindset II** (`M1000II` / `M1500`) | External **Video Production Module (`M1011`)** (\$699 in 1986) | Analog RGB, NTSC composite/overlay | 128 KB VRAM enables `640×400` 4-color double-buffered rolling titles |
| **M3000** (1987) | Broadcast genlock / video workstation | Analog RGB & composite video | Rack-mounted professional video system |

See [Mindset II Documentation](mindset-ii.md) for the full comparison between Mindset I and Mindset II video capabilities.

---

## How Video Overlay & Keying Work

```mermaid
flowchart LR
    EXT["External NTSC Source (Camera, VCR, or Interlaced Mindset)"]
    SYNC["M1011 Sync Separator and Genlock PLL"]
    VDP["Mindset VDP (wreg 5 Genlock Control + 512-Color Palette)"]
    KEY["Palette Bit 9 (K) Keyer (K=0 Transparent, K=1 Opaque)"]
    MIX["M1011 Composite Video Mixer"]
    OUT["Genlocked Composite Video Output"]

    EXT -->|"NTSC Composite In"| SYNC
    EXT -->|"Live Background Video"| MIX
    SYNC -->|"Locked H/V Sync + Subcarrier"| VDP
    VDP -->|"Mindset RGB / Chroma"| MIX
    VDP -->|"Per-Pixel Key Bit K"| KEY
    KEY -->|"Key Control"| MIX
    MIX --> OUT
```

### 1. External Sync Locking (`INT EEh / AH = 06h`)

When genlock is enabled, the Video Display Processor (VDP) slaves its horizontal/vertical timing and colorburst phase to the external NTSC video signal via VDP write register `wreg = 5` (**Genlock Control**, see [Graphics Subsystem](graphics-vdp-gcp.md#video-display-processor-vdp-hardware-registers)).

Programs control sync features through the ROM BIOS call **`INT EEh / AH = 06h`** (*Set Display Sync Features*):

| `AL` Bit | Name | Effect |
| :---: | :--- | :--- |
| **Bit 0** | **Genlock Enable** | `1` = lock VDP timing to external NTSC sync input; `0` = internal crystal timing |
| **Bit 2** | **Interlaced Sync** | `1` = emit interlaced sync (doubles 200-line modes to 400 interlaced lines); `0` = non-interlaced |
| **Bit 3** | **Fixed Phase** | `1` = fixed colorburst phase (reduces NTSC dot crawl on static graphics); `0` = standard alternating phase |

> **Display Mode Choice:** Standard 200-line modes (`0`–`4`) can be output with interlaced sync enabled (bit 2 = `1`) when overlaying onto NTSC broadcast/VCR sources, while modes `5` (`320×400×4`) and `6` (`640×400×2`) — plus Mindset II's `640×400×4` mode — are natively interlaced.

### 2. Per-Color Keying with the Palette `K` Bit

Each of the Mindset's 16 palette entries is a 16-bit word loaded via **`INT EFh / AH = 0Ah`** (*Set Palette*):

```text
Bit:  15 14 13 12 | 11 10 |  9  |  8  7  6 |  5  4  3 |  2  1  0
      I  R  G  B  |  0  0 |  K  |  B  B  B |  G  G  G |  R  R  R
      \_________/           \_/    \____________________________/
      TTL Monitor          Genlock      512-Color TV / Analog RGB
      (RGBI)               Key Bit      (3 bits per channel, 0–7)
```

- **`K = 0` (Bit 9 clear)**: Pixels using this palette index are **transparent** when genlocked — the external video signal shows through.
- **`K = 1` (Bit 9 set, `+0x0200`)**: Pixels using this palette index are **opaque** — Mindset graphics cover the external video signal.
- Because the key bit is per palette entry, you can make **black opaque** (for drop shadows or solid boxes: `0x0200`) while keeping a separate background color index **transparent** (`0x0000`), or selectively fade/reveal layers simply by toggling bit 9 in the palette table!

### Example: Setting a Keyed Palette (Assembly)

```nasm
; Color 0 = transparent over external video (K=0, black)
; Color 1 = opaque black for drop shadows   (K=1, RGB=0,0,0 -> 0x0200)
; Color 2 = opaque white for title text     (K=1, IRGB=F, RGB=7,7,7 -> 0xF3FF)
; Color 3 = opaque yellow for highlights    (K=1, IRGB=E, RGB=0,7,7 -> 0xE23F)

        mov     ax, 0601h       ; INT EEh/06h: enable genlock (bit 0 = 1)
        int     0EEh

        mov     bx, pal
        mov     cx, 4           ; 4 palette entries
        xor     dx, dx          ; start at index 0
        mov     ax, 0A00h       ; INT EFh/0Ah: set palette, border = color 0 (transparent)
        int     0EFh
        ...

        mov     ax, 0600h       ; before your program ends: genlock off
        int     0EEh
        ...

        align   2
pal     dw      0000h           ; 0: transparent (external video shows through)
        dw      0200h           ; 1: opaque black (drop shadow)
        dw      0F3FFh          ; 2: opaque white
        dw      0E23Fh          ; 3: opaque yellow
```

Setting the border color (`AL` in `INT EFh / AH = 0Ah`) to a transparent palette index (such as `0`) ensures that the overscan border around the active 320×200 or 640×400 area also reveals the external video cleanly instead of framing it in a solid box.

---

## Chaining Two Mindsets Together

Any Mindset I or Mindset II can be genlocked as a video source into a Mindset II (or `M1001-V`/`VS`) equipped with an `M1011` Video Production Module:

1. Connect the **composite video output** of the first Mindset (the source) to the **external video input** of the second Mindset's `M1011`.
2. **Critical requirement:** The source Mindset **must be set to interlaced mode** (either an interlaced graphics mode or `INT EEh / AH = 06h` with bit 2 set). Non-interlaced 262-line output will **not** achieve vertical sync lock on the receiving `M1011`.
3. Enable genlock on the receiving Mindset and set `K = 0` on its background palette entry so the first Mindset's image shows through behind the second Mindset's foreground graphics.

---

## Mindset Video Production Ecosystem

Mindset sold dedicated hardware and software around the `M1011` genlock architecture:

- **Video Production Module (`M1011`)**: External genlock and video overlay module (\$699 in 1986).
- **Image Capture Module (`M1012`)**: Real-time `320×200` 12-bit (4-4-4 RGB) NTSC frame grabber (\$1,499 in 1986).
- **Video Titler** (Mindset I ROM cartridge) & **Video Titler II (`M4203`)** (Mindset II auto-boot diskette): Character generators for broadcast titles, crawls, and smooth vertical rolls. On Mindset II, 128 KB VRAM enables double-buffered `640×400` 4-color rolling credits without tearing.
- **Video Animator (`M4202`)**: Mindset II animation package taking advantage of double-buffered VRAM and genlock overlay.

---

## What Is Verified vs. Unknown

- **Verified from the 1984 *Developers Guide*, BIOS 1.07/2.10 disassembly, and `Mindset_MiSTer`:** Palette bit 9 (`K`), `INT EEh / AH = 06h`, VDP `wreg = 5`, and `INT EFh / AH = 0Ah`.
- **The example above** ran in Mindset_Rust 0.1.9 on BIOS 1.07 and 2.10, in mode 1, on 1 January 2027. The colors were right, and the BIOS gave back the same four words with their key bits. The emulator has no outside picture, so the mixing itself was not seen.
- **Not yet tested on real hardware:** None of the project's emulators (`Mindset_Rust`, `Mindset_MiSTer`, MAME) currently simulate an external NTSC video feed through the `M1011` analog mixing stage, and we have not yet measured `M1011` keying thresholds or phase-lock behavior on a real machine. If you own an `M1001-V`, `M1001-VS`, or `M1011`, see [What We Still Don't Know](open-questions.md) and [Help Us Test](help-us-test.md).

---

## See Also

- [Graphics Subsystem (VDP & GCP)](graphics-vdp-gcp.md)
- [Mindset II (`M1000II` / `M1500`)](mindset-ii.md)
- [ROM BIOS Reference](bios-reference.md)
- [Modern Screens and Drives](modern-screens-and-drives.md)
