# Peripherals, MCUs & Storage

[← Back to README](../README.md)

In addition to the main Intel 80186 CPU and custom VDP/GCP graphics chips, the Mindset offloads housekeeping, input, sound, storage, and modular I/O to dedicated microcontrollers and peripheral controllers.

---

## System Controller MCU (`i8042` @ 7.159 MHz)

The System MCU is an **Intel `i8042` (UPI-41A)** running firmware `253002-001.u17` (2 KB, CRC32 `69da82c9`) at `7.159091 MHz` (`14.318181 MHz ÷ 2`), mapped at I/O **`0x8280–0x8283`** (`+0` Data, `+2` Status/Command).

### Hardware Pin Assignments

| `i8042` Pin | Polarity | Signal / Function |
| :---: | :---: | :--- |
| `T0` | Input | Serial RX from Keyboard `i8749` MCU (`kbd_tx`) |
| `T1` | Active-Low Input | `~FDC_INT` (Floppy controller interrupt sense) |
| `P2[0]` | Active-Low Output | Front-panel **Yellow LED** |
| `P2[1]` | Active-Low Output | Front-panel **Green LED** |
| `P2[2]` | Active-Low Output | Relay that switches the computer on. The red light is on the power itself |
| `P2[6]` | Active-Low Output | `~module_id_mode` — when low (`module_id_mode = 1`), reading any rear module slot returns its 8-bit **Module ID** instead of device registers |
| `P2[7]` | Active-Low Output | `~INT3` — asserts 80186 `INT3` (vector `0x0F`, priority 2) for keyboard/mouse/RTC/system events |

The other pins are in [Reading the Schematics](schematics.md#the-system-mcu).

### System NVRAM & Real-Time Clock (32 Bytes)

The System `i8042` maintains **32 bytes of configuration and RTC state** in internal `RAM[0x20–0x3F]`. There is no battery: the chip runs on the *trickle charge* of the power supply, so they last as long as the power cord is in (or are kept in a 32-byte `.nvram` file in emulation/FPGA):

| MCU RAM Addr | NVRAM Offset | Cmd | Contents / Default |
| :---: | :---: | :---: | :--- |
| `0x22` | `0x02` | `0x82` | **Seconds** (binary `0–59`) |
| `0x23` | `0x03` | `0x83` | **Minutes** (binary `0–59`) |
| `0x24` | `0x04` | `0x84` | **Hours** (binary `0–23`, 24-hour mode) |
| `0x25` | `0x05` | `0x85` | **Day of Week** (`1–7`, 1 = Sunday) |
| `0x26` | `0x06` | `0x86` | **Day of Month** (`1–31`) |
| `0x27` | `0x07` | `0x87` | **Month** (`1–12`) |
| `0x28` | `0x08` | `0x88` | **Year** (`0–99`, e.g. `84` = 1984) |
| `0x29–0x2B` | `0x09–0x0B` | `0x89–0x8B` | **Alarm Time**: seconds, minutes, hours |
| `0x3D` | `0x1D` | `0x9D` | **System Configuration Byte** (default `0x34`, see below) |
| `0x3E` | `0x1E` | `0x9E` | **Default Screen Position** (default `0x6D`; high nibble = Y, low nibble = X) |

Bit 0 of byte `0x01` (command `0x81`) means that the clock is not set. There is no checksum.

#### The Two Settings Bytes

| Bits of `0x1D` | Meaning |
| :---: | :--- |
| 0–1 | When to try cartridge 1: `0` first, `1` second, `2` third, `3` never |
| 2–3 | The same for cartridge 2. The disk gets the turn that is left |
| 4 | `1` = TV, `0` = Monitor (BIOS 2.10 no longer offers the choice) |
| 5 | `1` = settings valid. If `0`, the BIOS reports `Power Fail` and stores the defaults |
| 6 | `1` = beeper on |
| 7 | Not used by the BIOS code we have read |

The default screen position `0x6D` is X 13, Y 6. In Mindset_Rust that is well to the right of the middle, which is at `0x77`. It may have looked centered on the TVs of the time.

[`tools/nvram.py`](../tools/guides/bios-and-testing.md#saved-settings) shows and changes these, and the [BIOS Walkthrough](bios-walkthrough.md) explains how they are used at startup.

> **Power-Up / Wake-Up Architecture:** The System MCU also supports timed **system wake-up** (powering the machine on automatically at the RTC alarm time, or when a rear module pulls its wake-up pin low: pin 31 in Mindset's drawings, although the *Developers Guide* says 7) and software-controlled **power off** (`INT EEh / AH=21h`).

---

## Keyboard, Mouse & Joystick MCU (`i8749` @ 6.000 MHz)

The detached 84-key Mindset keyboard contains an **Intel `i8749` (MCS-48)** running firmware `kbd_v3.0.bin` (2 KB, CRC32 `1c6aa433`) at **`6.000 MHz`**. Both the **Mindset Mouse** and **Joystick** plug directly into connectors on the keyboard itself; the `i8749` scans all three devices and sends bit-banged serial packets on `P2[6]` to the System MCU's `T0` pin. [What it sends](replacement-keyboard.md#what-the-mindset-expects), bit by bit.

### 11 × 9 Active-Low Key Matrix (`K00–K10`)

Bit `8` of rows `K05` (`Caps Lock`) and `K09` (`Scroll Lock`) is sensed on `T1`. These two keys lock: they count as pressed until they are pressed again:

| Row | Bit 0 | Bit 1 | Bit 2 | Bit 3 | Bit 4 | Bit 5 | Bit 6 | Bit 7 | Bit 8 (`T1`) |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **K00** | `2` | `3` | `4` | `5` | `6` | `7` | `8` | `9` | — |
| **K01** | `F9` | `F10` | `Start` | `Pause` | `Sys Config` | `Reset` | `ESC` | `1` | — |
| **K02** | `F1` | `F2` | `F3` | `F4` | `F5` | `F6` | `F7` | `F8` | — |
| **K03** | `0` | `-` | `=` | `` ` `` | `\` | `Insert` | `PgUp` | `Break` | — |
| **K04** | `Tab` | `Q` | `W` | `E` | `R` | `T` | `Y` | `U` | — |
| **K05** | `I` | `O` | `P` | `[` | `]` | `Backspace` | `Delete` | `PgDn` | `Caps Lock` |
| **K06** | — | `Control` | `A` | `S` | `D` | `F` | `G` | `H` | — |
| **K07** | `J` | `K` | `L` | `;` | `'` | `Return` | `Home` | `Up` | — |
| **K08** | `End` | `Alt` | `LShift` | `Z` | `X` | `C` | `V` | `B` | — |
| **K09** | `N` | `M` | `,` | `.` | `/` | `RShift` | `PrtScn` | `Left` | `Scroll Lock` |
| **K10** | `Down` | `Right` | `Space` | — | — | — | — | — | — |

### Notable Mindset Keyboard Differences (vs. IBM PC)

- **`START`** and **`PAUSE`** produce Mindset-specific extended scan codes **`133`** (`0x85`) and **`134`** (`0x86`).
- **`ALT + SYS CONFIG`** invokes the ROM **Mindset System Configuration** screen (does not emit a scan code).
- **`ALT + RESET`** performs a warm system reboot (replaces `Ctrl+Alt+Del`).
- **`CTRL + PAUSE`** pauses output (replaces `Ctrl+NumLock`; there is no `NumLock` key or numeric keypad).
- **`SHIFT`** only shifts *up* (unlike IBM PC, holding `Shift` while `Caps Lock` is active does not shift letters back to lowercase).

### Mouse & Joystick Interfaces

**Contacts of the sockets, and how to make your own mouse or joystick:** [A Mouse or Joystick for the Mindset Keyboard](mouse-and-joystick.md).

- **Mouse**: Quadrature/encoder X and Y deltas are read nibble-by-nibble (`!src[15]`, `src[12]` selects axis `0=Y / 1=X`, `src[11]` selects nibble, buttons in bits `[5:4]`).
- **Joystick**: Active-low 6-bit port (`!src[13]`): Up, Down, Left, Right, Button 1, Button 2.
- **BIOS Access**: `INT EEh / AH = 1Fh` (`JOYSTICK/MOUSE I/O`) returns switches for Port A (`AL`) & Port B (`AH`) plus relative deltas (`BX/CX` for Port A, `DX/SI` for Port B) since the previous call.

**Slow movement left or up can get lost.** The keyboard's own program ignores a reading when nothing changed since the last one and both hex digits of each movement byte are the same. That is how it passes over joysticks and empty sockets. But a mouse that moves by -1 (`FF`) again and again looks just like that. In Mindset_Rust, on both BIOS versions, 100 steps of +1 arrived as 100, and 100 steps of -1 as 53. Steps of -2 all arrived.

- A program cannot repair this: the steps are gone before the BIOS sees them.
- The rule was read from the firmware, `kbd_v3.0`. How the counters of a *real* mouse behave is not known, so we cannot say whether owners would notice. If you have one, part 6 of the [test disk](real-mindset-testing.md#3-run-the-tests) finds out.
- The window of Mindset_Rust sends such steps in pairs, so nothing is lost there. This is new in version 0.1.4.

**Keys can get lost while the mouse moves.** The keyboard sends one byte every 4 ms. Every 20 ms it reads the mouse, and if it has moved, that makes 5 bytes. So a mouse that never rests uses all of the time, and each key pressed or let go has to wait in a queue.

- The queue has 20 places. The keyboard's program does not check whether it is full, and then forgets everything in it. That takes about 8 keys while the mouse moves without any rest.
- The BIOS then takes a byte of the next movement for a key. Moving down slowly can type a `2`, for example.
- A rest of a moment empties the queue. So this matters mostly for a game that is played with keys and mouse together.
- A program cannot prevent it, because the bytes are never sent. This also happens without a mouse driver, on BIOS 1.07 and 2.10.
- We read this in `kbd_v3.0` and saw it in Mindset_Rust, which runs that program. **Nobody has checked it on a real Mindset.** Since version 0.1.8, Mindset_Rust holds movement back for a moment, so that no key is lost in the window or the browser.

---

## Floppy Disk Controller (`i8272A` / µPD765A)

Housed inside the stacked **Expansion Unit** (alongside +224 KB of expansion RAM), the floppy subsystem uses an **Intel `i8272A`** (NEC `µPD765A`) clocked at `8.000 MHz` supporting up to two 5.25" double-density drives (`A:` and `B:`).

### I/O Register Map (`0x8050–0x8062`)

| I/O Address | Access | Register | Bit Definitions / Behavior |
| :--- | :---: | :--- | :--- |
| `0x8050` | 8-bit W | **FDC Control** | Bit `2`: 1-shot FDC reset; Bit `1`: spindle motor enable; Bit `0`: drive select (`0` = Drive A, `1` = Drive B) |
| `0x8054` | 8-bit R/W | **FDC DMA Data** | Sector data transfer port driven by 80186 DMA Channel 1 (`DRQ1`); decrements Terminal Count and pulses `TC` at 0 |
| `0x8058–0x8059` | 16-bit W | **FDC DMA Terminal Count** | 16-bit transfer count (`N - 1` bytes before asserting `TC` to `i8272A`) |
| `0x805C–0x805D` | R | **FDC IRQ Clear** | Clears latched `fdc_int` (returns `0x0000`) |
| `0x8060` | 8-bit R | **Main Status Register (`MSR`)** | Standard `i8272A` MSR (`RQM`, `DIO`, `NDM`, `CB`, `D0B–D3B`) |
| `0x8062` | 8-bit R/W | **Command / Data / Result FIFO** | Standard `i8272A` command/result byte port |

### Interrupts & Copy-Protected Disk Formats

To copy such disks, see the [Floppy Preservation Guide](floppy-preservation.md#copy-protected-disks).

- `fdc_int` is latched on the rising edge of `i8272A INTRQ` and routed to **both** 80186 **`INT0`** and System MCU **`~T1`**.
- Standard Mindset MS-DOS 5.25" disks are 160/180 KB (SSDD, 40×1×8/9) or 320/360 KB (DSDD, 40×2×8/9).
- Notable original Mindset software copy-protection tracks documented in `Mindset_MiSTer`:
  - **Mindset GW-BASIC**: 360 KB disk (`369,664` bytes) with extra **Track 40** carrying non-standard sector ID `R = 0x90`.
  - **Vyper**: Single-sided disk with **10-sector Track 0** including Sector ID `12`.
  - **Odesta Chess 7.0**: Single-sided disk with **Track 0 high-bit sector IDs** (`0x82`, `0x83`).

---

## Rear Plug-In I/O Module Bus

The Mindset supports up to **6 rear plug-in expansion modules** (3 on the Main System Unit, 3 on the Expansion Unit). Each slot receives a **64-byte (`0x40`) I/O window** starting at `0x8080`:

$$\text{Slot } N \text{ Base Address} = \texttt{0x8080} + (N \times \texttt{0x40})$$

When the System MCU drives `P2[6] = 0` (`module_id_mode = 1`), reading any address in a slot returns that module's **Module ID byte**. Bits `[6:0]` identify the hardware. Bit 7 is `0` while the module interrupts or asks for a wake-up, otherwise `1`.

The [Module Maker's Guide](module-guide.md) has the connector's pins and explains how to build a module.

### Known Rear Module IDs

| Module ID | Module | Default Slot / I/O Window | Notes |
| :---: | :--- | :--- | :--- |
| `0xFF` | *(Empty slot)* | — | No module installed (`0x00` in emulators) |
| **`0x13`** | **Stereo Sound Module** | Slot 0 (`0x8080–0x80BF`) | Second `i8042` @ 12 MHz + multiplying DAC |
| **`0x70`** | **Printer Interface Module** | Any slot | Centronics parallel printer interface (`INT 17h` / `INT EEh AH=23h`). See [below](#printer-module-any-slot-id-0x70) |
| **`0x73`** (`0xF3` without IRQ) | **RS-232-C Serial Module** | Slot 1 (`0x80C0–0x80FF`) | INS8250 UART @ 1.500 MHz, wired to `INT0` |
| **`0x3F`** | **1200-Baud Modem Module** | Any slot | Internal Bell 212A 1200-baud modem (detected via `INT EEh AH=30h`) |
| **`0x5F`** | **300-Baud Modem Module** | Any slot | Internal Bell 103 300-baud modem (detected via `INT EEh AH=30h`) |
| **`0xEF`** (`0x6F` masked) | **SASI Hard Disk Adapter** | Slot 2 (`0x8100–0x813F`) | Mindset SASI host adapter for Xebec S1410A controller |

*(Apps query installed modules and the base address of Slot 0 via `INT EEh / AH = 20h`, `GET MODULE ID TABLE`.)*

---

## RS-232-C Serial Module (Slot 1, ID `0x73` / `0xF3`)

[`transfer.py`](../tools/guides/disks-and-cable.md#serial-file-transfer) copies files to and from another computer with it, and [Mindset Commander](../tools/guides/disks-and-cable.md#mindset-commander) does so in a window.

> **Lost bytes:** in text modes the BIOS compares the whole screen in every frame interrupt (`INT 0Dh`), which can take several milliseconds. At 9600 baud a byte arrives every millisecond and the UART holds only one, so a program that asks the UART itself loses some. [`transfer.asm`](../tools/examples/transfer.asm) masks the screen interrupts at port `FF28h` while a block arrives.

- **Chip**: **INS8250**-compatible UART clocked at **`1.500 MHz`** (`6.000 MHz ÷ 4`). Mindset's drawing says 1.8432 MHz, but the BIOS's divisors only fit 1.5.
- **I/O Window**: `0x80C0–0x80FF` (Slot 1).
  - In `module_id_mode = 1`: returns `0xF3`, or `0x73` while the UART interrupts, according to Mindset's drawing. Emulators have it the other way round. It makes no difference to the BIOS, which ignores bit 7.
  - In normal mode (`module_id_mode = 0`): INS8250 registers `0..7` appear at **even byte offsets `+0, +2, +4, +6, +8, +10, +12, +14`** (`reg_addr = addr[3:1]`, mirrored across the 64-byte slot).
- **Interrupt**: `uart_irq` is wired-OR into 80186 **`INT0`**.
- **BIOS Support**: Standard `INT 14h` (`00h–03h`) plus interrupt-driven buffered I/O via `INT EEh` (`28h–31h`) supporting user-supplied ring buffers (2 bytes/char input buffer storing data + status; 1 byte/char output buffer).

---

## SASI Hard Disk Module (Slot 2, ID `0xEF`)

The Mindset hard disk subsystem pairs a **Mindset SASI Host Adapter** in rear Slot 2 (`0x8100–0x813F`), a **Xebec S1410A** SASI-to-ST506/MFM controller, and a **Hard Disk BIOS v1.02** hybrid ROM+NVRAM cartridge in Front Cart Slot 1.

### SASI Adapter Register Map (`0x8100–0x813F`, `reg_sel = addr[5:4]`)

| Offset | Access | Register | Description |
| :---: | :---: | :--- | :--- |
| `+0x00` | W | **Clear / Abort** | Aborts transfer and returns SASI bus to Idle |
| `+0x10` | W | **SASI `*RESET`** | Pulses SASI bus reset and clears sense/status |
| `+0x10` | R | **SASI Bus Status** | Active-low SASI signals: `[7]=*REQ`, `[6]=1`, `[5]=*I/O`, `[4]=*C/D`, `[3]=*MSG`, `[2]=*BSY` |
| `+0x20` | W | **SASI Select** | Target selection bitmask (`1 << target_id`; Target 0 = `0x01`) |
| `+0x20` | R | **Drive Geometry DIPs** | Encoded in `(~val & 0x70)`, bit 6 = `1`: `0x7F` = Type 0 (10 MB ST-412), `0x5F` = Type 2 (20 MB HH-725), `0x4F` = Type 3 (57 MB) |
| `+0x30` | R/W | **SASI Data Port** | PIO for 6-byte CDB, Status, Message, Sense, and Init Drive Characteristics; **80186 DMA Channel 1** for 512/516-byte sectors |

### Supported Hard Disk Geometries (Hard Disk BIOS v1.02)

| Drive Type | DIP (`+0x20`) | Geometry (`C × H × S × 512 B`) | Exact Size | Notes |
| :---: | :---: | :--- | ---: | :--- |
| **Type 0** | `0x7F` | `306 × 4 × 17 × 512` (ST-412) | `10,653,696 B` (10 MB) | Compatible with standard `FORMAT.COM` |
| **Type 2** | `0x5F` | `612 × 4 × 17 × 512` (Microscience HH-725) | `21,307,392 B` (20 MB) | Requires Mindset **`HFORMAT.COM`** (standard 1984 `FORMAT.COM` has a signed 16-bit `CWD; DIV 17` overflow past 16 MB / LBA 32,768) |
| **Type 3** | `0x4F` | `841 × 8 × 17 × 512` | `58,560,512 B` (57 MB) | Large drive (DOS 2.x/3.x partition limits apply) |

> **Module ID Detection Note:** Hard Disk BIOS v1.02 checks `(id & 0x7F) == 0x6F`, while Mindset's low-level utilities (`725_FMT.COM` and `1410SAME.EXE`) compare strictly against `0xEF`.

---

## Printer Module (Any Slot, ID `0x70`)

The module is an Intel 8255 parallel chip with a 25-pin socket, like the printer port of a PC. The BIOS looks for it in all six slots at power-on, and puts its first port into the `LPT` table at `0040:0008`.

| Port | Direction | Use |
| :--- | :--- | :--- |
| Base + 0 | Write | The character |
| Base + 2 | Read | Status: bit 7 = busy, 6 = 0 while the printer confirms a character, 5 = out of paper, 4 = selected, 3 = 0 on an error |
| Base + 4 | Write | Control: `19h`, then `18h` sends the character. `1Ch`, then `18h` resets the printer |
| Base + 6 | Write | Setup of the 8255. The BIOS writes `82h` once at power-on |

Programs can use `INT 17h`, `INT EEh` function `23h`, DOS (`PRN`), or the printer ports of a PC (`278h`, `378h`, `3BCh`), which the BIOS imitates.

This comes from the code of BIOS 1.07 and 2.10, and from a photo of the board, which shows the 8255. We have not tried a real module. In particular, we do not know what bit 4 of the control port does (the BIOS always sets it), or how the module interrupts.

**In the emulator:** Mindset_Rust has this module from version 0.1.9, in Slot 3 (`0x8140–0x817F`), with a printer that understands Epson codes. Every page becomes a picture:

```bash
mindset --bios boot.rom --floppy-a dos.imd --printer pages
```

Then `dir >prn` in MS-DOS puts `page-001.png` into the folder `pages`. Text, Print Screen and [GEM Paint](gem-guide.md#printing) were tried on both BIOS versions.

How to print from your own programs: [Printing Guide](printing-guide.md).

---

## Front ROM / RAM Cartridge Slots

The Main System Unit has **two front-mounted locking cartridge bays** (with a mechanical lock knob on the left side of the case):

- **Cartridge Slot 1 (Left)**: `0x80000–0x9FFFF` (128 KB window)
- **Cartridge Slot 2 (Right)**: `0xC0000–0xDFFFF` (128 KB window)

### Cartridge Types

1. **ROM Cartridges**: Bootable applications or extensions (e.g., GW-BASIC ROM cartridge). Boot priority among `Cart 1`, `Cart 2`, and `Disk` is configurable in **Mindset System Configuration**.
2. **Battery-Backed CMOS RAM Cartridges**: Retain data when unplugged via an internal battery. Can be used as raw RAM or formatted with the ROM BIOS file system (`INT EEh / AH = 14h–1Ah`) using 128-, 256-, or 512-byte blocks:
   - Header: bytes `0–7` format spec, byte `8` = `num_blocks - 1` (`n`), byte `9` = block size code (`7` = 128 B, `8` = 256 B, `9` = 512 B), bytes `10..(n+9)` = 1-byte-per-block FAT, byte `n+10` = file count (`m`), followed by 20-byte MS-DOS-style directory entries.
3. **Hybrid ROM + NVRAM Cartridges**: E.g., the **Mindset Hard Disk BIOS v1.02** cartridge maps its 16 KB interleaved ROM (`U3` lo + `U1` hi) in `0x80000–0x8FFFF` and 4 KB of battery-backed NVRAM at `0x90000–0x90FFF`.

To build one yourself, see the [Cartridge Maker's Guide](cartridge-guide.md). It has the connector, the chips and the battery circuit.

### Cartridge Header

At power-up the BIOS looks for this header at the start of each slot (`8000:0000`, `C000:0000`):

| Offset | Size | Contents |
| :---: | :---: | :--- |
| `0` | 2 | `41h 44h` (`"AD"`) |
| `2` | 2 | Flags: bits `0–1` = `1` ROM, `2` RAM, `3` both; bit `2` executable; bit `3` second and bit `4` first (master) of a set of two; bit `5` needs one wait state; bit `8` file-structured |
| `4` | 1 | Size of the first half, in 4 KB units |
| `5` | 1 | Size of the second half (or of the RAM), in 4 KB units |
| `6` | 2 | `0` in the cartridges examined |
| `8` | — | First instruction |

- **Checksum**: the 16-bit words of the first half must add up to `0000h`, or the BIOS shows `Bad Cartridge in Slot "x"` and waits for a key. It still starts the cartridge afterwards.
- **Start**: the BIOS starts a cartridge when flag bits `0` and `4` are set, with a far jump to offset `8`. It does not look at bit `2`, but the guide defines it and both cartridges examined set it.
- **State at the start**: no DOS, the BIOS's own stack at the top of the first 32 KB, and the BIOS and its interrupts ready to use.
- **Going back**: the stack holds `0008h`, the slot segment, then the saved `ES SI DX CX BX AX`, and the *near* return address into the BIOS. Removing those and jumping there makes the BIOS try the next entry of Program Load Priority. `makecart.py` does this when a program ends.

The type, size and flags come from the *Developers Guide*. The rest comes from the disassembled BIOS 1.07 and 2.10 and the headers of the Hard Disk BIOS and Video Titler cartridges (`15h 00h` flags in both). [`tools/makecart.py`](../tools/makecart.py) builds cartridges in this format from `.COM` programs.

> **Wait-State Requirement:** Always invoke `INT EEh / AH = 14h` (`ROM/RAM CART STATUS`) before accessing a newly inserted cartridge so the BIOS configures the 80186 chip-select wait states (0 or 1 wait state) for that cartridge's memory speed.

### Cartridge Speed

Measured with [`cartspeed.py`](../tools/guides/cartridges.md#cartridge-speed) in Mindset_Rust, on BIOS 1.07 and 2.10:

| | Reading data (`REP LODSW`) | Running code |
| :--- | :---: | :---: |
| RAM and BIOS ROM | 860–874 KB/s | 100% |
| Cartridge, no wait state | 861–864 KB/s | 99–100% |
| Cartridge, one wait state | 769–810 KB/s | 84–85% |

So a cartridge without the wait state is as fast as RAM. With it, programs run about 15% slower and reading data takes about 7% longer. A program that `makecart.py` builds copies itself to RAM first, so the wait state only slows its start. These are the emulator's numbers. Its wait state follows the schematic, but nobody has compared them with a real Mindset. The graphics chip also reads cartridges directly; how the wait state changes that is unknown.

**How fast must the EPROMs be?** Calculated, not measured, with the formula in Intel's application note AP-186 (*Introduction to the 80186*, section 3.2.1) for the Mindset's 6 MHz clock (166.7 ns). From the address to the data: `(3 + N) × 166.7 − 55 − 30 − 20`, for the 80186's address delay, an address latch and the data setup time.

| | No wait state (`N` = 0) | One wait state (`N` = 1) |
| :--- | :---: | :---: |
| Address to data (`tACC`, `tCE`) | 395 ns | 562 ns |
| Read signal to data (`tOE`) | 243 ns | 410 ns |

The Mindset's own buffers and address decoder take a part of that, which we have not worked out. As a rule:

- **250 ns or faster** (`-25`, `-20`, `-15`): fine without the wait state, with room to spare.
- **300 or 350 ns**: probably, but test it.
- **450 ns** (`-45`, or a 27C64 without a number): use the wait state.

AP-186 also warns that slow EPROMs let go of the data lines late, and need a buffer between them and the processor.

---

## See Also

- [Memory and Port Map](memory-and-ports.md)
- [Hardware Architecture](hardware-architecture.md)
- [ROM BIOS Reference](bios-reference.md)
- [Resources, ROMs & Preservation](resources-and-preservation.md)
