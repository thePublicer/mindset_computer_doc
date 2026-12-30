# Resources, ROMs & Preservation

[← Back to README](../README.md)

This page catalogs the known firmware ROMs, FPGA & emulation implementations, modern GitHub development repositories, and the primary historical manuals archived on **Bitsavers**.

---

## Firmware ROM Set & `boot.rom` Assembly

The Mindset M1001 contains **four ROMs** across its CPU and three auxiliary microcontrollers (matching the MAME `mindset` ROM set and `Mindset_MiSTer` concatenated 38 KB `boot.rom`):

| `boot.rom` Offset | Size | Chip / Role | MAME Filename | CRC32 | Notes |
| :--- | ---: | :--- | :--- | :---: | :--- |
| `0x0000–0x7FFF` | 32 KB | Main BIOS v1.7 (interleaved even/odd) | `1.7_lo.u60` (even)<br/>`1.7_hi.u59` (odd) | `00474dc1`<br/>`1434af10` | Mapped at `0xF8000–0xFFFFF`; earlier BIOS ≤ v1.07 display `(c) 1983 Mindset Computer Corp.` |
| `0x8000–0x87FF` | 2 KB | System `i8042` MCU | `253002-001.u17` | `69da82c9` | RTC/NVRAM, LEDs, Module ID, Kbd RX |
| `0x8800–0x8FFF` | 2 KB | Sound `i8042` MCU | `253006-001.u16` | `7bea5edd` | Used by both on-board CSP and optional Stereo Sound Module |
| `0x9000–0x97FF` | 2 KB | Keyboard `i8749` MCU | `kbd_v3.0.bin` | `1c6aa433` | 11×9 key matrix, mouse & joystick scanner |

### Optional Cartridge / Expansion ROMs

- **Mindset Hard Disk BIOS v1.02** (Front Cart 1, 16 KB interleaved ROM + 4 KB NVRAM):
  - `Mindset-HardDisk-Cart-LO-U3-27C64-A900.bin` (even bytes) + `Mindset-HardDisk-Cart-HI-U1-27C64-0375.bin` (odd bytes)
- **Xebec S1410A Controller Firmware**: `MINDHD_X104683D.bin` (4 KB, archived in Bitsavers `xebec_hh725_hd/` and `thePublicer/mindset-c/audio_example/`)

### Building `boot.rom` for `Mindset_MiSTer`

```bash
python3 -c '
lo = open("1.7_lo.u60", "rb").read()
hi = open("1.7_hi.u59", "rb").read()
bios = bytes(b for pair in zip(lo, hi) for b in pair)
out = (
    bios
    + open("253002-001.u17", "rb").read()
    + open("253006-001.u16", "rb").read()
    + open("kbd_v3.0.bin", "rb").read()
)
assert len(out) == 0x9800
open("boot.rom", "wb").write(out)
'
```

---

## Copying Your Own Disks

How to make good copies of old floppies: [**Floppy Preservation Guide**](floppy-preservation.md).

## Emulation, FPGA & Modern Software Repositories

Which one to use, and how to set it up: [**Emulator Guide**](emulator-guide.md).

| Project | Link | Description |
| :--- | :--- | :--- |
| **Mindset_MiSTer** | [github.com/thePublicer/Mindset_MiSTer](https://github.com/thePublicer/Mindset_MiSTer) | MiSTer FPGA core & real-time Verilator SDL2 simulator of the 1984 Mindset M1001 (`s80x86` 80186 + PCB, VDP, GCP blitter, `i8042`/`i8749` MCUs, Stereo Sound, `i8272A` FDC, SASI Hard Disk, INS8250 RS-232, IBM PC I/O trap, Cart 1/2 ROM+NVRAM, 43 automated `cocotb`/`pytest` tests) |
| **Mindset_Rust** | [github.com/thePublicer/Mindset_Rust](https://github.com/thePublicer/Mindset_Rust) | Accuracy-focused M1001 / Mindset II emulator ported from Mindset_MiSTer. Runs the real BIOS and MCU firmware, with headless runs, scripted typing, screenshots and WAV capture |
| **mindset-c** | [github.com/thePublicer/mindset-c](https://github.com/thePublicer/mindset-c) | OpenWatcom C bindings (`libmindset_gfx`, `libmindset_rs232`), bundled copy of *Mindset Software Developers Guide*, SASI schematics, ROMs, disk images, and audio reference samples (fork of `tschak909/mindset-c`) |
| **mindset-examples** | [github.com/tschak909/mindset-examples](https://github.com/tschak909/mindset-examples) | 12 OpenWatcom C example programs covering colorbars, blitter copy/fill, VBlank ISRs, custom fonts, polygons, polylines, mouse cursor, and Pac-Man cutscene animation |
| **MAME (`mindset`)** | `src/mame/misc/mindset.cpp` | Reference software emulator driver for the Mindset Personal Computer (by Olivier Galibert & contributors) |

---

## Bitsavers `/pdf/mindset/` Document Archive

Primary historical manuals, schematics, brochures, firmware, and photographs are preserved on [Bitsavers (`bitsavers.org/pdf/mindset/`)](http://bitsavers.org/pdf/mindset/) and its mirrors (e.g., `bitsavers.informatik.uni-stuttgart.de/pdf/mindset/`, `archive.org` Bitsavers collection):

### Core Developer, System & Hardware Manuals

| Filename | Description |
| :--- | :--- |
| `Mindset_Software_Developers_Guide.pdf` | **Canonical programming reference** (255 pp.): Architecture, ROM BIOS (`INT 05h–1Fh`, `INT EEh`, `INT EFh`), VDP/GCP graphics, Custom Sound Processor, Keyboard, RTC, RAM Cartridges, RS-232-C, Memory Map, Stack Usage, Sound Tables |
| `Mindset_Service_Manual_Apr84.pdf` | Hardware service manual (April 1984): diagnostics, repair, board-level troubleshooting |
| `ISV_Toolkit_Guide_Oct84.pdf` | Independent Software Vendor (ISV) Toolkit Guide (October 1984) |
| `100089-001_Mindset_Operation_Guide_1983.pdf` | Mindset Personal Computer Operation Guide (1983) |
| `100200-001_DOS_Introductory_Guide_1983.pdf` | Mindset MS-DOS Introductory Guide (1983) |
| `100201-001_DOS_Reference_1983.pdf` | Mindset MS-DOS Reference Manual (1983) |
| `DOS_2.0_Programmers_Reference.pdf` | Mindset MS-DOS 2.0 Programmer's Reference |
| `100213-001_GW-BASIC_Reference_Manual_1984.pdf` | Mindset GW-BASIC Reference Manual (1984) |
| `First_Mindset_Users_Group_Newsletters_1984-1986.pdf` | First Mindset Users Group newsletters (1984–1986) — valuable hardware tips, compatibility lists, and community notes |

### Peripheral, Video Production & M-3000 Manuals

| Filename | Description |
| :--- | :--- |
| `100093-001_RS-232_C_Module_1983.pdf` | RS-232-C Module Operation Guide (1983) |
| `100531-001_RS-232-C_Module_With_Power_Option_1984.pdf` | RS-232-C Module With Power Option (1984) |
| `100521-001_Graphics_Tablet_1984.pdf` | Mindset Graphics Tablet Guide (1984) |
| `100609-001_Video_Production_System_Operation_Guide_1984.pdf` | Video Production System (M-1001-V / Genlock) Operation Guide (1984) |
| `100613-001_Video_Producer_Users_Guide_1984.pdf` | Video Producer User's Guide (1984) |
| `100739-001_Video_Capture_1985.pdf` | Video / Image Capture Module Guide (1985; real-time 320×200 12-bit NTSC frame grabber) |
| `100757-001_Application_Notes_for_the_Mindset_Graphics_Computer_in_the_Video_Environment.pdf` | Broadcast & video environment application notes (genlock, NTSC timing, keying) |
| `206000-001_M-3000_Users_Guide_Jun87.pdf` | Mindset M-3000 Broadcast Video Workstation User's Guide (June 1987) |
| `Video_Titler_I_Apr88.pdf` | Entropy Engineering Video Titler manual (April 1988; documents Mindset I vs. Mindset II vs. M3000 hardware differences) |

### Application Software Manuals

The programs themselves, with prices and what still runs: [**Software Catalog**](software-catalog.md).

- `100271-001_4-Point_Graphics_Plus_1984.pdf` — 4-Point Graphics Plus (1984)
- `100294-001_Lumena_Users_Manual_1984.pdf` — Time Arts Lumena User's Manual (1984)
- `Lumena_1.06_Update.pdf` — Lumena 1.06 Update
- `100635-001_Lumina_Fonts_and_Layout_1984.pdf` — Lumena Fonts and Layout (1984)
- `100640-001_Lumina_Animation_Users_Manual_1984.pdf` — Lumena Animation User's Manual (1984)
- `100645-001_Lumena_Video_1984.pdf` — Lumena Video (1984)
- `100502-001_Designer_Users_Guide_1984.pdf` — Mindset Designer User's Guide (1984)
- `100521-001_Caddraft_Users_Manual_1984.pdf` & `Caddraft_Toolkit_1_40.pdf` — Caddraft CAD Manual & Toolkit
- `PC_Paintbrush_1985.pdf` — PC Paintbrush for Mindset (1985)
- `100878-002_Glyph_Users_Guide_1986.pdf` — Glyph User's Guide (1986)
- `100916-002_Animation_and_Effects_Jun87.pdf` — Animation and Effects (June 1987)

### Bitsavers Subdirectories (Schematics, Firmware, Photos & Hardware)

| Directory / File | Contents |
| :--- | :--- |
| `Mindset_Schematics/` & `schematic_set/` | System, bus connector, RS-232, and cartridge schematics. **[What each sheet shows](schematics.md).** The CPU sheets have [changes by hand](mindset-ii.md#a-schematic-changed-by-hand) for 128 KB of video memory, and `cpu_23.tif` has [a list of all ports](memory-and-ports.md#what-the-schematic-says) |
| `Mindset_PCB_Dimensions.large.png` | Measured outline of a *cartridge* board (not of a rear module) |
| `Brochures/` | `Mindset_Brochure.pdf`, `Mindset_II_Brochure.pdf`, `Mindset_Video_Production_System_Brochure.pdf`, `GTCA_Brochure.pdf` (Image Capture), `Mindset_Price_List_198607.pdf`, Designer / Glyph / Lumena / PC Paintbrush II / Video Animator / Video Titler II brochures |
| `firmware/` & `code/` | Archived system/peripheral ROM dumps and code |
| `128K_memory/`, `hd_cartridge/`, `printer_cartridge/` | Cartridge PCB photos, schematics, and ROM dumps |
| `xebec_hh725_hd/` | `MINDHD_X104683D.bin`, Microscience HH-725 hard disk image (`hd_image/`), SASI host adapter photos |
| `rs232/` | `mindset_rs323_schem.jpg` and RS-232-C module PCB top/bottom photographs |
| `M-1001V/`, `keyboard/`, `mouse/`, `tablet/`, `video_input/`, `pictures/`, `screen/` | Hardware photography and reference captures |

---

## Historical Articles & Background

- Gregg Williams, *"Product Preview: The Mindset Personal Computer"*, **BYTE Magazine**, April 1984.
- Tom Christopher, *"Mindset: Visually Boggling MS-DOS Compatible"*, **PC Magazine**, June 12, 1984.
- John J. Anderson, Mindset retrospective review, **Creative Computing**, 1985.
- Museum of Modern Art (MoMA) Permanent Collection: *Robert Brunner, Mindset Personal Computer, 1983*.
