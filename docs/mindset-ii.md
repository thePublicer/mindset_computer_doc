# Mindset II (`M1000II` / `M1500`) & Comparison with Mindset I (`M1001`)

[← Back to README](../README.md)

Introduced in **1986** as Mindset Corporation's **Advanced Professional Videographics System** (July 1986 suggested list price **\$3,495**), the **Mindset II** evolved the original 1984 Mindset I (`M1001`) architecture specifically for **professional video production, character generation/titling, broadcast graphics, and animation**.

While the Mindset II kept the same Intel **80186** CPU, Robert Brunner industrial enclosure, detached keyboard, and custom VDP/GCP graphics lineage, it quadrupled video memory from **32 KB to 128 KB**, doubled standard system RAM from **256 KB to 512 KB**, expanded system ROM to **40 KB (BIOS v2.10)**, and standardized **analog RGB** output.

> **Model Numbering Note:** Mindset's own documentation uses multiple designations for the Mindset II — the front cover of the user guide calls it **Model `M1500`**, while internal manual pages and the July 1986 Mindset Videographics Price List refer to it as **`M1000-II`** / **`M1000II`**.

---

## Mindset I (`M1001`) vs. Mindset II (`M1000II` / `M1500`) Comparison

| Feature | Mindset I (`M1001`, 1984) | Mindset II (`M1000II` / `M1500`, 1986) |
| :--- | :--- | :--- |
| **Model Designation(s)** | `M1001` / `M1000` (base); `M1001-S` (analog RGB); `M1001-V` (VPS); `M1001-VS` (PVGS) | `M1000II` / `M1000-II` (price list & internal docs); `M1500` (user guide cover) |
| **Target Market** | General MS-DOS graphics PC & home/business graphics | Professional videographics, titling, animation, and broadcast video production |
| **CPU** | Intel **80186 @ 6.000 MHz** | Intel **80186 @ 6.000 MHz** *(same architecture)* |
| **System RAM** | **32 KB** on-board; **256 KB** with Expansion Unit (+224 KB); optional **384 KB** via `M1008` 128 KB memory module | **512 KB** standard (maxed out), housed in a **mandatory rear memory expansion cartridge** (on-board & expansion-unit RAM unpopulated) |
| **Video RAM (VRAM)** | **32 KB** (2 × 16 KB banks) | **128 KB** (**4×** Mindset I — supports 2 × 64 KB banks) |
| **System ROM / BIOS** | **32 KB** (e.g., BIOS v1.07–v1.7; mask ROMs / VTI ROMs on VPS/PVGS) | **40 KB**, **BIOS v2.10** (shipped on `27256` EPROMs) |
| **Primary High-Res Mode** | `640 × 400`, **2 colors**, single-buffered, interlaced (32,000 B) | `640 × 400`, **4 colors**, **double-buffered**, interlaced (64,000 B × 2 = 128,000 B) |
| **Double Buffering** | Limited to 200-line modes ≤ 16 KB/frame (`320×200×2`, `320×200×4`, `640×200×2`) | Full **double buffering** at high resolution (`640×400×4` and lower-bandwidth modes) for smooth animation & rolling video titles. [How a program gets `640×400×4`](graphics-vdp-gcp.md#640400-with-4-colors-on-the-mindset-ii) |
| **Color Palette** | 16 simultaneous colors from 512-color palette (TTL RGB limited to 16 RGBI colors on base `M1001`) | 16 simultaneous colors from 512-color palette over **analog RGB** & NTSC composite |
| **RGB Video Output** | **TTL RGB** (digital RGBI) on `M1001` & `M1001-V`; analog RGB only on `M1001-S` & `M1001-VS` | **Analog RGB** standard (includes analog RGB cable; replaces TTL RGB port) |
| **Genlock / Video Overlay** | Not built into base `M1001`; requires `M1001-V`/`VS` daughterboard or `M1011` Video Production Module | Requires external **Video Production Module (`M1011`)** (\$699) for genlock & external video keying |
| **Dual-Disk Expansion Unit** | `M1003` / `M1004`: dual 5.25" 360 KB drives **+ 224 KB system RAM** + 3 rear I/O slots | Revised dual-disk expansion unit (included with `M1000II`): dual 5.25" 360 KB drives + 3 rear I/O slots, **no RAM installed** (RAM sockets/pads empty) |
| **Enclosure, PSU & Keyboard** | Robert Brunner modular case, 84-key detached keyboard (`i8749`), dual front cartridge bays | Same modular case, power supply (including the same loud PSU fan), keyboard, and dual front cartridge bays |
| **IBM PC Compatibility** | ~80% of contemporary IBM PC software via hardware I/O trap + ROM BIOS | Essentially unchanged (~80%; same BIOS compatibility model as Mindset I) |
| **List Price (Original)** | \$1,099 (base 32 KB) / \$1,798 (128 KB, 1 drive) / \$2,398 (256 KB, 2 drives) in 1984 | **\$3,495** complete (`M1000II` with dual drives, 512 KB RAM, 128 KB VRAM, analog RGB cable) in July 1986 |

---

## Key Hardware & Architectural Differences Explained

### 1. Quadrupled Video Memory (128 KB VRAM vs. 32 KB VRAM)

The single biggest functional upgrade in the Mindset II is its **128 KB video frame buffer** (4× the 32 KB VRAM in the Mindset I).

On the Mindset I (`M1001`), 32 KB of VRAM meant that:
- `320 × 200 × 16` colors (`32,000` bytes) and `640 × 400 × 2` colors (`32,000` bytes) consumed the **entire** frame buffer, preventing double buffering.
- `640 × 400` was restricted to **2 colors** (1 bpp).

On the Mindset II, **128 KB of VRAM** provides two 64 KB frame buffer banks, enabling:
- **Primary Resolution of `640 × 400` in 4 colors (2 bpp), double-buffered** (`640 × 400 × 2 bits = 64,000` bytes per frame × 2 buffers = `128,000` bytes). It has no mode number: see [how a program sets it](graphics-vdp-gcp.md#640400-with-4-colors-on-the-mindset-ii).
- Smooth, flicker-free **rolling titles, anti-aliased/higher-detail fonts, and real-time animation** in applications such as *Video Titler II*, *Video Animator*, *Chalkboard II*, and *PC Paintbrush II*.
- As noted in Entropy Engineering's *Video Titler* addendum (April 1988), the 32 KB vs. 128 KB VRAM and 256 KB vs. 512 KB RAM differences directly impact **screen resolution, simultaneous colors, font complexity, and smooth rolling** between Mindset I and Mindset II.

#### A Schematic Changed by Hand

The CPU schematics at [Bitsavers](https://bitsavers.org/pdf/mindset/schematic_set/) (`schematic_set/`, drawing 100062-004) are those of the first Mindset, but somebody has changed them with a pen. The result has 128 KB of video memory. The [guide to the schematics](schematics.md) explains the other sheets. These three have the main changes:

| Sheet (file) | Change |
| :--- | :--- |
| Frame buffer (`cpu_16.tif`) | The four `4416` chips are crossed out and replaced by `4464`, which hold four times as much |
| System RAM (`cpu_14.tif`) | The four RAM chips on the board are crossed out. Their address switches now serve the video memory |
| Keyboard interface (`cpu_06.tif`) | Pin `P11` of the System MCU, the auxiliary output, goes to those switches |

**How the picture is chosen:** while the display chip reads, pin `P11` takes the place of address line 16. If it is high, the memory from `B0000h` is shown, and if it is low, the memory from `A0000h`. The processor and the graphics chip always reach all of it. Programs set this pin with [`INT EEh`, `AH=32h`](bios-reference.md), and the BIOS turns the value around: `AL=0` makes it high, as it is after switching on, and `AL=1` makes it low.

**What does not fit:** BIOS 2.10 makes the same choice, but at [port `8200h`](memory-and-ports.md#mindset-ports). The drawing connects nothing to that port.

**Is it the Mindset II?** The sheets do not say so. The missing RAM chips fit, because the sockets on real Mindset II boards [are empty](#2-512-kb-system-ram-in-a-mandatory-rear-expansion-cartridge). It may also show a prototype or an upgrade. Only a real Mindset II can tell which way was built. Choice 8 of our [test disk](help-us-test.md) tries both.

### 2. 512 KB System RAM in a Mandatory Rear Expansion Cartridge

Rather than redesigning the main motherboard to host 512 KB of soldered DRAM, Mindset packaged **all 512 KB of Mindset II system RAM inside a separate Mindset memory expansion cartridge enclosure** mounted at the rear of the system:
- The on-board system RAM sockets on the Mindset II motherboard are **unpopulated** (empty).
- The 512 KB memory cartridge carries a factory warning label stating that **the Mindset II cannot operate without this cartridge installed**.
- Because 512 KB is the system maximum, the Mindset II's revised dual-disk **Expansion Unit** omits both the soldered base expansion RAM and socketed expansion RAM found inside the Mindset I's `M1003`/`M1004` expansion units (leaving those PCB locations empty).

### 3. 40 KB System ROM & BIOS v2.10

- The Mindset I shipped with **32 KB** of system BIOS ROM (`0xF8000–0xFFFFF`, e.g., BIOS v1.07–v1.7).
- The Mindset II expanded system ROM to **40 KB** running **BIOS v2.10** to support the expanded 128 KB VRAM modes, 512 KB memory map, and Mindset II hardware configuration.
- Hardware teardowns of surviving Mindset II units show that Mindset switched back to standard **`27256` UV EPROMs** for BIOS v2.10 (replacing the VTI mask ROMs used on the intermediate VPS/PVGS models, which had higher field failure rates).
- Despite the newer BIOS version, IBM PC software compatibility remained virtually identical to the Mindset I — IBM PC programs that failed on the Mindset I generally also fail on the Mindset II.

### 4. Analog RGB Output (Standard)

- The original `M1001` (and `M1001-V` VPS) provided a **TTL RGB (digital RGBI)** monitor port, limiting RGB monitors to 16 fixed digital colors while reserving the full 512-color (3-3-3 RGB) palette for composite/TV video.
- Like the `M1001-S` (Professional Graphics System) and `M1001-VS` (PVGS), the **Mindset II replaces TTL RGB with an analog RGB port** (bundled with an analog RGB cable), allowing separate-sync analog RGB monitors to display the full 512-color palette crisply without NTSC composite artifacts.

### 5. Motherboard Heritage & Factory Upgrades

Physical inspections of Mindset II systems (documented on VCFED) reveal that:
- The Mindset II motherboard is closely derived from the **`M1001-VS` (PVGS)** board revision, with minor component/crystal differences and empty on-board RAM sockets.
- Some surviving Mindset II systems carry original Mindset I model stickers and low serial numbers alongside modified motherboards, strongly suggesting Mindset offered **factory Mindset I → Mindset II upgrades** in addition to newly manufactured Mindset II units (which appear to use a distinct `50,000`-series serial number block).

### 6. Genlock & Multi-Mindset Chaining (`M1011`)

- Genlocking a Mindset II to an external NTSC video source (camera, VCR, laserdisc, or broadcast sync) requires the **Mindset Video Production Module (`M1011`)** (\$699 in 1986).
- **Genlocking two Mindsets together:** Any Mindset I or Mindset II can be genlocked as a video source into a Mindset II equipped with an `M1011` by feeding the first Mindset's composite video output into the `M1011`'s external video input. **Critical requirement:** the source Mindset **must be set to interlaced mode**, otherwise vertical sync locking will not occur.

---

## Mindset II Exclusive Software & Accessories (July 1986 Price List)

Because of its 512 KB RAM and 128 KB VRAM, Mindset released a dedicated **`M42xx` series** of software explicitly marked *"FOR USE WITH MINDSET II MODEL M1000II ONLY"* (in addition to running Mindset I MS-DOS software):

| Model # | Software / Hardware | 1986 List Price | Notes |
| :---: | :--- | ---: | :--- |
| **`M1000II`** | **Mindset II Advanced Professional Videographics System** | \$3,495 | Dual 360 KB drives, 512 KB RAM cart, 128 KB VRAM, analog RGB cable |
| **`M1011`** | **Video Production Module** | \$699 | Required for NTSC genlock & video overlay |
| **`M1012`** | **Image Capture Module** | \$1,499 | Real-time 320×200 12-bit (4-4-4 RGB) NTSC frame grabber |
| **`M4201`** | **Chalkboard II** (Auto-Boot Diskette) | \$99 | Mindset II only |
| **`M4202`** | **Video Animator** (Diskette) | \$299 | Mindset II only — leverages 128 KB double-buffered VRAM |
| **`M4203`** | **Video Titler II** (Auto-Boot Diskette) | \$299 | Mindset II only — high-res 4-color double-buffered character generator & smooth roll |
| **`M4204`** | **PC Paintbrush II** (Auto-Boot Diskette) | \$299 | Mindset II only |
| **`M4205`** | **Glyph** (Auto-Boot Diskette) | \$199 | Mindset II only |
| **`M4206–M4209`** | **Font Packs** (Serif, Italic, Block, Sqair — 3 sizes each) | \$119 ea. | Mindset II only |

> **Backward Compatibility Note:** Most standard Mindset I MS-DOS software runs on the Mindset II, though Mindset's 1986 price list notes that certain Mindset I applications written for TTL RGB units (`M1000`/`M1000V`, such as *Caddraft*) required a Mindset utility program to operate properly on analog-RGB units (`M1000S`, `M1000VS`, and `M1000II`). Conversely, Mindset II-specific (`M42xx`) applications require 512 KB RAM and 128 KB VRAM and will **not** run on a standard 256 KB / 32 KB VRAM Mindset I.

---

## Successor: Mindset M-3000 (1987)

Before Mindset's final shutdown, the Mindset II's 512 KB RAM / 128 KB VRAM professional videographics platform was repackaged into the **Mindset M-3000** (`206000-001_M-3000_Users_Guide_Jun87.pdf`), a grey **rack-mounted** broadcast video workstation with an internal **SCSI hard drive** intended exclusively for television studios and industrial video production.

---

## See Also

- [Software Catalog](software-catalog.md)
- [Hardware Architecture (M1001)](hardware-architecture.md)
- [Graphics Subsystem (VDP & GCP)](graphics-vdp-gcp.md)
- [Peripherals, MCUs & Storage](peripherals-and-storage.md)
- [Resources, ROMs & Preservation](resources-and-preservation.md)
