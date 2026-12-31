# Hardware Architecture

[← Back to README](../README.md)

The Mindset M1001 Personal Computer is built around an **Intel 80186** microprocessor paired with two custom VLSI graphics chips (**VDP** and **GCP**), three **MCS-48 / UPI-41** auxiliary microcontrollers (`i8042` System MCU, `i8042` Sound MCU, and `i8749` Keyboard MCU), an **Intel `i8272A`** floppy disk controller (in the Expansion Unit), a **hardware I/O trap** for IBM PC compatibility, dual front cartridge bays, and rear plug-in I/O modules.

---

## System Block Diagram

```mermaid
flowchart TB
    subgraph MainUnit["Main System Unit (M1001)"]
        CPU["Intel 80186 CPU (6.000 MHz)<br>Integrated PCB: PIC, 3x Timers (1.5 MHz),<br>2x DMA, Chip Selects"]
        RAM["On-Board RAM<br>32 KB (0x00000-0x07FFF)"]
        ROM["BIOS ROM<br>32 KB (0xF8000-0xFFFFF)"]
        VRAM["Dual-Port Video RAM<br>32 KB (0xB8000-0xBFFFF)"]
        GCP["Custom VLSI GCP<br>Hardware Blitter (0x8300)<br>Bus Master (Priority: DMA, GCP, CPU)"]
        VDP["Custom VLSI VDP<br>Video Display Processor (0x8320-0x8323)<br>14.318 MHz, 16x9-bit Palette"]
        IOTRAP["IBM PC I/O Trap<br>0x0000-0x7FFF to FIFO (0x8040)<br>DMA1 + INT0"]
        SYSMCU["System MCU (i8042, 7.159 MHz)<br>0x8280-0x8283<br>32B NVRAM/RTC, LEDs, ModID, INT3"]
        SNDMCU["On-Board Sound MCU (i8042, 12 MHz)<br>0x82A0-0x82A3 + 8-bit Multiplying DAC"]
        CARTS["Front Cartridge Slots<br>Cart 1: 0x80000-0x9FFFF (128 KB)<br>Cart 2: 0xC0000-0xDFFFF (128 KB)"]
    end

    subgraph KbdUnit["Detached Keyboard"]
        KBDMCU["Keyboard MCU (i8749, 6.000 MHz)<br>11x9 Key Matrix, Mouse, Joystick"]
    end

    subgraph ExpUnit["Stacked Expansion Unit"]
        EXPRAM["Expansion RAM<br>+224 KB (0x08000-0x3FFFF)"]
        FDC["Intel i8272A (uPD765A) FDC (8 MHz)<br>0x8050-0x8062: Dual 5.25-inch Floppies"]
    end

    subgraph RearSlots["Rear Plug-in I/O Module Bus (64 B per Slot)"]
        MODBUS["Module Bus (0x8080-0x81FF)"]
        SLOT0["Slot 0 (0x8080-0x80BF)<br>Stereo Sound Module (ID 0x13)"]
        SLOT1["Slot 1 (0x80C0-0x80FF)<br>RS-232 INS8250 (ID 0x73)"]
        SLOT2["Slot 2 (0x8100-0x813F)<br>SASI Hard Disk Xebec (ID 0xEF)"]
        MODBUS --- SLOT0
        MODBUS --- SLOT1
        MODBUS --- SLOT2
    end

    CPU <--> RAM
    CPU <--> ROM
    CPU <--> VRAM
    CPU <--> CARTS
    CPU <--> EXPRAM
    CPU <--> IOTRAP
    CPU <--> SYSMCU
    CPU <--> SNDMCU
    CPU <--> FDC
    CPU <--> MODBUS
    GCP <--> RAM
    GCP <--> VRAM
    VDP -->|"Dedicated Scanout Port"| VRAM
    VDP -->|"INT1 VBlank / INT2 Scanline"| CPU
    IOTRAP -->|"DRQ1 / INT0"| CPU
    SYSMCU -->|"INT3"| CPU
    SYSMCU -.->|"P2.6 Module ID Mode"| MODBUS
    KBDMCU -->|"Serial TX to T0"| SYSMCU
    FDC -->|"DRQ1 / INT0 / SysMCU T1"| CPU
```

---

## Clock Architecture

The Mindset uses independent crystal domains on real hardware (reproduced in `Mindset_MiSTer` from a single `28.636363 MHz` = `315/11 MHz` master PLL with exact zero-drift rational dividers):

| Subsystem | Frequency | Source / Derivation | Purpose |
| :--- | :---: | :--- | :--- |
| **VDP Dot Clock** | `14.318181 MHz` | 4× NTSC colorburst (`3.579545 MHz × 4`) | High-res 640-pixel scanout (`28.636363 MHz` for progressive 752×480 scandoubled output) |
| **System MCU (`i8042`)** | `7.159091 MHz` | `14.318181 MHz ÷ 2` | RTC/NVRAM, front-panel LEDs, module ID control, keyboard serial RX |
| **Sound MCU(s) (`i8042`)** | `12.000000 MHz` | Dedicated `12 MHz` crystal | 4-voice TDM synthesis, 375 kHz DAC update / reconstruction filtering |
| **CPU (`i80186` CLKOUT)** | `6.000000 MHz` | `12 MHz ÷ 2` | Main 16-bit CPU execution clock |
| **80186 Timers & RS-232** | `1.500000 MHz` | `CLKOUT ÷ 4` (`6 MHz ÷ 4`) | 80186 internal Timer 0/1/2 prescaler; INS8250 UART reference clock |
| **Keyboard MCU (`i8749`)** | `6.000000 MHz` | Local 6 MHz resonator/crystal | 11×9 key matrix scan, mouse/joystick polling, serial TX to System MCU |
| **Floppy Controller (`i8272A`)** | `8.000000 MHz` | `16 MHz ÷ 2` | Double-density 5.25" floppy MFM timing |

> **Timing Note:** Because the BIOS POST **System Timer Test** compares CPU loop execution speed against the `1.5 MHz` 80186 internal timers, authentic `6.000 MHz` CPU pacing (matching real 80186 instruction/branch/bus cycle timing) is required for POST to pass.

---

## Intel 80186 CPU & Integrated Peripheral Control Block (PCB)

The Intel 80186 integrates several peripherals into a **256-byte relocatable Peripheral Control Block (PCB)** controlled by the Relocation Register (`RELREG`, PCB offset `0xFE`, reset default `0x20FF` → I/O `0xFF00–0xFFFF`).

| PCB Offset | Subsystem | Notes |
| :---: | :--- | :--- |
| `0x20–0x3E` | **Interrupt Controller** | Manages Timer 0–2, DMA 0–1, and external `INT0–INT3`, plus EOI, Poll, Priority Mask, and In-Service registers |
| `0x50–0x66` | **3× 16-Bit Timers** | Clocked at `1.5 MHz` (`CLKOUT/4`). Timer 0 drives the system tick (`INT 08h`, 18.2 times a second unless changed); Timer 2 can prescale Timers 0/1 or pace DMA |
| `0xA0–0xA8` | **Chip-Select Unit** | `UMCS` (Upper ROM), `LMCS` (Lower RAM), `PACS`, `MMCS`, `MPCS` — also configures cartridge memory wait states (0 or 1 wait state) |
| `0xC0–0xDA` | **2-Channel DMA Controller** | Bus-master memory↔memory, memory↔I/O, and I/O↔I/O (8- or 16-bit, synchronized or unsynchronized bursts) |
| `0xFE` | **Relocation Register (`RELREG`)** | Bit 12 selects I/O (`0`) vs Memory (`1`) space; bits `[11:0]` set the 256-byte base |

### Bus Arbitration Priority

Multiple bus masters share the 20-bit system address bus (`1 MB` address space):

1. **80186 DMA Controller** (highest priority)
2. **Graphics Co-Processor (GCP Blitter)** (holds the bus while executing blit descriptors)
3. **80186 CPU** (data accesses and instruction prefetch)

---

## System Memory Map (1 MB Address Space)

```mermaid
flowchart TB
    M0["0x00000 - 0x07FFF (32 KB) - On-Board RAM (IVT, BIOS Data, User)"]
    M1["0x08000 - 0x3FFFF (224 KB) - Expansion Unit RAM (256 KB Std)"]
    M2["0x40000 - 0x7FFFF (256 KB) - Extended RAM (384 KB M1001 / 512 KB Mindset II)"]
    M3["0x80000 - 0x9FFFF (128 KB) - Front Cartridge Slot 1 (Left ROM/NVRAM)"]
    M4["0xA0000 - 0xB7FFF (96 KB) - Unmapped on M1001 (Extra VRAM on Mindset II)"]
    M5["0xB8000 - 0xBFFFF (32 KB) - Dual-Ported VRAM (32,000 B Screen + 768 B GCP/BIOS)"]
    M6["0xC0000 - 0xDFFFF (128 KB) - Front Cartridge Slot 2 (Right ROM/NVRAM)"]
    M7["0xE0000 - 0xF7FFF (96 KB) - Unmapped"]
    M8["0xF8000 - 0xFFFFF (32 KB) - System BIOS ROM (40 KB on Mindset II, Reset 0xFFFF0)"]
    M0 --- M1 --- M2 --- M3 --- M4 --- M5 --- M6 --- M7 --- M8
```

Compiled from *Mindset Software Developers Guide* (Appendix D) and `Mindset_MiSTer` RTL:

| Physical Address | Size | Region | Notes |
| :--- | ---: | :--- | :--- |
| `0x00000–0x07FFF` | 32 KB | **On-Board System RAM** | Base M1001 user RAM (includes IVT at `0x00000–0x003FF` and BIOS Data Area at `0x00400`) |
| `0x08000–0x3FFFF` | 224 KB | **Expansion System RAM** | Supplied by stacked Expansion Unit (total **256 KB** standard; optional expansion up to 384 KB on M1001, or 512 KB on Mindset II) |
| `0x40000–0x7FFFF` | 256 KB | **Reserved / Extended RAM** | Reserved on standard 256 KB M1001; populated up to `0x5FFFF` (384 KB) or `0x7FFFF` (512 KB on Mindset II) |
| `0x80000–0x9FFFF` | 128 KB | **Front Cartridge Slot 1 (Left)** | Up to 128 KB ROM or battery-backed RAM. Hybrid cartridges (e.g., Hard Disk BIOS v1.02) map ROM in `0x80000–0x8FFFF` and 4 KB NVRAM at `0x90000–0x90FFF` (mirrored) |
| `0xA0000–0xB7FFF` | 96 KB | **Reserved** | Unmapped on M1001 |
| `0xB8000–0xBFFFF` | 32 KB | **Video RAM (VRAM)** | Dual-ported frame buffer. Visible screen occupies up to 32,000 bytes (`0xB8000–0xBFCFF`); top **768 bytes** (`0xBFD00–0xBFFFF`) are BIOS/GCP reserved scratchpad (including GCP mailbox at `0xBFD74–0xBFD7B`) |
| `0xC0000–0xDFFFF` | 128 KB | **Front Cartridge Slot 2 (Right)** | Up to 128 KB ROM or battery-backed RAM (hybrid NVRAM window at `0xD0000–0xDFFFF`) |
| `0xE0000–0xF7FFF` | 96 KB | **Reserved** | Unmapped on M1001 |
| `0xF8000–0xFFFFF` | 32 KB | **Main System BIOS ROM** | Interleaved 16-bit ROM (`1.7_lo.u60` even bytes + `1.7_hi.u59` odd bytes); 80186 reset vector at `0xFFFF0` |

> **VRAM Reserved Area (`0xBFD00–0xBFFFF`):** Notice that `32,000` bytes (`0x7D00`) leaves `768` bytes (`0x300`) at the top of the 32 KB VRAM bank (`0xBFD00–0xBFFFF`). The ROM BIOS uses this region for internal state and the **GCP Blitter hardware mailbox** (`0xBFD74–0xBFD7B`).

---

## System I/O Port Map

The Mindset splits the 64 KB x86 I/O space into two halves:
- **`0x0000–0x7FFF`**: **IBM PC Hardware I/O Trap Window** (captured into a FIFO so the BIOS can emulate standard PC peripherals such as CGA/MDA/PIT/PPI in software).
- **`0x8000–0xFFFF`**: **Native Mindset Hardware & 80186 PCB** (`0xFF00–0xFFFF` by default).

| I/O Address | Width / Access | Device | Register Description |
| :--- | :---: | :--- | :--- |
| `0x0000–0x7FFF` | R/W | **IBM PC I/O Trap Window** | Any access (when enabled) pushes a 2-word record into the trap FIFO and asserts `DRQ1` |
| `0x8040–0x8041` | 16-bit R | **I/O Trap FIFO** | DMA Channel 1 reads trapped `{is_read, addr[14:0]}` and `wdata` words |
| `0x8044–0x8045` | W | **I/O Trap Enable** | Enables capturing I/O cycles in `0x0000–0x7FFF` |
| `0x8048–0x8049` | R | **I/O Trap IRQ Clear** | Clears latched `trap_int` (returns `0x0000`) |
| `0x804C–0x804D` | R | **I/O Trap Disable** | Disables trap and flushes FIFO (used when FDC or SASI HD owns DMA1) |
| `0x8050` | 8-bit W | **FDC Control** | Bit 2: 1-shot FDC reset; Bit 1: motor on; Bit 0: drive select (`0=A:`, `1=B:`) |
| `0x8054` | 8-bit R/W | **FDC DMA Data** | Data port for DMA1 sector transfers; decrements terminal count |
| `0x8058–0x8059` | 16-bit W | **FDC DMA Terminal Count** | Sets `N-1` transfer count before pulsing `TC` to `i8272A` |
| `0x805C–0x805D` | R | **FDC IRQ Clear** | Clears latched FDC interrupt (returns `0x0000`) |
| `0x8060` | 8-bit R | **FDC Main Status (`MSR`)** | Intel `i8272A` Main Status Register |
| `0x8062` | 8-bit R/W | **FDC Data FIFO** | Intel `i8272A` Command / Non-DMA Data / Result FIFO |
| `0x8080–0x80BF` | 8-bit (low byte) | **Rear Module Slot 0** | `module_id_mode=1`: Module ID; `0`: device registers (e.g. Stereo Sound `i8042`, ID `0x13`) |
| `0x80C0–0x80FF` | 8-bit (low byte) | **Rear Module Slot 1** | `module_id_mode=1`: Module ID; `0`: device registers (e.g. RS-232 `INS8250`, ID `0x73`/`0xF3`) |
| `0x8100–0x813F` | 8-bit (low byte) | **Rear Module Slot 2** | `module_id_mode=1`: Module ID; `0`: device registers (e.g. SASI HD Adapter, ID `0xEF`) |
| `0x8140–0x81FF` | 8-bit (low byte) | **Rear Module Slots 3–5** | Expansion Unit rear slots (`base = 0x8080 + N × 0x40`, 64 bytes per slot). Building your own: [Module Maker's Guide](module-guide.md) |
| `0x8280–0x8283` | 8-bit (`A1` = `A0`) | **System MCU (`i8042`)** | `+0` (`0x8280`): Data R/W; `+2` (`0x8282`): Status R / Command W |
| `0x82A0–0x82A3` | 8-bit (`A1` = `A0`) | **On-Board Sound MCU (`i8042`)** | `+0` (`0x82A0`): Data R/W; `+2` (`0x82A2`): Status R / Command W |
| `0x8300–0x8301` | 16-bit W | **GCP Blitter Trigger** | Write triggers bus-master execution of blit mailbox at `0xBFD76–0xBFD7B` |
| `0x8320–0x8321` | 16-bit R/W | **VDP Data (`dispreg`)** | Multiplexed register selected by `dispctrl[6:4]` (read) or `dispctrl[2:0]` (write) |
| `0x8322–0x8323` | 16-bit R/W | **VDP Control (`dispctrl`)** | Display mode, bank select, IBM interleave, pixel depth/width, `rreg`/`wreg` mux |
| `0xFF00–0xFFFF` | 16-bit R/W | **80186 PCB** | Default location of Intel 80186 internal Peripheral Control Block (`RELREG` relocatable) |

> **16-Bit Bus Alignment Note:** 8-bit peripherals (`i8042`, `i8272A`, `INS8250`, SASI) sit on the low byte of the 16-bit 80186 bus (`A0` unused / even byte addresses), so consecutive device registers appear at **stride `+2`** (`+0`, `+2`, `+4`, …).

---

## Hardware Interrupt & DMA Routing

### 80186 External Interrupts (`INT0–INT3`) & Timers

| 80186 Line | Vector | BIOS Name | Priority (0=High) | Connected Hardware Sources |
| :--- | :---: | :--- | :---: | :--- |
| **Timer 0** | `0x08` | Timer Interrupt | 4 | 80186 Timer 0 (18.2 times a second by default; drives `INT 1Ch` & TOD) |
| **DMA 0** | `0x0A` | Refresh / DMA 0 | 1 | 80186 DMA Channel 0 |
| **DMA 1** | `0x0B` | DMA 1 | — | 80186 DMA Channel 1 (servicing FDC, I/O Trap, or SASI HD) |
| **`INT0`** | `0x0C` | **Module IRQ** | 3 | Wired-OR of: FDC `INTRQ`, IBM PC I/O Trap `trap_int`, RS-232 UART IRQ, and Rear Expansion Module IRQs |
| **`INT1`** | `0x0D` | **Late VBLANK** | 5 | VDP vertical flyback interrupt (~100 µs pulse at start of VBlank); BIOS updates palette & flips double buffer here |
| **`INT2`** | `0x0E` | **Display Interrupt** | 6 | VDP programmable scanline interrupt (default line 199 / early VBlank); invokes user `FAR CALL` handler |
| **`INT3`** | `0x0F` | **Keyboard / System MCU** | 2 | System `i8042` MCU `~P2[7]` (keyboard/mouse/RTC alarm/system events) |

### 80186 DMA Requests (`DRQ0–DRQ1`)

- **`DRQ1`**: Shared (wired-OR) by:
  1. **IBM PC I/O Trap FIFO** (`0x8040`) — drains trapped 2-word records into RAM
  2. **Intel `i8272A` Floppy Controller** (`0x8054`) — transfers 512-byte sectors to/from RAM
  3. **SASI Hard Disk Adapter** (`0x8130`) — transfers 512/516-byte sectors to/from RAM (Hard Disk BIOS v1.02 disables the I/O trap via `0x804C` while owning DMA1)

---

## IBM PC Hardware I/O Trap Mechanism

One of the Mindset's cleverest engineering features is its **hardware I/O trap** (`0x0000–0x7FFF`), designed so IBM PC software that directly writes to PC I/O ports (such as CGA CRTC ports `0x3D4/0x3D5`, mode control `0x3D8`, color select `0x3D9`, or parallel/serial/timer ports) can be intercepted by the Mindset BIOS without crashing or requiring IBM-identical hardware:

1. When enabled (write to `0x8044`), any CPU `IN` or `OUT` instruction targeting an address in `0x0000–0x7FFF` pushes a **2-word record** into an 8-word hardware FIFO:
   - **Word 0**: `{is_read, addr[14:0]}` (bit 15 = `1` for `IN`, `0` for `OUT`)
   - **Word 1**: `0x0000` for `IN`, or the 16-bit written value `wdata` for `OUT`
2. Pushing to the FIFO asserts `trap_drq` (`DRQ1`), causing **80186 DMA Channel 1** to automatically transfer the trapped words from `0x8040` into a BIOS buffer in RAM.
3. Once the FIFO drains, the trap hardware deasserts `DRQ1` and latches `trap_int` onto **`INT0`**, waking the BIOS trap handler to emulate the IBM PC I/O operation (e.g., translating CGA register writes into VDP/GCP commands).
4. The BIOS acknowledges `trap_int` by reading `0x8048`.
5. Whenever the FDC BIOS or Hard Disk BIOS needs exclusive ownership of DMA Channel 1, it reads `0x804C` to disable and flush the trap, then re-enables it via `0x8044` afterward.

---

## See Also

- [Memory and Port Map](memory-and-ports.md): everything on one page
- [Graphics Subsystem (VDP & GCP)](graphics-vdp-gcp.md)
- [Accuracy Test](accuracy-test.md)
- [Peripherals, MCUs & Storage](peripherals-and-storage.md)
- [ROM BIOS Reference](bios-reference.md)
