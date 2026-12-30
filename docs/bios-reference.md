# ROM BIOS Reference

[← Back to README](../README.md)

The 32 KB Mindset System ROM (`0xF8000–0xFFFFF`, BIOS v1.7) provides both **IBM PC-compatible BIOS services** (`INT 05h–1Fh`) and **Mindset-native services** via two dedicated software interrupts:

- **`INT EEh`**: General Mindset-native BIOS (display device/sync/position, Real-Time Clock, ROM/RAM cartridges, joystick/mouse, module IDs, power/LEDs/beeper, Custom Sound Processor, buffered RS-232-C, system timer)
- **`INT EFh`**: Mindset-native Graphics & GCP Blitter API (display modes, 16-color palette, double buffering, BitBLT copy/fill/points/lines/polygons/ellipses/strings, clipping, collision detection, VBlank/scanline ISRs)

---

## System Interrupt Vector Table

From *Mindset Software Developers Guide* (Table 2-1 & Table 3-1):

| Vector | Category | 80186 / Hardware Source | Mindset BIOS Assignment | Priority (0=High) |
| :---: | :--- | :--- | :--- | :---: |
| `00h` | CPU Exception | Divide Error | Dummy `IRET` | — |
| `01h` | CPU Exception | Single Step | Dummy `IRET` | — |
| `02h` | CPU Exception | NMI | **PC port reads** (I/O trap; see [Emulated IBM PC Ports](#emulated-ibm-pc-ports)) | — |
| `03h` | CPU Exception | Breakpoint | Dummy `IRET` | — |
| `04h` | CPU Exception | `INTO` Overflow | Dummy `IRET` | — |
| `05h` | Exception / BIOS | 80186 `BOUND` Exception | **Print Screen** *(conflict if using `BOUND`!)* | — |
| `06h` | CPU Exception | Unused Opcode | Dummy `IRET` | — |
| `07h` | CPU Exception | `ESC` Opcode | Dummy `IRET` | — |
| `08h` | Hardware IRQ | 80186 Timer 0 | **System Timer Interrupt** (18.2 times a second, as on a PC; `INT EEh`, `AH=34h` changes it) | 4 |
| `09h` | Software | Issued by the `INT 0Fh` handler | **Keyboard byte received** (the guide calls it reserved) | — |
| `0Ah` | Hardware IRQ | 80186 DMA 0 | **Refresh Interrupt** | 1 |
| `0Bh` | Hardware IRQ | 80186 DMA 1 | Dummy `IRET` | — |
| `0Ch` | Hardware IRQ | 80186 `INT0` | **Module IRQ** (FDC, I/O Trap, RS-232, Expansion) | 3 |
| `0Dh` | Hardware IRQ | 80186 `INT1` | **Late VBLANK (Flyback) Interrupt** | 5 |
| `0Eh` | Hardware IRQ | 80186 `INT2` | **Display Interrupt** (programmable scanline) | 6 |
| `0Fh` | Hardware IRQ | 80186 `INT3` | **Keyboard / System MCU / GCP** | 2 |
| `10h` | IBM BIOS | Software | Video I/O | — |
| `11h` | IBM BIOS | Software | Equipment Check | — |
| `12h` | IBM BIOS | Software | Memory Size Check | — |
| `13h` | IBM BIOS | Software | Diskette (and Hard Disk v1.02) I/O | — |
| `14h` | IBM BIOS | Software | RS-232-C I/O | — |
| `15h` | IBM BIOS | Software | Dummy `IRET` (no cassette) | — |
| `16h` | IBM BIOS | Software | Keyboard I/O | — |
| `17h` | IBM BIOS | Software | Printer I/O | — |
| `18h` | IBM BIOS | Software | Dummy `IRET` (no ROM Cassette BASIC) | — |
| `19h` | IBM BIOS | Software | **Cartridge & Disk System Bootstrap** | — |
| `1Ah` | IBM BIOS | Software | Time-of-Day | — |
| `1Bh` | User Hook | Software | Keyboard Break | — |
| `1Ch` | User Hook | Software | Timer Tick | — |
| `1Dh` | Table Ptr | Data | Video Initialization Parameters | — |
| `1Eh` | Table Ptr | Data | Diskette Parameters | — |
| `1Fh` | Table Ptr | Data | Video Alternate Characters (`128–255`; Mindset supplies built-in ROM chars if null) | — |
| `E0h–EDh` | Mindset | Reserved | Reserved for Mindset use | — |
| **`EEh`** | **Mindset** | **Software** | **Mindset-Unique General BIOS** | — |
| **`EFh`** | **Mindset** | **Software** | **Mindset-Native Graphics & GCP BIOS** | — |

---

## Key IBM PC Compatibility Differences

The [PC Compatibility Guide](pc-compatibility.md) covers this from the point of view of a PC program.

1. **`INT 05h` vs. 80186 `BOUND`**: On the 80186, vector `05h` is triggered by an out-of-range `BOUND` instruction; programs using `BOUND` must replace the Print Screen vector.
2. **Keyboard (`INT 09h`)**: The keyboard's hardware interrupt is **`INT 0Fh`** (`INT3`, System `i8042` MCU), but its BIOS handler then issues a software `INT 09h` for every byte received, so PC programs that hook `INT 09h` are called and can read the scan code from port `60h` ([emulated](#emulated-ibm-pc-ports)). Two differences: joystick and mouse movement arrives there too, as a `6xh` byte followed by four more (pass these on to the old handler, or use the [`joystick` patch](../tools/guides/bios-and-testing.md#bios)), and a Mindset program should prefer `INT 16h`.
3. **Character Modes (`INT 10h`)**: 2 colors only (foreground/background; blink and reverse video work, 16-color/intensity attributes do not); half the CGA page count (**4 pages** in 40-col, **2 pages** in 80-col); `WRITE TELETYPE` (`AH=0Eh`) honors the page in `BH` even if it is not the active page.
4. **Interlaced Graphics Text**: In 400-line interlaced graphics modes, BIOS characters are **16 scanlines tall** instead of 8.
5. **Vectors `0Ah–0Dh`**: Dedicated to 80186 DMA0, DMA1, `INT0`, and `INT1`.
6. **User Callback Calling Convention (`FAR CALL` / `RETF`)**: All user-registered Mindset BIOS callbacks (Display Interrupt `EFh/0Fh`, Collision/Clip/Done `EFh/16h`, RTC Alarm `EEh/12h`, Module Interrupt `EEh/33h`) are invoked by the BIOS using a **`FAR CALL`** — user handlers **MUST terminate with `RETF` (not `IRET`)** and **MUST be cleared to `0000:0000` before program exit**.

---

## Emulated IBM PC Ports

Accesses to ports `0000h–7FFFh` are trapped and the BIOS imitates the PC hardware in software ([I/O trap](hardware-architecture.md)). It handles only these ports:

| Ports | PC device | Read | Write |
| :--- | :--- | :---: | :---: |
| `20h` | Interrupt controller | — | ✓ |
| `40h`, `42h`, `43h` | Timer | — | ✓ |
| `60h` | Keyboard scan code | ✓ | — |
| `61h` | Speaker control | ✓ | ✓ |
| `201h` | Joystick (always reads `F0h`) | ✓ | — |
| `278h`, `378h`, `3BCh` | Printer data | — | ✓ |
| `279h`, `379h`, `3BDh` | Printer status | ✓ | — |
| `27Ah`, `37Ah`, `3BEh` | Printer control | — | ✓ |
| `2F8h–2FFh`, `3F8h–3FFh` | Serial | ✓ | ✓ |
| `3D4h` | CGA register select | — | ✓ |
| `3D5h` | CGA register data | ✓ | ✓ |
| `3D8h`, `3D9h` | CGA mode, color | — | ✓ |
| `3DAh` | CGA status | ✓ | — |

Writes are serviced from `INT 0Ch`. **Reads use the NMI (`INT 02h`)**: [the schematic](schematics.md#reading-a-pc-port) shows the circuit that raises it. Its BIOS handler clears the trap, imitates the port and returns the value in `AX`, while the `INT 0Ch` handler discards it. An NMI also works with interrupts off, which a read inside an interrupt handler needs. The BIOS code and the drawing agree. It has not been checked on a real machine. Mindset_Rust has this NMI since commit `031cf64` (December 2026). Older versions and Mindset_MiSTer do not, so PC port reads return 0 there.


Two flaws, found by reading the code and running [Flight Simulator](pc-compatibility.md#why-flight-simulator-does-not-run) in Mindset_Rust:

- **Port accesses cannot be nested** (1.07 and 2.10). The handler runs with interrupts on. If another interrupt handler uses a PC port meanwhile, the BIOS neither finds nor clears the second request. Then `INT 0Ch` repeats forever, or PC ports simply stop working.
- **Changing the mode through port `3D8h` can hang** (2.10). The BIOS waits for a screen interrupt from inside `INT 0Ch`, which keeps lower-priority interrupts such as the screen's waiting.

The [`ports` patch](../tools/guides/bios-and-testing.md#bios) for your own ROM fixes both.

A write to port `20h` during a floppy operation is lost, because the drive then uses the DMA channel that catches port writes. [`pcload.asm`](../tools/examples/pcload.asm) shows a way around all three problems.

---

## BIOS Checksum

At power-on the BIOS adds up all of its 16-bit words and stops with `System ROM Test Failed` unless the total is `0000h`. The last word of the ROM is unused and can be set to make the total right.

---

## `INT EFh` — Mindset-Native Graphics & GCP API

Select function in register `AH`:

| `AH` (Hex) | Dec | Command | Key Inputs & Outputs |
| :---: | :---: | :--- | :--- |
| `00h` | 0 | **Set Screen Mode** | `AL` = mode `0–6` (`0`=320×200×2, `1`=320×200×4, `2`=320×200×16, `3`=640×200×2, `4`=640×200×4, `5`=320×400×4i, `6`=640×400×2i). Clears VRAM, sets FB1 as dest, resets write mask `0xFFFF`, transfer mode opaque/COPY, clip rect = full screen. **Afterwards color 0 is black and all others are white:** set your colors with `0Ah` |
| `01h` | 1 | **Get Screen Mode** | Out: `AL` = mode, `BX` = video flags (bit 3=double-buf, 6=interlaced, 8=ext sync, 9=genlock, 10=FB2 active, 14=TV, 15=B&W TV), `CX` = bits per pixel |
| `02h` | 2 | **Set Transfer Mode** | `BH` = visibility (`0` opaque, `1` transparent — skips all-zero source pixels), `BL` = ROP `0–7` (`0` COPY, `1` AND, `2` OR, `3` XOR, `4` ~COPY, `5` ~AND, `6` ~OR, `7` ~XOR) |
| `03h` | 3 | **Get Transfer Mode** | Out: `BH` = visibility, `BL` = ROP |
| `04h` | 4 | **Set Destination Buffer** | `CX` = width (bytes, even), `DX` = height (lines), `ES:BX` = word-aligned buffer ptr. Resets clip rect to buffer bounds |
| `05h` | 5 | **Get Destination Buffer** | Out: `CX` = width, `DX` = height, `ES:BX` = buffer ptr |
| `06h` | 6 | **Set Write Mask** | `BX` = 16-bit write mask (`1` = allow dest bit write, `0` = protect) |
| `07h` | 7 | **Get Write Mask** | Out: `BX` = current 16-bit write mask |
| `08h` | 8 | **BLT Copy** | `AL` = BLT ID, `CX` = count `N`, `DX` = [direction](#direction-of-a-copy), bit 4 = fast BLT, `SI` = X-origin, `DI` = Y-origin, `ES:BX` → array of 20-byte parameter blocks (linked list: 22 bytes) |
| `09h` | 9 | **BLT Copy Word** | `AL` = BLT ID, `CX` = count `N`, `SI` = X-origin, `DI` = Y-origin, `ES:BX` → 10-byte blocks `{pattern, x, y, width, height}` |
| `0Ah` | 10 | **Set Palette** | `AL` = border color index (`0–15`), `CX` = count (`0–16`), `DX` = start index (`0–15`), `ES:BX` → 16-bit dual Monitor/TV palette words |
| `0Bh` | 11 | **Get Palette** | `CX` = count, `DX` = start index, `ES:BX` → output buffer; Out: `AL` = border index |
| `0Ch` | 12 | **BLT Polypoint** | `AL` = BLT ID, `CX` = count `N`, `DH` = color, `SI`/`DI` = origin, `ES:BX` → 4-byte `{x, y}` points |
| `0Dh` | 13 | **BLT Polyline** | `AL` = BLT ID, `CX` = count `N`, `DH` = color, `DL` = `0` joins all points, `1` draws a line for each pair, `SI`/`DI` = origin, `ES:BX` → 4-byte `{x, y}` coordinates |
| `0Eh` | 14 | **Get Buffer Info** | Out: `BX` = FB1 segment, `DX` = FB2 segment, `CX` = size in bytes of each buffer. BIOS 1.07: `B800h`, `BBE8h`, `3E80h` (single-buffer modes use `2 × CX` at `BX:0`). BIOS 2.10: `B800h`, `B000h`, `7D00h`. The answer is the same in all modes |
| `0Fh` | 15 | **Set Display Int Address** | `ES:BX` = `FAR` ISR pointer (`0:0` to disable). Must return with `RETF`. Called 60 times a second. BIOS 1.07 **only calls it in graphics modes**, BIOS 2.10 in character modes too |
| `10h` | 16 | **Get Display Int Address** | Out: `ES:BX` = current display ISR pointer |
| `11h` | 17 | **Switch Active Buffer** | Flips displayed/hidden frame buffers on next late VBlank (double-buffered modes only) |
| `12h` | 18 | **Set Collision Pattern** | `AL` = `0`: a collision is a pixel **with** this color; any other value: a pixel with **another** color. `BL` = pixel pattern, `BH` = the bits that count (`0` = ignore bit) |
| `13h` | 19 | **Get Collision Pattern** | Out: `AL` = `0` or `1`, `BL` = pattern, `BH` = mask |
| `14h` | 20 | **Set Clip Rectangle** | `SI` = X-left, `DI` = X-right, `CX` = Y-top, `DX` = Y-bottom (inclusive pixels) |
| `15h` | 21 | **Get Clip Rectangle** | Out: `SI` = left, `DI` = right, `CX` = top, `DX` = bottom |
| `16h` | 22 | **Set Collision/Clip/Done Detect** | `AL` = enable flags (bit 0=clip, 1=collision, 2=GCP-done), `ES:BX` = `FAR` ISR (`0:0` for polling via `18h`). The ISR receives `AL`=ID, `CX`=group number (from 1), `AH` bit 3=clip, 4=collision, 6=done, and returns with `RETF`. A clip gives a call of its own, before the one for done |
| `17h` | 23 | **Get Collision/Clip/Done Detect** | Out: `AL` = flags, `ES:BX` = ISR pointer |
| `18h` | 24 | **GCP Wait** | Blocks until GCP idle; Out: `AL` = BLT ID, `BX` = 16-bit collision mask, `CX` = 16-bit clip mask (1 bit per group for `N ≤ 16`) |
| `19h` | 25 | **BLT Polygon** | `AL` = BLT ID, `CX` = vertex count, `DL` = color of the dots where `x+y` is odd, `DH` = where it is even. For two different colors give each as one digit, `0Eh` and not `EEh`: the BIOS mixes the upper digits, `SI`/`DI` = origin, `ES:BX` → `{x, y}` vertices |
| `1Ah` | 26 | **BLT Filled Ellipses** | `AL` = BLT ID, `CX` = count, `DL`/`DH` = colors, as for `19h`, `SI`/`DI` = origin, `ES:BX` → 16-byte ellipse/sector blocks |
| `1Bh` | 27 | **BLT Hollow Ellipses** | Same as `1Ah` for outlines/arcs (`DH` = color, `DL` ignored) |
| `1Ch` | 28 | **Save GCP** | `AL` = `1` to save state to `ES:BX`, `0` to query required byte size; Out: `AX` = state size in bytes (72). `CX` does not change |
| `1Dh` | 29 | **Restore GCP** | `ES:BX` = saved GCP state buffer |
| `1Eh` | 30 | **Fill Dest Buffer** | `BX` = 16-bit fill word (fills entire dest buffer fast, ignoring transfer mode & clip rect) |
| `1Fh` | 31 | **Set Font Pointer** | `ES:BX` → [Font descriptor](graphics-vdp-gcp.md#font-descriptor) (fixed or proportional, nominal W/H, bitmap width/ptr, first/last ASCII) |
| `20h` | 32 | **Get Font Pointer** | Out: `ES:BX` → current font descriptor |
| `21h` | 33 | **BLT String** | Set a font first (`1Fh`), or nothing appears. `AL` = BLT ID, `CH` = string count, `CL` = characters to skip at the start of each string, `DL` = color (repeated through the byte, e.g. `0xEE`), `DH` = direction (`0` L→R, `1` R→L, `2` T→B, `3` B→T; x and y are where the first character goes), `SI`/`DI` = origin, `ES:BX` → 10-byte string descriptor blocks |
| `22h` | 34 | **Set Param Block Mode** | `AL` = `0` contiguous array, `1` linked list: after each block comes a word with the offset of the next one, `0xFFFF` = the last |
| `23h` | 35 | **Get Param Block Mode** | Out: `AL` = `0` contiguous, `1` linked list |
| `24h` | 36 | **Get GCP Status** | Out: `BX` = status (bit 0=GCP idle, bit 1=system, bit 2=collision detected) |
| `25h` | 37 | **Get Char Bitmap Address** | Out: `ES` = segment, `SI` = offset of ASCII `0–127`, `DI` = offset of ASCII `128–255` |
| `26h` | 38 | **Get BLT Memory Bounds** | Out: `AL` = all-memory flag, `SI` = first segment, `DI` = last segment available to GCP. Always `0`, `0000h` and `FFFFh` |

### Direction of a Copy

For `08h`, when the picture and its new place overlap in the same buffer. Moving up or to the left needs nothing special.

| `DX` | Copies | Use it to move |
| :---: | :--- | :--- |
| `0` | From the top left | Up, left, and all copies that do not overlap |
| `3` | From the bottom | Down |
| `0Ch` (12) | From the right | To the right |

- Add `10h` for a fast BLT.
- Bit 0 is the direction for the picture, bit 1 for the screen. One of them alone (`1` or `2`) turns the picture upside down.
- Bits 2 and 3 alone (`4`, `8`) do not mirror a picture. They leave the pixels inside each word as they are, and the BIOS versions differ.
- **Do not use `0Fh`:** BIOS 1.07 copies the wrong lines. BIOS 2.10 does it right. To move down and to the right, `3` is enough.

### What Was Tried

Every call in this table was tried in Mindset_Rust on BIOS 1.07 and 2.10, on 29 December 2026. Nothing was tried on a real Mindset. Mistakes that were in this table until then:

- `0Ch`, `0Dh`: `DH` and `DL` were the wrong way round
- `0Eh`: The other address on a Mindset II was missing
- `0Fh`: BIOS 2.10 calls the routine in character modes too
- `12h`: `AL` was missing
- `1Ch`: The size is in `AX`, not `CX`
- `26h`: The segments are in `SI` and `DI`, not `BX` and `DX`

Short programs to copy: [BIOS Cookbook](bios-cookbook.md) in assembly, [C Cookbook](c-cookbook.md) in C.

A short version to print: [Quick Reference Card](https://thepublicer.github.io/mindset_computer_doc/docs/quick-reference.html).

---

## `INT EEh` — Mindset-Native General BIOS API

Select function in register `AH`:

| `AH` (Hex) | Category | Command | Summary |
| :---: | :--- | :--- | :--- |
| `00h` | Display / TTY | **Write TTY String** | Write `CX` chars at `ES:SI` from the cursor on, page `BH`. Control characters work. In character modes the text keeps the attribute that is on the screen; `BL` is the color in graphics modes |
| `01h` | Display / TTY | **Write TTY String w/ Attributes** | The same, with the attribute `BL` in character modes too (`70h` = reverse) |
| `02h` | Display | **Set Display Device** | `AL` bit 0: `0`=TV, `1`=Monitor; bit 1: `0`=Color TV, `1`=B&W TV; reloads palette |
| `03h` | Display | **Set Screen Position** | `AL` = `{Y[3:0], X[3:0]}` position within border (`0x00` top-left .. `0xFF` bottom-right) |
| `04h` | Display | **Get Screen Position** | Out: `AL` = `{Y[3:0], X[3:0]}` |
| `05h` | Display | **Set Cursor Shape** | `ES:SI` → 8-byte `8×8` bitmap XORed onto text cell (~4 Hz blink) |
| `06h` | Display | **Set Display Sync Features** | `AL` bit 0=Genlock enable, bit 2=Interlaced sync (200 lines doubled to 400), bit 3=Fixed phase |
| `07h` | Display | **Set Display Interrupt** | `AL` = scanline (`0–199`, default `199`); `BL` = diagnostic marker line enable |
| `08h` | RTC | **RT Clock Enable Wake-up/Alarm** | `AL` bit 1=wake-up enable (not tried), bit 2=alarm IRQ enable |
| `09h` | RTC | **RT Clock Get Wake-up/Alarm Status** | Out: `AL` = wake-up/alarm enable flags |
| `0Ah` | RTC | **RT Clock Set Status** | `AL` = `0` valid, `1` invalid |
| `0Bh` | RTC | **RT Clock Get Status** | Out: `AH` = `0` valid, `1` invalid (was unplugged / power fail) |
| `0Ch` | RTC | **RT Clock Read Time** | Out: `BL`=sec (`0–59`), `BH`=min (`0–59`), `CL`=hour (`0–23`) |
| `0Dh` | RTC | **RT Clock Set Time** | In: `BL`=sec, `BH`=min, `CL`=hour |
| `0Eh` | RTC | **RT Clock Read Date** | Out: `BL`=day-of-week (`1–7`), `BH`=day (`1–31`), `CL`=month (`1–12`), `CH`=year (`0–99`) |
| `0Fh` | RTC | **RT Clock Set Date** | In: `BL`=dow, `BH`=day, `CL`=month, `CH`=year |
| `10h` | RTC | **RT Clock Read Alarm** | Out: `BL`=sec, `BH`=min, `CL`=hour |
| `11h` | RTC | **RT Clock Set Alarm** | In: `BL`=sec, `BH`=min, `CL`=hour |
| `12h` | RTC | **RT Clock Set Int** | `ES:BX` = `FAR` alarm ISR (`0:0` disables; return via `RETF`). Set the time with `11h` and switch it on with `08h`, `AL` = `4` |
| `14h` | Cartridge | **ROM/RAM Cart Status** | `AL` = slot (`0` = 1, left; `1` = 2, right). Configures the hardware wait states: call it before you use a cartridge. Out: `ES` = segment, `AX` = `1` if the cartridge has a header (`CX` = flags, `SI` = size), `0` if not (`SI` = size found). [More](#files-on-a-ram-cartridge) |
| `15h` | Cartridge | **RAM Cart Format** | `AL` = slot, `BL` = blocks − 1, `BH` = files, `CX` = flags, `DX` = block size (128, 256 or 512), `SI` = size in 4 KB steps. **Erases the directory** |
| `16h` | Cartridge | **RAM Cart Get Entry** | `AL` = slot, `BH` = file (from 0), `ES:SI` → room for 20 bytes. Out: `AX` = `0`, or `1` if there is no such entry |
| `17h` | Cartridge | **RAM Cart Put Entry** | The same, writes bytes `0–17` from `ES:SI` |
| `18h` | Cartridge | **RAM Cart Read** | `AL` = slot, `BH` = file, `BL` = first block, `CL` = blocks, `ES:SI` → room. Out: `CX` = blocks read, `AX` = `0`, `1` no such file, `2` end of file |
| `19h` | Cartridge | **RAM Cart Write** | The same, writes from `ES:SI` and makes the file longer. Out: `CX` = blocks written, `AX` = `0`, `1` no such file, `3` cartridge full |
| `1Ah` | Cartridge | **RAM Cart Delete Block** | `AL` = slot, `BH` = file, `BL` = first block, `CL` = blocks (`0` = to the end). Later blocks move up. Out: `CX` = blocks deleted, `AX` as for `18h` |
| `1Fh` | Input | **Joystick / Mouse I/O** | Out: `AL`/`AH` = Port A/B active-low switches (`0`..`5`: U/D/L/R/B1/B2); `BX`/`CX` = Port A `dX`/`dY`; `DX`/`SI` = Port B `dX`/`dY`. With a mouse in the port, bits `0`–`3` carry its movement and are all `0` at rest, so do not read them as directions. Bit `4` is its left button and bit `5` the right one, `0` = pressed. [Keys can get lost](peripherals-and-storage.md#mouse--joystick-interfaces) while it moves |
| `20h` | System | **Get Module ID Table** | Out: `AX` = on-board CSP I/O addr (`0x8282`), `CX` = number of slots (always 6), `DX` = Slot 0 I/O base (`0x8080`), `ES:BX` → one byte for each slot, `0` = empty |
| `21h` | System | **Set Power Off** | Powers down the Mindset system (keeps RTC trickle charge active) |
| `22h` | System | **Set LEDs** | `AL` bit 0=Green LED, bit 1=Yellow LED (`1`=on, `0`=off) |
| `23h` | Printer | **Print String** | `CX` = length, `DX` = printer module (`0–2`; on BIOS 1.07 twice the number: `0`, `2`, `4`), `ES:SI` → string; Out: `AH` = `C8h`, also without a printer; `C9h` = the printer stayed busy. Ask `INT 17h`, `AH` = 2, for the real status |
| `24h` | Sound | **Set Sound Mode** | `AL` = CSP (`1`=on-board, `2`=stereo, `3`=both), `BL` = mode (`1`,`2`,`4`,`8`) |
| `25h` | Sound | **Set Sound Registers** | `AL` = CSP, `BX`/`CX` = update bitmasks, `ES:SI` → 26- or 52-byte register table |
| `26h` | Sound | **Sound Data** | Mode 4 direct DAC output: `AL` = CSP, `BL` = on-board byte, `BH` = stereo byte |
| `27h` | Sound | **Stereo Module Check** | Out: `AL` = `2` if Stereo Sound Module installed, `0` otherwise. `AH` changes too |
| `28h` | RS-232 | **Send Character** | `DX` = port, `AL` = char (waits if output buffer full) |
| `29h` | RS-232 | **Get Character** | `DX` = port; **waits** until there is one. Out: `AL` = char, `AH` = line status |
| `2Ah` | RS-232 | **Send String** | `DX` = port, `CX` = length, `ES:BX` → string |
| `2Bh` | RS-232 | **Get Buffer Status** | `DX` = port; Out: `AH` bit 0 = input buffer empty, bit 1 = output buffer full, `BX` = empty input space, `CX` = empty output space |
| `2Ch` | RS-232 | **Set Input Buffer** | `DX` = port, `CX` = size in words, `ES:BX` → word buffer (data + status per char). It holds one character less than its size |
| `2Dh` | RS-232 | **Set Output Buffer** | `DX` = port, `CX` = size in bytes, `ES:BX` → byte buffer |
| `2Eh` | RS-232 | **Set Comm Control** | `DX` = port, `AL` = DTR/RTS flags, `BL` = RX/TX interrupt enables |
| `2Fh` | RS-232 | **Get Comm Control** | `DX` = port; Out: `AL` = DTR/RTS, `BL` = RX/TX enables |
| `30h` | RS-232 | **Get Modem Status** | Out: `AH` = number of serial ports; `AL` bit 2 = module `5Fh` is there, its port in bits 3–4; bit 5 = module `3Fh`, its port in bits 6–7 |
| `31h` | RS-232 | **Set Comm Break** | `DX` = port, `AL` = break enable (`1` on, `0` off) |
| `32h` | System | **Set Auxiliary Output Port** | `AL` = `1` on / `0` off (external device control line). The chip's pin gets the opposite, and an inverter turns it around again for the socket. On [one drawing](mindset-ii.md#a-schematic-changed-by-hand) it chooses the half of the video memory that is shown |
| `33h` | System | **Set Module Int** | `ES:BX` = `FAR` ISR for expansion module IRQs (`0:0` disables; `RETF`) |
| `34h` | Timer | **Set System Timer Rate** | `CX` = number of 2.5 ms ticks per timer interrupt. The start value (18.2 a second) is close to 22 |
| `35h` | Timer | **Get System Timer Rate** | Out: `CX` = current 2.5 ms tick multiplier, rounded down: `21` before any change |
| `36h` | Beeper | **Enable/Disable Beeper** | `AL` = `1` enable, `0` disable |
| `37h` | Beeper | **Check Beeper Enable** | Out: `AL` = `1` enabled, `0` disabled. This is a setting of the user, so it can be `0` |
| `38h` | Beeper | **Set Beeper** | `AL` = `1` on, `0` off (if enabled) |

### Files on a RAM Cartridge

`15h` makes a header, a list of blocks and a directory. `16h` to `1Ah` then work with files, by number.

| `CX` for `15h` | Meaning |
| :---: | :--- |
| Bit 1 | RAM |
| Bit 5 | One wait state |
| Bit 8 | With files. Without it, only the first 8 bytes are written |

A directory entry has 20 bytes. Bytes 0 to 17 are yours: name, date and size as on an MS-DOS disk. The BIOS keeps the number of blocks in byte 18 and the first block in byte 19, and `17h` does not change them.

- The block number is in `BL` and the data in `ES:SI`. The *Developers Guide* says `ES:BX`.
- `14h` finds the size of a cartridge without a header by writing to it and putting the old contents back.
- A complete example: [BIOS Cookbook](bios-cookbook.md#a-file-on-a-ram-cartridge).

### Calls of BIOS 2.10 Only

BIOS 2.10 (Mindset II) accepts functions up to `42h`.

- `39h`: `ES:BX` = the module interrupt handler, the counterpart of `33h`
- `3Ch`: `ES:BX` = the RS-232 input buffer of port `DX`, `CX` = its size
- `3Dh`: the same for the output buffer
- `40h`: `AX` = `0A02h`, probably the BIOS version, 2.10. BIOS 1.07 leaves `AX` alone
- `42h`: which 64 KB of the video memory the display reads. `AL` = `11h`: from `B0000h`, as usual. `10h`: from `A0000h`. The BIOS changes over in its next display interrupt. This is how to get [640×400 with 4 colors](graphics-vdp-gcp.md#640400-with-4-colors-on-the-mindset-ii)

These five were tried. `42h` needs Mindset_Rust 0.1.7 or later, because older versions do not know the port behind it. `41h` changes the display too. We have only read a part of its code.

### What Was Tried

In Mindset_Rust, on BIOS 1.07 and 2.10, on 29 December 2026. Nothing was tried on a real Mindset.

| Calls | Tried |
| :--- | :--- |
| `00h`–`04h`, `06h`, `08h`–`12h`, `14h`–`1Ah`, `1Fh`–`21h`, `24h`–`2Fh`, `34h`–`38h` | Yes. The serial calls with a plug that sends everything back |
| `05h`, `07h`, `22h`, `32h` | Only read in the code of BIOS 1.07. We did not look at their effect |
| `23h` (printing) | Yes, on 30 December 2026, with the emulator's new [printer module](peripherals-and-storage.md#printer-module-any-slot-id-0x70). Its other printer numbers and `C9h` are only read in the code |
| `30h`, `31h`, `33h` | Only a part. Modem and interrupts of modules are not in the emulator |
| `13h`, `1Eh` | They do nothing |
| `1Bh`, `1Ch` | Not tried. They take their input from the stack, and seem to be for the BIOS itself |

Mistakes that were in this table until then: `30h` answers in `AH` too, `35h` starts at 21, and the registers of `14h` to `1Ah` were missing.

---

## Mindset System Configuration Screen (`ALT + SYS CONFIG`)

Pressing `ALT + SYS CONFIG` (or on initial cold boot after a power loss, showing a red **`Power Fail`** indicator) enters the ROM-resident configuration utility:

- **Display**: `TV` vs `Monitor`, not offered by BIOS 2.10 (correct display shows green, red, and white text on black with a blue border)
- **Beeper**: `ON` / `OFF`
- **Program Load Priority**: Order of `Cart 1`, `Cart 2`, and `Disk` (keep `1. Cart 1` first when using the Hard Disk BIOS v1.02 cartridge)
- **Adjust Screen Position**: Arrow keys shift the active frame within the border (`0x00–0xFF`)
- **Date & Time**: Sets the System MCU RTC (note: BIOS does not validate month/day combinations such as Feb 30)
- **RAM Size Readout**: Reports detected conventional RAM (e.g., `032k`, `256k`)
- **Navigation**: `Return` = next field, `Home` = top, `Space` = toggle upper items, `Arrows` = adjust position/time, **`Alt + Reset`** = reboot. Each change is saved to System MCU NVRAM as you make it, so `Alt + Reset` does not cancel anything.

What the saved bytes mean: [The Two Settings Bytes](peripherals-and-storage.md#the-two-settings-bytes).

---

## Power-Up Self-Test (POST) Error Messages

From *Mindset Software Developers Guide* (Appendix A). The [BIOS Walkthrough](bios-walkthrough.md) explains each test, and the [Repair Guide](repair-guide.md) says what to check:

- `System RAM Test Failed`
- `System ROM Test Failed`
- `Bad Cartridge in Slot "x"`
- `Display RAM Test Failed`
- `Expansion RAM Test Failed`
- `System Timer Test Failed` *(sensitive to authentic 6.000 MHz CPU / 1.5 MHz timer ratio)*
- `DMA Controller Test Failed`
- `Printer Module Test Failed`
- `RS-232-C Module Test Failed`
- `Real Time Clock Test Failed`
- `Modem Module Test Failed`
- `Graphics Coprocessor Test Failed`
- `Display Processor Test Failed`

---

## See Also

- [Memory and Port Map](memory-and-ports.md)
- [PC Compatibility Guide](pc-compatibility.md)
- [BIOS Walkthrough: From Power-On to the DOS Prompt](bios-walkthrough.md)
- [Graphics Subsystem (VDP & GCP)](graphics-vdp-gcp.md)
- [Sound Subsystem (CSP & Stereo)](sound-processor.md)
- [Programming Guide](programming-guide.md)
