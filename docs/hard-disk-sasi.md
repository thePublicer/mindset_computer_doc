# SASI Hard Disk Guide

[← Back to README](../README.md)

The Mindset supports an external **SASI (Shugart Associates System Interface)** hard disk — the direct predecessor to SCSI-1 — by combining a rear **SASI Host Adapter module**, a **Xebec S1410A** SASI-to-ST506/MFM controller, and a front **Hard Disk BIOS v1.02** hybrid ROM+NVRAM cartridge.

---

## System Architecture

```mermaid
flowchart LR
    CPU["Intel 80186 CPU and DMA Ch 1"]
    CART["Front Cart Slot 1 - Hard Disk BIOS v1.02 (16 KB ROM + 4 KB NVRAM)"]
    SASI["Rear Slot 2 (0x8100-0x813F) - Mindset SASI Host Adapter (ID 0xEF + Geometry DIPs)"]
    CTRL["Xebec S1410A SASI Controller (or BlueSCSI / ZuluSCSI in SASI mode)"]
    DRV["ST-506 / MFM Hard Drive (10 MB ST-412 / 20 MB HH-725 / SD Image)"]

    CART -->|"INT 13h Boot ROM"| CPU
    CPU -->|"PIO CDB + DMA1 Sectors"| SASI
    SASI -->|"50-pin SASI Bus"| CTRL
    CTRL -->|"ST-506 / Emulated Blocks"| DRV
```

A complete Mindset hard disk setup has three pieces:

1. **Mindset SASI Host Adapter (Rear Slot 2, `0x8100–0x813F`, Module ID `0xEF`)**
   - Bridges the 80186 I/O bus and DMA Channel 1 (`DRQ1`) to the 50-pin SASI ribbon bus.
   - Carries DIP switches that tell the BIOS which hard drive geometry is attached.
2. **Xebec S1410A Controller + ST-506/MFM Drive**
   - Accepts standard 6-byte SASI/SCSI-1 Command Descriptor Blocks (CDBs) and drives a 5.25" MFM hard disk (such as a 10 MB Seagate ST-412 or 20 MB Microscience HH-725).
3. **Hard Disk BIOS v1.02 Cartridge (Front Cartridge Slot 1)** — needed with BIOS 1.07. BIOS 2.10 of the Mindset II has [hard disk support built in](bios-walkthrough.md)
   - A hybrid **ROM + NVRAM** cartridge mapped at `0x80000–0x9FFFF`:
     - **16 KB interleaved ROM** (`U3` low + `U1` high) in `0x80000–0x8FFFF` (flags `15h 00h`, executable master ROM).
     - **4 KB battery-backed NVRAM** at `0x90000–0x90FFF`.
   - At boot (when Cart 1 is ahead of Disk in Program Load Priority), the cartridge installs its `INT 13h` hard-disk BIOS handler and boots MS-DOS from the hard drive (or falls through to floppy `A:`).

---

## SASI Host Adapter Register Map (`0x8100–0x813F`)

The adapter decodes `addr[5:4]` into four register offsets across its 64-byte slot window:

| Offset | Access | Register | Bit Definitions / Behavior |
| :---: | :---: | :--- | :--- |
| **`+0x00`** | W | **Clear / Abort** | Aborts any active transfer and returns the SASI bus to Idle |
| **`+0x10`** | W | **SASI `*RESET`** | Pulses the SASI bus reset line and clears controller status/sense |
| **`+0x10`** | R | **SASI Bus Status** | Active-low SASI bus signals: `[7]=*REQ`, `[6]=1`, `[5]=*I/O`, `[4]=*C/D`, `[3]=*MSG`, `[2]=*BSY` |
| **`+0x20`** | W | **SASI Select** | Target selection bitmask (`1 << target_id`; Target 0 = `0x01`) |
| **`+0x20`** | R | **Drive Geometry DIPs** | Encoded in `(~val & 0x70)` with bit 6 = `1` (see geometry table below) |
| **`+0x30`** | R/W | **SASI Data Port** | Programmed I/O (PIO) for 6-byte CDBs, Status, Message, Sense, and Init Drive Characteristics; **80186 DMA Channel 1** for 512- or 516-byte sector transfers |

> **Module ID Check Quirk:** When the System MCU enables `module_id_mode`, the adapter returns `0xEF` (masked `0x6F`). **Hard Disk BIOS v1.02** checks `(id & 0x7F) == 0x6F`, whereas Mindset's low-level formatting utilities (**`725_FMT.COM`** and **`1410SAME.EXE`**) compare strictly against **`0xEF`**. If you build or emulate a SASI adapter, make sure it returns `0xEF` when idle.

---

## Supported Drive Geometries (DIP Switches at `+0x20`)

| Drive Type | DIP Value (`+0x20`) | Geometry (`C × H × S × 512 B`) | Exact Capacity | Notes |
| :---: | :---: | :--- | ---: | :--- |
| **Type 0** | `0x7F` | `306 × 4 × 17 × 512` (Seagate ST-412) | `10,653,696 B` (10 MB) | Works with standard MS-DOS `FORMAT.COM` |
| **Type 2** | `0x5F` | `612 × 4 × 17 × 512` (Microscience HH-725) | `21,307,392 B` (20 MB) | **Requires Mindset `HFORMAT.COM`** (see pitfall below) |
| **Type 3** | `0x4F` | `841 × 8 × 17 × 512` | `58,560,512 B` (57 MB) | Large drive; MS-DOS 2.x/3.x partition size limits apply |

---

## Formatting & Partitioning Pitfalls

### The 16 MB `FORMAT.COM` Overflow Bug

Standard 1984 Mindset MS-DOS `FORMAT.COM` converts an LBA sector number to cylinder/head/sector using a **signed 16-bit division** (`CWD; DIV 17`). On any drive larger than **16 MB** (LBA `32,768`, where bit 15 becomes `1`), `CWD` sign-extends the sector number into `DX = 0xFFFF`, causing a divide overflow or corrupt geometry calculation.

- **10 MB (Type 0):** Standard `FORMAT.COM` works normally.
- **20 MB (Type 2):** Use Mindset's **`HFORMAT.COM`** (or low-level format with `725_FMT.COM` / `1410SAME.EXE`) instead of standard `FORMAT.COM`.

### DMA Channel 1 Sharing

Because both the **Floppy Disk Controller** (`i8272A`) and the **SASI Hard Disk Adapter** use **80186 DMA Channel 1**, floppy and hard-disk sector transfers cannot overlap, and IBM PC port writes trapped via DMA can be disrupted during active disk DMA (see [ROM BIOS Reference](bios-reference.md#emulated-ibm-pc-ports)).

---

## Modern Solid-State Replacements & Emulation

Original 1984 ST-506/MFM drives and Xebec S1410A controllers are increasingly rare and prone to stiction or media decay.

- **Modern SASI/SCSI Emulators (BlueSCSI / ZuluSCSI / PiSCSI):**
  - Because the Mindset SASI Host Adapter speaks standard 50-pin SASI to a Xebec S1410A, a modern SD-card SCSI emulator configured for **SASI / Xebec S1410A mode** (Target 0, 512-byte sectors, matching one of the exact byte sizes in the geometry table above — e.g., `10,653,696` bytes for Type 0 or `21,307,392` bytes for Type 2) can replace both the Xebec controller and the MFM drive.
  - Note: Real-hardware testing of BlueSCSI/ZuluSCSI with a Mindset SASI adapter has **not yet been confirmed** by this project — if you try one, please share your results!
- **Emulator (`Mindset_Rust`):**
  - Start it with `--hd c.hdv`. BIOS 1.07 also needs the ROM of the hard disk cartridge. The disk answers at once there, so it says nothing about the speed of a real one. See the [Emulator Guide](emulator-guide.md).
- **FPGA (`Mindset_MiSTer`):**
  - The `Mindset_MiSTer` FPGA core implements the Mindset SASI Host Adapter (`0x8100–0x813F`) and Xebec S1410A controller state machine and boots from `.vhd` / raw images using the Hard Disk BIOS v1.02 ROM. See [Resources, ROMs & Preservation](resources-and-preservation.md) for ROM assembly details and [Emulator Guide](emulator-guide.md) for setup.

---

## What Has Been Checked

- Registers, drive types and the check of the module ID come from the code of the hard disk cartridge and from `Mindset_MiSTer`, as on the [Peripherals page](peripherals-and-storage.md#sasi-hard-disk-module-slot-2-id-0xef).
- **Nobody has tried any of this with a real adapter or drive**, as far as we know, and no modern replacement either.

---

## See Also

- [Peripherals, MCUs & Storage](peripherals-and-storage.md#sasi-hard-disk-module-slot-2-id-0xef)
- [Modern Screens and Drives](modern-screens-and-drives.md)
- [Resources, ROMs & Preservation](resources-and-preservation.md)
- [Hardware Architecture](hardware-architecture.md)
