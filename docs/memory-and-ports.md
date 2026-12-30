# Memory and Port Map

[← Back to README](../README.md)

Every address of the Mindset on one page, to look things up. What the parts do and why is in [Hardware Architecture](hardware-architecture.md).

| Looking for | Go to |
| :--- | :--- |
| An address in memory | [Memory](#memory) |
| Something the BIOS remembers | [BIOS Data at 0040h](#bios-data-at-0040h) |
| A port from `8000h` | [Mindset Ports](#mindset-ports) |
| A port from `FF00h` | [Processor Ports](#processor-ports) |
| A port below `8000h` | [IBM PC Ports](#ibm-pc-ports) |
| An interrupt | [Hardware Interrupts](#hardware-interrupts) |

**How to read it:** all numbers are hexadecimal. **R** is read, **W** is write. **I** is the Mindset of 1984 with BIOS 1.07, **II** the Mindset II with BIOS 2.10.

---

## Memory

| Segment | Addresses | Size | What is there |
| :--- | :--- | ---: | :--- |
| `0000` | `00000–003FF` | 1 KB | Interrupt vectors, 4 bytes each |
| `0040` | `00400–004FF` | 256 | [BIOS data](#bios-data-at-0040h) |
| `0050` | `00500–07FFF` | 31 KB | Free memory in the main unit. MS-DOS starts here |
| `0800` | `08000–3FFFF` | 224 KB | Memory of the Expansion Unit, up to 256 KB in all |
| `4000` | `40000–5FFFF` | 128 KB | Mindset I: with a memory module (384 KB). Mindset II: always there |
| `6000` | `60000–7FFFF` | 128 KB | Mindset II only (512 KB) |
| `8000` | `80000–9FFFF` | 128 KB | **Cartridge slot 1** (left). The hard disk cartridge has its own memory at `90000` |
| `A000` | `A0000–B7FFF` | 96 KB | I: nothing. II: more screen memory |
| `B800` | `B8000–BFFFF` | 32 KB | **Screen memory**. The BIOS needs its end, see below |
| `C000` | `C0000–DFFFF` | 128 KB | **Cartridge slot 2** (right). A RAM cartridge is usually here |
| `E000` | `E0000–EFFFF` | 64 KB | Nothing |
| `F000` | `F0000–F7FFF` | 32 KB | I: nothing. II: BIOS |
| `F800` | `F8000–FFFFF` | 32 KB | I: BIOS. II: the rest of the BIOS, with `F9000–FEFFF` empty. The processor starts at `FFFF0` |

Empty addresses read as `FF` in Mindset_Rust.

### Screen Memory

| Address | What is there |
| :--- | :--- |
| `B800:0000–3E7F` | First 16,000 bytes: picture 1 in 16,000-byte modes |
| `B800:3E80–7CFF` | Second 16,000 bytes: picture 2, or the rest of a 32,000-byte picture |
| `B800:7D00–7FFF` | **Keep off.** Work area of the BIOS |
| `B800:7D74–7D7B` | In it: the [mailbox of the graphics chip](graphics-vdp-gcp.md#hardware-mailbox-0xbfd740xbfd7b) |

The CGA modes of PC programs put even lines at `B800:0000` and odd lines at `B800:2000`. Text is at `B800:0000`, two bytes for each character. How pixels are packed: [Packed-Pixel Graphics](graphics-packed-pixel.md).

### Useful Fixed Places

| Address | What is there |
| :--- | :--- |
| `F000:FA6E` | The 8×8 font, 128 characters, as on a PC |
| `FFFF:000E` | Type of the computer: `FF` on I, `08` on II |
| `0000:03B8`, `0000:03BC` | Vectors of the Mindset's own BIOS calls, `INT EEh` and `INT EFh` |

---

## BIOS Data at 0040h

Mostly the same as on an IBM PC. Rows marked with **M** are the Mindset's own.

| Offset | Size | Contents |
| :--- | ---: | :--- |
| `00–07` | 8 | Ports of `COM1` to `COM4` |
| `08–0F` | 8 | Ports of `LPT1` to `LPT4` |
| `10` | 2 | Equipment list, for `INT 11h`. [`SETEQUIP`](pc-compatibility.md#if-a-pc-program-will-not-run) changes it |
| `12` | 1 | **M** Flags of the BIOS for the screen |
| `13` | 2 | Memory in KB, for `INT 12h`: `0100` is 256 KB |
| `15` | 2 | **M** Flags of the BIOS for the screen and its two pictures |
| `17` | 2 | `Shift`, `Ctrl`, `Alt` and `Caps Lock` |
| `19` | 1 | Number being typed with `Alt` |
| `1A` | 2 | Next key to read |
| `1C` | 2 | Place for the next key |
| `1E–3D` | 32 | Keys waiting. During the start, the word at `1E` collects [failed tests](bios-walkthrough.md) |
| `3E–48` | 11 | Floppy drives: motor, result of the last command |
| `49` | 1 | PC screen mode |
| `4A` | 1 | Characters in a line: 40 or 80 |
| `4B` | 1 | 0 in BIOS 2.10, as on a PC. **M** In 1.07 the Mindset screen mode, 0 to 6, as `INT EFh`, `AH=01h` reports it. A [PC program](pc-compatibility.md#what-is-different) that reads both bytes as one number gets it wrong, unless the BIOS has the [`columns` patch](../tools/guides/bios-and-testing.md#bios) |
| `4C` | 2 | Bytes in one text page |
| `4E` | 2 | Start of the page on the screen |
| `50–5F` | 16 | Cursor position on each page: column, then line |
| `60` | 2 | Shape of the cursor |
| `62` | 1 | Page on the screen |
| `63` | 2 | `03D4`, the port of a CGA card |
| `65`, `66` | 2 | Last values for the CGA's mode and color |
| `6C` | 4 | Clock ticks since midnight, 18.2 a second |
| `70` | 1 | 1 after midnight has passed |
| `71` | 1 | Bit 7: `Break` was pressed |
| `72` | 2 | `1234` for a warm start. The Mindset [runs all tests anyway](bios-walkthrough.md#restarting) |
| `74` | 1 | II: result of the last hard disk command |
| `75` | 1 | II: hard disk drives |
| `76` | 2 | II: port of the hard disk module, or `FFFF` for none |

---

## Mindset Ports

Chips with 8 bits use only even ports: the next register is 2 higher, not 1.

| Port | | Bits | What it does |
| :--- | :---: | ---: | :--- |
| `8040` | R | 16 | Next caught access to a PC port. The BIOS lets DMA channel 1 read it |
| `8044` | W | | Catch accesses to PC ports |
| `8048` | R | | Clear the interrupt of a caught access |
| `804C` | R | | Stop catching. **Do this before you use DMA channel 1 yourself**, and write to `8044` afterwards |
| `8050` | W | 8 | Floppy: bit 0 drive (0 is A), bit 1 motor, bit 2 reset |
| `8054` | R/W | 8 | Floppy: data for DMA channel 1 |
| `8058` | W | 16 | Floppy: number of bytes to transfer, less 1 |
| `805C` | R | | Clear the floppy's interrupt |
| `8060` | R | 8 | Floppy controller 8272A: status |
| `8062` | R/W | 8 | Floppy controller 8272A: commands and results |
| `8080–80BF` | R/W | 8 | **Module 0**, main unit. Usually the Stereo Module |
| `80C0–80FF` | R/W | 8 | **Module 1**, main unit. Usually RS-232 |
| `8100–813F` | R/W | 8 | **Module 2**, main unit. Usually the hard disk |
| `8140–817F` | R/W | 8 | **Module 3**, Expansion Unit |
| `8180–81BF` | R/W | 8 | **Module 4**, Expansion Unit |
| `81C0–81FF` | R/W | 8 | **Module 5**, Expansion Unit |
| `8200` | W | 8 | II: which 64 KB of the video memory the display reads. 1 = from `B0000h`, as usual, 0 = from `A0000h`. Change it with [`INT EEh`, `AH=42h`](graphics-vdp-gcp.md#640400-with-4-colors-on-the-mindset-ii). Not checked on a real one, and [a drawing](mindset-ii.md#a-schematic-changed-by-hand) does it differently |
| `8280` | R/W | 8 | [System MCU](peripherals-and-storage.md): data (clock, settings, keyboard, lights) |
| `8282` | R/W | 8 | System MCU: status when read, command when written |
| `82A0` | R/W | 8 | [Sound chip](sound-processor.md): data |
| `82A2` | R/W | 8 | Sound chip: status when read, command when written |
| `82C0` | R | 8 | II: the BIOS looks at bit 0 in every frame. Meaning not known. [Spare](#what-the-schematic-says) on the first Mindset |
| `82E0` | W | 8 | II: the BIOS writes here if bit 0 of `82C0` is 1. Probably clears it. Spare on the first Mindset |
| `8300` | W | 16 | [Graphics chip](graphics-vdp-gcp.md#graphics-co-processor-gcp-hardware-blitter): start the job in the mailbox |
| `8320` | R/W | 16 | [Display chip](graphics-vdp-gcp.md#video-display-processor-vdp-hardware-registers): the register chosen at `8322` |
| `8322` | R/W | 16 | Display chip: mode, picture 1 or 2, chosen register |
| `8340` | W | | Clear the graphics chip's interrupt |

**Modules:** each has 64 ports. Reading one while the System MCU asks for identification gives the module's number instead, so use `INT EEh` with `AH=20h`. The numbers and registers are in [Peripherals and Storage](peripherals-and-storage.md#rear-plug-in-io-module-bus).

### What the Schematic Says

Sheet `cpu_23.tif` of the [CPU schematics](resources-and-preservation.md#bitsavers-subdirectories-schematics-firmware-photos--hardware) has a list of all ports. It agrees with the table above and calls these ranges **spare**: `8000–803E`, `82C0–82DE` and `82E0–82FE`. The decoder has outputs for the last two, but no wire leaves them.

The processor also has a select line for `8200–827F` (`PCS4`). It is not connected, and the list of ports leaves this range out. So the first Mindset has nothing at `8200`, `82C0` and `82E0`. BIOS 2.10 uses all three, so the Mindset II must have more there.

### Modules in Detail

| Module | Port, from the module's first | |
| :--- | :--- | :--- |
| **RS-232** (`73`) | `+0` data, `+2` interrupts on, `+4` which interrupt, `+6` line, `+8` modem lines, `+A` line status, `+C` modem status | An 8250 chip with a 1.5 MHz clock |
| **Stereo** (`13`) | `+0` data, `+2` status and command | A second sound chip |
| **Hard disk** (`6F`) | `+00` clear, `+10` reset and status, `+20` select and drive type, `+30` data | [Details](peripherals-and-storage.md#sasi-adapter-register-map-0x81000x813f-reg_sel--addr54) |

---

## Processor Ports

The 80186 has its own timers, DMA and interrupt controller. All are 16 bits wide.

| Port | What it does |
| :--- | :--- |
| `FF22` | End of interrupt. The BIOS writes the interrupt's number |
| `FF24`, `FF26` | Poll, poll status |
| `FF28` | Interrupts to hold back, one bit each |
| `FF2A` | Lowest priority that gets through |
| `FF2C` | Interrupts being served |
| `FF2E` | Interrupts waiting |
| `FF30` | Interrupt status |
| `FF32` | Timer interrupts |
| `FF34`, `FF36` | DMA 0 and DMA 1 interrupts |
| `FF38`, `FF3A`, `FF3C`, `FF3E` | `INT0`, `INT1`, `INT2`, `INT3` |
| `FF50`, `FF52`, `FF54`, `FF56` | Timer 0: count, limit A, limit B, control |
| `FF58`, `FF5A`, `FF5C`, `FF5E` | Timer 1: the same |
| `FF60`, `FF62`, `FF66` | Timer 2: count, limit, control |
| `FFA0` to `FFA8` | Chip selects: memory areas and wait states |
| `FFC0` to `FFCA` | DMA 0: source (2 words), destination (2 words), count, control |
| `FFD0` to `FFDA` | DMA 1: the same |
| `FFFE` | Where these ports are |

Timers count at 1.5 MHz. **Timer 0 is the system clock.** **Timer 2 and DMA 0 refresh the memory:** leave them alone, or the memory forgets.

---

## IBM PC Ports

There are no chips here. The BIOS answers for some of them, which is [slow](pc-compatibility.md#ports). All others read as 0.

| Ports | Device on a PC | |
| :--- | :--- | :---: |
| `20` | Interrupt controller | W |
| `40`, `42`, `43` | Timer | W |
| `60` | Keyboard | R |
| `61` | Speaker | R/W |
| `201` | Joystick, always `F0` | R |
| `278–27A`, `378–37A`, `3BC–3BE` | Printer: data W, status R, control W | |
| `2F8–2FF`, `3F8–3FF` | Serial port | R/W |
| `3D4`, `3D5` | CGA registers | W, R/W |
| `3D8`, `3D9` | CGA mode and color | W |
| `3DA` | CGA status | R |

---

## Hardware Interrupts

| Number | Vector at | From | Used for |
| :--- | :--- | :--- | :--- |
| `02` | `0000:0008` | NMI | Reading PC ports |
| `08` | `0000:0020` | Timer 0 | Clock, 18.2 times a second |
| `0A` | `0000:0028` | DMA 0 | Memory refresh |
| `0B` | `0000:002C` | DMA 1 | Not used by the BIOS |
| `0C` | `0000:0030` | `INT0` | Floppy, modules, caught PC ports |
| `0D` | `0000:0034` | `INT1` | End of the picture (late) |
| `0E` | `0000:0038` | `INT2` | A chosen line of the picture |
| `0F` | `0000:003C` | `INT3` | System MCU (keyboard, mouse, clock), graphics chip |

To call the BIOS, see the [ROM BIOS Reference](bios-reference.md).

---

## What Has Been Tested

| How | What |
| :--- | :--- |
| **Read from both BIOS versions** | The disassembled code was searched for its ports from `8000h` and its data at `0040h`. Every port that it uses is in the tables |
| **Compared with [Mindset_Rust](emulator-guide.md#mindset_rust)** | The memory areas and the Mindset ports, except `82C0` and `82E0`, which only BIOS 2.10 uses. The emulator does not know these two. It has known `8200` since version 0.1.7 |
| **Seen in Mindset_Rust** | The data at `0040h` under MS-DOS on both versions |
| **From the 80186 manual** | `FF24`, `FF26`, `FF2E`, `FF36`, `FF54`, `FF5C` and `FFFE`, which the BIOS does not use |
| **Read from the schematic** | The ports from `8000` to `833E` and the processor's select lines, on the drawing of the first Mindset |
| **Not known** | What `82C0` and `82E0` belong to |
| **Not tested** | A real Mindset |

## See Also

- [Hardware Architecture](hardware-architecture.md)
- [ROM BIOS Reference](bios-reference.md)
- [Full Specifications](specifications.md)
