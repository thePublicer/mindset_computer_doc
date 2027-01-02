# RS-232 Serial, Cable & Modems Guide

[← Back to README](../README.md)

The Mindset connects to other computers, printers, terminals, and phone lines through rear plug-in communications modules: the **RS-232-C Serial Module** (`0x73` / `0xF3`) and the internal **300-baud** (`0x5F`) and **1200-baud** (`0x3F`) **Modem Modules**. Today, the RS-232 module is also the easiest way to copy files between a real Mindset and a modern PC without writing floppies.

---

## Hardware Overview

### Rear Module IDs & I/O Windows

All rear modules plug into one of the six rear slots (`0x8080 + N × 0x40`; never insert or remove a module while the computer is powered on):

| Module | Module ID | Typical Slot / I/O Window | Hardware |
| :--- | :---: | :--- | :--- |
| **RS-232-C Serial Module** | `0x73` (`0xF3` idle) | Slot 1 (`0x80C0–0x80FF`) | **INS8250** UART clocked at **`1.500 MHz`**, wired-OR to 80186 `INT0` |
| **300-Baud Modem Module** | `0x5F` | Any slot | Internal Bell 103 300-baud modem (detected by `INT EEh / AH = 30h`) |
| **1200-Baud Modem Module** | `0x3F` | Any slot | Internal Bell 212A 1200-baud modem (detected by `INT EEh / AH = 30h`) |

> **Clock Frequency Note:** Mindset's schematic labels the UART clock as 1.8432 MHz, but the ROM BIOS baud-rate divisor table matches **`1.500 MHz`** (`6.000 MHz ÷ 4`). Keep this in mind if programming the INS8250 divisor latch directly!

### INS8250 Register Map (Even Offsets)

Because the Mindset's 8-bit peripheral bus only decodes **even** I/O addresses (`reg_addr = addr[3:1]`), the eight standard INS8250 registers sit at offsets `+0` through `+14` from the module's slot base (e.g., `0x80C0`–`0x80CE` in Slot 1):

| Offset | `DLAB = 0` (Read / Write) | `DLAB = 1` (Read / Write) |
| :---: | :--- | :--- |
| `+0` | **RBR** (Receive Buffer) / **THR** (Transmit Holding) | **DLL** (Divisor Latch Low) |
| `+2` | **IER** (Interrupt Enable Register) | **DLM** (Divisor Latch High) |
| `+4` | **IIR** (Interrupt Identification, R) | — |
| `+6` | **LCR** (Line Control Register, bit 7 = `DLAB`) | **LCR** |
| `+8` | **MCR** (Modem Control: DTR, RTS, OUT2) | **MCR** |
| `+10` | **LSR** (Line Status: DR, OE, PE, FE, THRE, TEMT) | **LSR** |
| `+12` | **MSR** (Modem Status: CTS, DSR, RI, DCD) | **MSR** |
| `+14` | **SCR** (Scratch Register) | **SCR** |

### Baud Rate Divisors (`1.500 MHz` Clock)

$$\text{Divisor} = \frac{1{,}500{,}000}{16 \times \text{Baud}} = \frac{93{,}750}{\text{Baud}}$$

| Baud Rate | Divisor (`1.500 MHz`) | Hex (`DLM:DLL`) | Actual Baud | Error |
| :---: | :---: | :---: | :---: | :---: |
| **300** | 313 | `0139h` | 299.52 | −0.16% |
| **1200** | 78 | `004Eh` | 1201.92 | +0.16% |
| **2400** | 39 | `0027h` | 2403.85 | +0.16% |
| **4800** | 20 | `0014h` | 4687.50 | −2.34% |
| **9600** | 10 | `000Ah` | 9375.00 | −2.34% |

These are the numbers in the BIOS's own table, in version 1.07 and 2.10.

---

## Connecting a Mindset to a Modern PC

To transfer files between a Mindset and a modern Linux, macOS, or Windows computer:

1. **Cable:** Use a **DB-25 to DB-9 null-modem cable** (or a straight DB-25/DB-9 adapter plus a null-modem adapter) connected to a **USB-to-RS-232 adapter** on the modern PC.
2. **Software:**
   - **[Mindset Commander](../tools/guides/disks-and-cable.md#mindset-commander)** (`tools/commander.py`) — Browser-based two-pane file manager that copies files over the serial cable or directly into floppy images.
   - **[Serial File Transfer](../tools/guides/disks-and-cable.md#serial-file-transfer)** (`tools/transfer.py` + `tools/examples/transfer.asm`) — Command-line file transfer utility.
3. **Speed:** Begin with `9600` baud (8N1), the normal speed of our tools. If bytes get lost on a long cable, try `4800` or `2400`. [Faster speeds](../tools/guides/disks-and-cable.md#serial-file-transfer) such as 19200 worked in the emulator. Nobody has tried any on a real Mindset.

---

## Programming the Serial Port

You have three ways to talk to the RS-232 module from software:

### 1. Standard IBM PC BIOS (`INT 14h`) & PC Port Trap

- `INT 14h` functions `00h` (initialize), `01h` (send), `02h` (receive), and `03h` (status) work for standard PC compatibility.
- The Mindset's hardware I/O trap also intercepts PC `COM1` (`3F8h–3FFh`) and `COM2` (`2F8h–2FFh`) port reads and writes and forwards them to the installed RS-232 module. (See [ROM BIOS Reference](bios-reference.md#emulated-ibm-pc-ports) for BIOS 1.07/2.10 trap caveats.)

### 2. Mindset-Native Buffered Serial API (`INT EEh`, `AH = 28h–31h`)

Unlike IBM PC `INT 14h`, the Mindset BIOS includes **interrupt-driven ring-buffered serial I/O** so bytes are not dropped while your program is busy:

| `AH` | Function | Parameters & Behavior |
| :---: | :--- | :--- |
| `28h` | **Send Character** | `DX` = port (`0`..), `AL` = byte (waits if output buffer full) |
| `29h` | **Get Character** | `DX` = port; **blocks** until a byte arrives → `AL` = char, `AH` = line status |
| `2Ah` | **Send String** | `DX` = port, `CX` = length, `ES:BX` → buffer |
| `2Bh` | **Get Buffer Status** | `DX` = port → `AH` bit 0 = input empty, bit 1 = output full; `BX` = free input space, `CX` = free output space |
| `2Ch` | **Set Input Buffer** | `DX` = port, `CX` = size in **words** (`ES:BX` → 2 bytes/char: data + LSR status; holds `CX − 1` chars) |
| `2Dh` | **Set Output Buffer** | `DX` = port, `CX` = size in **bytes** (`ES:BX` → byte ring buffer) |
| `2Eh` | **Set Comm Control** | `DX` = port, `AL` = DTR/RTS flags, `BL` = RX/TX interrupt enables |
| `2Fh` | **Get Comm Control** | `DX` = port → `AL` = DTR/RTS, `BL` = RX/TX enables |
| `30h` | **Get Modem Status** | Out: `AH` = serial port count; `AL` bit 2 = 300-baud (`5Fh`) present (port in bits 3–4), bit 5 = 1200-baud (`3Fh`) present (port in bits 6–7) |
| `31h` | **Set Comm Break** | `DX` = port, `AL` = `1` assert break / `0` clear |

*(BIOS 2.10 on Mindset II adds `3Ch` and `3Dh` to query the current input/output buffer pointers and sizes.)*

For complete working examples, see the [BIOS Cookbook](bios-cookbook.md) (assembly) and [C Cookbook](c-cookbook.md) (C).

### 3. Direct UART Polling & the Text-Mode Lost-Byte Pitfall

> **Important Pitfall:** In MS-DOS text modes, the Mindset BIOS diffs the entire text screen inside every 60 Hz frame interrupt (`INT 0Dh`), which can take **several milliseconds**. At 9600 baud, a new byte arrives roughly every **1 millisecond**, and the INS8250 only has a 1-byte receive buffer (no 16550 FIFO). A program that polls the UART directly without masking screen interrupts will silently drop bytes!

Two ways to avoid dropped bytes:
1. Use the BIOS interrupt-driven ring buffers (`INT EEh / AH = 2Ch` + `2Eh`), or
2. Mask the display frame interrupts at 80186 interrupt mask register port **`FF28h`** while receiving a block (as done in [`tools/examples/transfer.asm`](../tools/examples/transfer.asm)).

---

## Internal Modem Modules (`0x5F` and `0x3F`)

Mindset offered two internal plug-in modem modules for the rear expansion bus:
- **300-Baud Modem (`0x5F`)** — Bell 103 compatible
- **1200-Baud Modem (`0x3F`)** — Bell 212A compatible

Both are detected at power-on by their Module ID and exposed as serial ports, with presence and port indices reported by **`INT EEh / AH = 30h`** (*Get Modem Status*). Neither modem module is currently emulated in `Mindset_Rust` or `Mindset_MiSTer`, and real-hardware testing has not yet been performed on them.

---

## What Has Been Checked

- The divisors were read from the code of BIOS 1.07 and 2.10.
- The buffered calls were used in Mindset_Rust by the serial example of the [BIOS Cookbook](bios-cookbook.md), and `transfer.py` copied files there ([what was tested](../tools/guides/tested.md)).
- **Nothing here was tried on a real Mindset:** not the cable, not the highest speed, and not the modems.

---

## See Also

- [Peripherals, MCUs & Storage](peripherals-and-storage.md#rs-232-c-serial-module-slot-1-id-0x73--0xf3)
- [Disks and Serial Cable Tools](../tools/guides/disks-and-cable.md)
- [ROM BIOS Reference](bios-reference.md)
- [Module Maker's Guide](module-guide.md)
