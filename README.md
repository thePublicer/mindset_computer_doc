# 1984 Mindset Personal Computer Documentation

Technical reference, hardware architecture, ROM BIOS API, software development guide, and preservation catalog for the **1984 Mindset Personal Computer** (Mindset Corporation, Sunnyvale, California).

> **Hosted Site:** Browse the documentation, [Browser Tools](https://thepublicer.github.io/mindset_computer_doc/tools/start.html), and [Quick Reference Card](https://thepublicer.github.io/mindset_computer_doc/docs/quick-reference.html) at **[thepublicer.github.io/mindset_computer_doc](https://thepublicer.github.io/mindset_computer_doc/)**.

---

## Overview

Released on **May 2, 1984**, the **Mindset Personal Computer** (Model **M1001**) was an Intel **80186**-based MS-DOS computer engineered by former Atari engineers and styled by industrial designer **Robert Brunner** (GVO, Menlo Park — later Apple's Director of Industrial Design; the Mindset enclosure is part of the permanent collection of the Museum of Modern Art in New York).

Unlike standard IBM PC clones of 1984, the Mindset paired an Intel 80186 CPU with **two custom VLSI graphics coprocessors** — a **Video Display Processor (VDP)** and a **Graphics Co-Processor (GCP)** hardware blitter — plus a dedicated **Custom Sound Processor (CSP)**, modular rear I/O expansion cartridges, and dual front-mounted ROM/NVRAM cartridge bays. Capable of 320×200 in 16 simultaneous colors from a 512-color palette (or 640×400 interlaced) with hardware-accelerated BitBLT, transparency, ROPs, collision/clip detection, and external video genlock, the Mindset delivered workstation-class graphics over a year before the Commodore Amiga 1000 while remaining largely IBM PC / MS-DOS compatible through a hardware I/O trap and ROM BIOS emulation layer.

---

## Start Here

| You want to… | Go to |
| :--- | :--- |
| Begin: play a game, then draw a sprite and put it on a cartridge | [First Steps](docs/first-steps.md) |
| Play three new games for the Mindset | [Download](https://github.com/thePublicer/mindset_computer_doc/releases/tag/games-1.0) |
| Try a Mindset without owning one | [Emulator Guide](docs/emulator-guide.md) |
| Run a PC program | [Check it](https://thepublicer.github.io/mindset_computer_doc/tools/pcchecker.html) in your web browser, then [Running PC Software](docs/running-pc-software.md) |
| Make a game | [Your First BASIC Game](docs/basic-game.md) in your web browser, or [Your First Game](docs/first-game.md) in assembly |
| Draw, make sounds, or build a cartridge or disk without typing commands | [Browser tools](https://thepublicer.github.io/mindset_computer_doc/tools/start.html) |
| Show a picture on a Mindset | [Picture converter](tools/guides/graphics.md#picture-converter) |
| Copy files to or from a Mindset or a floppy image | [Mindset Commander](tools/guides/disks-and-cable.md#mindset-commander) |
| Know what to do with a Mindset you found or bought | [You Found a Mindset](docs/found-a-mindset.md) |
| Help us with a real Mindset, in half an hour | [Help Us Test](docs/help-us-test.md) |
| Save old disks | [Floppy Preservation Guide](docs/floppy-preservation.md) |
| Repair a Mindset | [Repair Guide](docs/repair-guide.md) |
| Find out why something does not work | [Troubleshooting](docs/troubleshooting.md) |
| Look up a fact | [Full Specifications](docs/specifications.md) |
| Print the most used facts on two pages | [Quick Reference Card](https://thepublicer.github.io/mindset_computer_doc/docs/quick-reference.html) |

---

## All Documents

[Use it](#use-it) · [Program in BASIC](#program-in-basic) · [Program in C and assembly](#program-in-c-and-assembly) · [Tools, music and printing](#tools-music-and-printing) · [Hardware and BIOS](#hardware-and-bios) · [Own, repair and build](#own-repair-and-build) · [Help us](#help-us)

### Use it

Running programs, in an emulator or on the real machine.

| Document | Contents |
| :--- | :--- |
| [**First Steps**](docs/first-steps.md) | For beginners: set up the emulator, play three games, draw a sprite, add a tune and make a cartridge, all without commands |
| [**Emulator Guide**](docs/emulator-guide.md) | Mindset_Rust, the MiSTer core and MAME side by side: what each can run, how to set it up, the keys, and what is wrong with it |
| [**Running PC Software**](docs/running-pc-software.md) | A start-up disk for PC programs, checking, starting, and finding out why one hangs |
| [**PC Compatibility Guide**](docs/pc-compatibility.md) | Which IBM PC programs run and why others fail, what to try, and how to write a program that works on both |
| [**Tested PC Programs**](docs/tested-programs.md) | About 100 IBM PC programs started on an emulated Mindset: which work, which do not, and why |
| [**GEM on the Mindset**](docs/gem-guide.md) | A desktop with windows and a mouse: making the disk for GEM 1.2, using it, and what to do when it hangs |
| [**Software Catalog**](docs/software-catalog.md) | Programs made for the Mindset, with their 1986 prices, and which copies still start. Also what owners reported about PC programs in 1985 |
| [**Troubleshooting**](docs/troubleshooting.md) | From what you see on the screen to the page that helps: starting, picture, disks, keyboard, sound, PC programs, cables and emulators |

<a id="program-it"></a>

### Program in BASIC

The easiest way to begin, in the Mindset's own GW-BASIC.

| Document | Contents |
| :--- | :--- |
| [**Start Here: BASIC**](docs/basic-start.md) | All guides, tools and disks for the Mindset's own BASIC, and in which order to use them |
| [**Your First BASIC Game**](docs/basic-game.md) | The easiest start: a ball game in the Mindset's own BASIC, in five steps, written in the browser |
| [**Your Second BASIC Game**](docs/second-basic-game.md) | A dragon, three bats, music and a best score on the disk, and how to keep BASIC fast |
| [**Your Third BASIC Game**](docs/third-basic-game.md) | A swarm of bugs, shots and explosions: ten fast sprites in about 80 lines of BASIC |
| [**Scrolling Levels in BASIC**](docs/basic-scrolling.md) | A level much larger than the screen that scrolls with one line of BASIC, with sprites on top |
| [**Your Fourth BASIC Game**](docs/fourth-basic-game.md) | A submarine in a cave six screens long: a level that scrolls, pearls and jellyfish in it, in about 100 lines of BASIC |
| [**BASIC Cookbook**](docs/basic-cookbook.md) | Short BASIC programs to copy: a menu, big letters, your own colors, scrolling hills, sound effects, a high-score table |
| [**Mindset BASIC Guide**](docs/basic-guide.md) | The Mindset's own GW-BASIC: sprites that move by themselves, collisions, four-voice sound and joystick, with short programs to type in and a small game |

### Program in C and assembly

Faster games and programs, up to a finished cartridge.

| Document | Contents |
| :--- | :--- |
| [**Your First Game**](docs/first-game.md) | Step-by-step tutorial in assembly: from an empty file to a small game with sprites, joystick, score and sound that starts from its own cartridge |
| [**Your Second Game**](docs/second-game.md) | The next tutorial: a platform game with a level from the level editor, walking and jumping, walls, enemies, several rooms and music |
| [**Your Third Game**](docs/third-game.md) | A scrolling game made with the browser tools: a moving reef, animated sprites, your own letters, music and effects together, and finding late frames |
| [**BIOS Cookbook**](docs/bios-cookbook.md) | 16 short examples in assembly to copy into your own program: boxes, lines, circles, text, a sprite, smooth movement, collisions, mouse, joystick, sound, clock, cable and RAM cartridge |
| [**C Starter Kit**](docs/c-starter-kit.md) | A small C library for graphics, sprites, sound, keyboard and joystick, with an example game to change into your own |
| [**C Cookbook**](docs/c-cookbook.md) | The same 16 examples as whole C programs for the C Starter Kit |
| [**Programming Guide (C & Assembly)**](docs/programming-guide.md) | Developing with OpenWatcom C, `mindset-c`, and `mindset-examples`: mode setup, dual TV/Monitor palette words, hardware blitting, `FAR CALL`/`RETF` VBlank handlers, mouse/joystick polling, double buffering, and pitfalls |
| [**Sprites and the Mouse Pointer**](docs/sprites-and-pointer.md) | The Mindset has no hardware sprites. How to move pictures and a mouse pointer over a background without flicker, with a small program |
| [**Why Scrolling Games Need Tricks**](docs/scrolling-on-the-mindset.md) | Why scrolling on a Mindset requires viewport sizing, 30 fps, Mode 1 double buffering, self-blits, or aligned `REP MOVSW` compared to an Amiga's hardware scroll registers and Copper |
| [**GEM Programming**](docs/gem-programming.md) | A program with a menu, a window and a mouse for GEM, as a complete example in assembly, and every GEM call it uses |
| [**Graphics Speed Guide**](docs/graphics-speed.md) | How long each graphics call takes in every mode, how many sprites fit into a frame, and how to make a game faster |
| [**Processor Speed Guide**](docs/processor-speed.md) | How many clocks each kind of instruction takes, how fast memory and the screen can be copied, and tips for faster code |

### Tools, music and printing

For every language.

| Document | Contents |
| :--- | :--- |
| [**Tools**](tools/README.md) | More than 30 tools for sound, graphics, levels, disks, the serial cable, cartridges, debugging, PC programs, the BIOS and hardware tests |
| [**Developer Workflow**](docs/developer-workflow.md) | From an idea to a cartridge: which tool to use when, with a build script, the emulator, the debugger, the serial cable, RAM cartridges and EPROMs |
| [**Music Guide**](docs/music-guide.md) | Get music out of a Mindset: a tune in BASIC, a MIDI file, music in a game, six or twelve voices, and the notes of a game back as MIDI |
| [**Printing Guide**](docs/printing-guide.md) | Print text and pictures from MS-DOS, BASIC, C and assembly, the printer codes, and pages without a printer in the emulator or your browser |

### Hardware and BIOS

How the machine works, for looking things up.

| Document | Contents |
| :--- | :--- |
| [**Full Specifications**](docs/specifications.md) | Size, weight, power, processors, memory, graphics, sound, disks, connectors, modules and prices in one place, with the source of each number |
| [**Hardware Architecture**](docs/hardware-architecture.md) | System block diagram, clocks, Intel 80186 CPU & Integrated PCB, complete memory map, I/O port map, IRQ/DMA routing, and IBM PC hardware I/O trap |
| [**Memory and Port Map**](docs/memory-and-ports.md) | Every address on one page: memory, the BIOS data at `0040h`, all ports, and the hardware interrupts |
| [**Reading the Schematics**](docs/schematics.md) | Mindset's own circuit drawings: what each sheet shows, and what they tell about ports, interrupts, clocks and the module connector |
| [**Every Chip and What It Does**](docs/chips.md) | 211 chips and other parts of the main board, Expansion Unit, keyboards and modules, what goes wrong without each, and which to suspect first |
| [**Graphics Subsystem (VDP & GCP)**](docs/graphics-vdp-gcp.md) | Video Display Processor (`0x8320–0x8323`), Graphics Co-Processor blitter (`0x8300–0x8301`), native & IBM display modes, VRAM layout, 9-bit TV / RGBI Monitor palette, genlock, VBlank/scanline interrupts, and 14-word blit packet format |
| [**Packed-Pixel ("Chunky") Graphics**](docs/graphics-packed-pixel.md) | Deep dive into Mindset's MSB-first packed-pixel (1/2/4/8 bpp) memory layout, x86/VDP word endianness, single-pass GCP blitting & maskless transparency, and why Mindset chose packed pixels over bitplanes |
| [**Proto-Windows Accelerator PC, Not Proto-Amiga**](docs/proto-windows-accelerator.md) | Architectural comparison showing why the 1984 Mindset M-1001 (packed-pixel VRAM, GUI command-packet blitter, x86/DOS I/O trap, no hardware sprites/scrolling/Copper) was closer to a 1990s Windows 2D accelerator PC than an Amiga |
| [**Sound Subsystem (CSP & Stereo)**](docs/sound-processor.md) | On-board Custom Sound Processor (`i8042` @ 12 MHz), optional Stereo Sound Module (Slot 0, ID `0x13`), 4 synthesis modes, 26-register map, multiplying DAC & analog LPF, and `INT EEh` sound API |
| [**Peripherals, MCUs & Storage**](docs/peripherals-and-storage.md) | System `i8042` MCU (32 bytes of settings and clock, kept while the cord is in, LEDs, Module ID), Keyboard `i8749` MCU (11×9 matrix, mouse, joystick), `i8272A` Floppy Controller, SASI Hard Disk (Xebec S1410A), INS8250 RS-232, front ROM/RAM cartridges, and rear expansion modules |
| [**Genlock & Video Production**](docs/genlock-and-video.md) | External NTSC genlock & video overlay on `M1001-V`/`VS` and Mindset II (`M1011`), palette key bit `K`, `INT EEh/06h` sync modes, multi-Mindset chaining, and video titling |
| [**RS-232 Serial, Cable & Modems**](docs/serial-and-modems.md) | INS8250 UART (`1.500 MHz`) registers and baud divisors, null-modem file transfer to a modern PC, `INT EEh` buffered serial API, text-mode lost-byte pitfall, and 300/1200-baud internal modems |
| [**SASI Hard Disk Guide**](docs/hard-disk-sasi.md) | Rear SASI Host Adapter (`0xEF`), Xebec S1410A controller, Hard Disk BIOS v1.02 ROM+NVRAM cartridge, drive geometry DIPs, 16 MB `FORMAT.COM` overflow (`HFORMAT.COM`), and modern solid-state replacements |
| [**System Configuration, NVRAM & RTC**](docs/nvram-and-rtc.md) | `Alt+Sys Config` screen, trickle-charged 32-byte `i8042` NVRAM layout, boot priority, screen position, timed wake-up/power-off, and `INT EEh` RTC/alarm programming |
| [**Mindset II (`M1000II` / `M1500`)**](docs/mindset-ii.md) | Complete Mindset II documentation and side-by-side comparison with Mindset I (`M1001`): 512 KB mandatory RAM cartridge, 128 KB VRAM (`640×400` 4-color double-buffered), 40 KB BIOS v2.10, analog RGB, `M1011` genlock, and `M42xx` software |
| [**ROM BIOS Reference**](docs/bios-reference.md) | Interrupt Vector Table, IBM PC compatibility & incompatibilities, complete `INT EFh` (`0x00–0x26`) Graphics API, complete `INT EEh` (`0x00–0x38`) System/RTC/Cart/Sound/RS-232/Misc API, which calls were tried, System Configuration screen, and POST errors |
| [**BIOS Walkthrough**](docs/bios-walkthrough.md) | What happens from power-on to the DOS prompt, step by step: self-tests, module detection, boot order, and how BIOS 1.07 and 2.10 differ |
| [**Accuracy Test**](docs/accuracy-test.md) | A program that checks whether an emulator or FPGA core behaves exactly like a Mindset: every test, where its answer comes from, and the results so far |

<a id="build-repair-and-preserve"></a>

### Own, repair and build

For owners of a real Mindset, its disks and its cartridges.

| Document | Contents |
| :--- | :--- |
| [**You Found a Mindset**](docs/found-a-mindset.md) | Start here with an old machine: look inside, check the power supply, first start, save the disks, test it, and which finds are rare |
| [**Repair Guide**](docs/repair-guide.md) | What to check when a Mindset does not start: voltages, what each error message means, which chip to suspect, and how to find a bad memory chip |
| [**Replacing the Power Supply**](docs/power-supply.md) | What it has to deliver, which modern ones could do it, and how to test one safely |
| [**A Replacement Keyboard**](docs/replacement-keyboard.md) | Use a PS/2 keyboard and mouse with an Arduino. Without a keyboard, a Mindset cannot be switched on |
| [**A Mouse or Joystick**](docs/mouse-and-joystick.md) | The sockets of the keyboard, a PS/2 mouse with an Arduino, and how to wire a joystick |
| [**Modern Screens and Drives**](docs/modern-screens-and-drives.md) | HDMI converters and other screens, USB floppy emulators, and the plugs they need |
| [**Floppy Preservation Guide**](docs/floppy-preservation.md) | How to copy old Mindset disks before they fail: what you need, reading, checking, damaged and copy-protected disks, putting several bad copies together, and writing a copy back to a real floppy |
| [**Resources, ROMs & Preservation**](docs/resources-and-preservation.md) | MAME & `Mindset_MiSTer` FPGA/Verilator ROM set (`boot.rom` assembly & CRC32s), complete Bitsavers `/pdf/mindset/` archive catalog, and community repositories |
| [**Cartridge Maker's Guide**](docs/cartridge-guide.md) | How to build a real cartridge: the 44-contact connector, which chips to use and how to wire them, battery-backed memory, board size, and what to check when it does not start |
| [**Module Maker's Guide**](docs/module-guide.md) | How to build your own plug-in module: the 36-pin connector, module IDs, ports, interrupts, and an example with lights and buttons |

### Help us

We have never tried anything on a real Mindset. You could be the first.

| Document | Contents |
| :--- | :--- |
| [**Help Us Test**](docs/help-us-test.md) | One short page for owners of a Mindset: download a disk, press six keys, send us the results |
| [**Testing on a Real Mindset**](docs/real-mindset-testing.md) | For owners of a Mindset: how to try the tools on the real machine, step by step from harmless to risky, and what to report |
| [**What We Still Don't Know**](docs/open-questions.md) | Every open question about the Mindset, what we have so far, and which test or measurement would answer it |

---

## Quick Hardware Specifications (M1001)

The complete list, with sources: [**Full Specifications**](docs/specifications.md).

| Subsystem | Specification |
| :--- | :--- |
| **CPU** | Intel **80186** @ **6.000 MHz** (12 MHz crystal ÷ 2) with integrated PIC, 3× 16-bit Timers (1.5 MHz), 2-channel DMA, and Chip-Select unit |
| **System RAM** | 32 KB on-board (`0x00000–0x07FFF`); expandable to **256 KB** (`0x00000–0x3FFFF`) via the stacked Expansion Unit (+224 KB), or up to **384 KB** with optional memory expansion |
| **Video RAM (VRAM)** | **32 KB** dual-ported frame buffer (`0xB8000–0xBFFFF`), organized as two 16 KB banks for double buffering or one 32 KB frame buffer (128 KB on Mindset II) |
| **System ROM (BIOS)** | **32 KB** (`0xF8000–0xFFFFF`), interleaved lo/hi EPROMs (`1.7_lo.u60` + `1.7_hi.u59`) |
| **Graphics Processors** | Custom VLSI **VDP** (Video Display Processor, `14.318181 MHz` dot clock) + Custom VLSI **GCP** (Graphics Co-Processor bus-master BitBLT engine) |
| **Graphics Modes** | Native: `320×200` (2, 4, or 16 colors), `640×200` (2 or 4 colors), `320×400` (4 colors, interlaced), `640×400` (2 colors, interlaced; [4 colors on a Mindset II](docs/graphics-vdp-gcp.md#640400-with-4-colors-on-the-mindset-ii)); IBM CGA-compatible 40/80-col text and `320×200×4` / `640×200×2` APA |
| **Color Palette** | 16 simultaneous colors chosen from a **512-color** (3-3-3 RGB) TV/analog palette or 16-color RGBI TTL monitor palette, with per-entry genlock key bit |
| **Video Outputs** | TTL RGB monitor (analog RGB on M1001-S/VS and Mindset II), NTSC Composite video, RF TV modulator, External Sync / Genlock port |
| **Sound** | On-board **Custom Sound Processor** (Intel `i8042` @ 12.000 MHz + 8-bit multiplying DAC): 4-voice Music, 3-voice SFX/Noise, 6-voice Max Voice, or direct See-Through DAC; expandable via optional **Stereo Sound Module** (up to 12 voices stereo) |
| **Auxiliary MCUs** | System Controller: Intel `i8042` @ `7.159091 MHz` (32 bytes of settings and clock, kept while the cord is in, front LEDs, module ID, keyboard RX); Keyboard Controller: Intel `i8749` @ `6.000 MHz` (84-key keyboard, mouse, joystick) |
| **Cartridge Slots** | Dual front-mounted locking slots (Left Cart 1: `0x80000–0x9FFFF`, Right Cart 2: `0xC0000–0xDFFFF`, up to 128 KB each) supporting ROM, battery-backed CMOS RAM, or hybrid ROM+NVRAM (e.g., Hard Disk BIOS v1.02) |
| **Expansion Unit & Storage** | Stacked unit adding 96 KB RAM, or up to 224 KB, Intel `i8272A` (µPD765A) FDC with 1 or 2 × 5.25" 360 KB floppy drives, plus 3 additional rear I/O slots (6 total: 3 on main unit + 3 on expansion unit) |
| **Rear I/O Modules** | Plug-in modules, detected at power-on by their Module ID (never plug one in while the computer is on): Stereo Sound (`0x13`), Printer (`0x70`), RS-232-C (`0x73`), 1200-baud Modem (`0x3F`), 300-baud Modem (`0x5F`), SASI Hard Disk Adapter (`0xEF`) |
| **Keyboard & Controllers** | Detached 84-key keyboard with 10 function keys and the power switch, on a 6-foot coiled cable; one connector on each side for a two-button mouse or a digital joystick |
| **Size & Weight** | System Unit 16.0 × 12.2 × 2.8 in (406 × 310 × 71 mm), 6 lb (2.7 kg); Expansion Unit 2.5 in (64 mm) high, 7.5 lb (3.4 kg) with one drive or 11 lb (5.0 kg) with two; keyboard 16.0 × 7.0 in, 3 lb (1.4 kg) |
| **Power** | 110 V AC, 60 Hz, 50 W |
| **Operating System** | **MS-DOS 2.0** (Mindset OEM), Mindset GW-BASIC (disk or ROM cartridge), compatible with ~80% of contemporary IBM PC software |

---

## Model Variants

| Model | Era | Key Differences |
| :--- | :---: | :--- |
| **M1001** (Mindset I) | 1984 | Original base system: 32–256 KB RAM (opt. 384 KB), 32 KB VRAM, 32 KB BIOS ROM, TTL RGB + composite + RF video (no genlock board installed despite rear Ext Sync connector) |
| **M1001-S** (*Professional Graphics System*) | 1984–85 | M1001 with **analog RGB** output replacing TTL RGB, enabling the full 512-color palette on analog RGB separate-sync monitors |
| **M1001-V** (*Video Production System / VPS*) | 1984–85 | M1001 with internal **Video Production Module** daughterboard (`M1011`) adding NTSC **genlock** and video overlay/keying onto external composite video (VCR/camera) |
| **M1001-VS** (*Professional Video Graphics System / PVGS*) | 1985 | Combines the M1001-V genlock/overlay daughterboard with the M1001-S analog RGB output |
| [**Mindset II**](docs/mindset-ii.md) (`M1500` / `M1000-II`) | 1986 | Expanded architecture: **512 KB system RAM** (via mandatory memory cartridge), **128 KB VRAM**, **40 KB ROM** (BIOS v2.10), analog RGB, primary `640×400` 4-color double-buffered graphics, `M1011` genlock video production |
| **M3000** | 1987 | Grey rack-mounted broadcast/professional video workstation with internal SCSI hard drive and Mindset II-class video capabilities |

---

## Primary Sources & Attribution

This documentation synthesizes information from primary historical documentation and modern reverse-engineering / preservation projects:

- **Mindset Corporation**, *Mindset Software Developers Guide* (1984) & Bitsavers `/pdf/mindset/` archive
- [**thePublicer/Mindset_MiSTer**](https://github.com/thePublicer/Mindset_MiSTer) — Cycle-accurate SystemVerilog FPGA core & Verilator simulator (referencing MAME's `src/mame/misc/mindset.cpp` driver and Mindset SASI/RS-232 schematics)
- [**thePublicer/mindset-c**](https://github.com/thePublicer/mindset-c) (fork of `tschak909/mindset-c`) — OpenWatcom C bindings for Mindset ROM BIOS (`libmindset_gfx`, `libmindset_rs232`) and reference PDF/ROM/schematic materials
- [**tschak909/mindset-examples**](https://github.com/tschak909/mindset-examples) — Practical C example programs for the Mindset Graphics Computer
