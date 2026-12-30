# Reading the Schematics

[← Back to README](../README.md)

Mindset's own circuit drawings survive. This page says which sheet shows what, and what we learned from them. You need it if you repair a Mindset, build a module, or want to know how something really works.

**Where they are:** at [Bitsavers](https://bitsavers.org/pdf/mindset/schematic_set/), in the folder `schematic_set/`. We do not copy them here.

> **The CPU sheets are not quite those of the first Mindset.** Somebody has changed them with a pen for 128 KB of video memory. What is crossed out belongs to the older version. See [A Schematic Changed by Hand](mindset-ii.md#a-schematic-changed-by-hand).

---

## How to Read Them

- **`+` and `−` before a name** say when the signal is active: `+RESET` is high during a reset, `−RESET` is low.
- **Small numbers on a line** are the sheets where it goes on. They are *not* the numbers of the files. Sheet 1 is `cpu_05.tif`, for example.
- **`U78`** is a chip, `J` a connector, `R` a resistor, `C` a capacitor. The [Repair Guide](repair-guide.md) uses the same numbers.
- **`TRKL CHRG`** is the supply that stays on while the computer is switched off.
- **Three old names** are not explained in the drawings:

| In the drawings | On our pages |
| :--- | :--- |
| `RHB` | Graphics chip, GCP |
| Read Processor, `RP` | Display chip, VDP |
| Frame Buffer | Video memory |

---

## Which Sheet Shows What

### Main board, 100062-004

| Sheet | File | Contents |
| :---: | :--- | :--- |
| 1 | `cpu_05.tif` | **The processor**, its interrupts, address latches, and the circuit that catches PC ports |
| 2 | `cpu_23.tif` | **Address decoder**, with tables of [all ports](memory-and-ports.md#what-the-schematic-says) and memory areas |
| 3 | `cpu_01.tif` | ROM chips, jumpers for their size, lists of parts and unused gates |
| 4 | `cpu_03.tif` | Timing of the main memory |
| 5 | `cpu_14.tif` | 32 KB of main memory. Changed by hand |
| 6 | `cpu_06.tif` | **System MCU, sound chip**, lights, beeper, power relay, keyboard plug |
| 7 | `cpu_24.tif` | Clocks, power supply plug, wait state for cartridges |
| 8 | `cpu_04.tif` | Both cartridge slots |
| 9 | `cpu_07.tif` | Plug to the backplane with the modules |
| 10 | `cpu_13.tif` | The graphics chip |
| 11 | `cpu_11.tif` | Address latches of the graphics bus |
| 12 | `cpu_02.tif` | Between the processor and the graphics bus |
| 13 | `cpu_12.tif` | Who gets the video memory next |
| 14 | `cpu_10.tif` | Timing of the video memory |
| 15 | `cpu_16.tif` | Video memory. Changed by hand |
| 16 | `cpu_09.tif` | **The display chip**, colors, and all picture outputs |
| 17 | `cpu_15.tif` | A plug for testing the board |

### Other boards

| File | Contents |
| :--- | :--- |
| `cpu_08.tif` | Backplane, part of its lines |
| `expansion_01.tif` | Expansion Unit: power |
| `expansion_02.tif` | **Table of the floppy's and the port catcher's registers**, `8040` to `805C` |
| `expansion_03.tif`, `expansion_04.tif` | Port catcher: it remembers the address and the data |
| `expansion_05.tif`, `expansion_06.tif` | Two circuits that separate the floppy's data from its clock |
| `expansion_07.tif`, `expansion_08.tif` | Port catcher: order of events, and its decoder |
| `cpu_17.tif`, `cpu_18.tif`, `cpu_19.tif` | Expansion Unit: memory timing, floppy clocks, transfer counter. The names of these files are misleading |
| `cpu_20.tif`, `cpu_21.tif`, `cpu_22.tif` | Expansion Unit: the floppy controller, and the plugs of both drives |
| `keyboard_01.tif`, `keyboard_02.tif` | Two versions of the keyboard, 100064-001 and -004 |
| `rs232_01.tif` | RS-232 module, 100107-001 |
| `sasi_01.tif` | Hard disk module |
| `128k_nrvam.tif` | How to change an 8 KB RAM cartridge to 128 KB. Made with a computer, unlike the others. It has no name or date |

`rs232_02.tif` and `sasi_02.tif` are there too. We have not described them.

---

## What the Drawings Tell Us

### Reading a PC port

**Settled: the hardware raises `NMI`.** Sheet 1 has a part called *IBM I/O Trap Logic*. It pulls the processor's `NMI` when all three are true:

- the access is to a port, not to memory
- address line 15 is 0, so the port is below `8000h`
- the processor reads

So far we knew this only from the code of the BIOS. [What the BIOS then does](bios-reference.md#emulated-ibm-pc-ports).

**Writing is caught elsewhere:** by latches on the board of the Expansion Unit. By these drawings, a Mindset without that unit cannot catch writes to PC ports.

### Interrupts and DMA

| Pin of the 80186 | Comes from |
| :--- | :--- |
| `INT0` | Modules, floppy, port catcher (`MOD IRQ`) |
| `INT1` | Display chip, end of the picture (`VBLK`) |
| `INT2` | Display chip, early (`ERLY VBLK`) |
| `INT3` | System MCU or graphics chip. The BIOS has to find out which |
| `NMI` | Reading a PC port |
| `TEST` | Graphics chip is busy |
| `DRQ0` | Always off. DMA 0 is started by timer 2, to refresh the memory |
| `DRQ1` | Floppy and port catcher. No pin of a module slot leads here |

**`TEST` is interesting for programs.** The processor's `WAIT` instruction stops until this pin allows it to go on. So one byte is enough to wait for the graphics chip. Mindset's BIOS does that itself, in about 15 places, in both versions. The [accuracy test](accuracy-test.md#6-undocumented-the-graphics-chip) checks it.

### Clocks

| Clock | From | Speed |
| :--- | :--- | :--- |
| Processor | Crystal `Y4`, 12 MHz, halved in the 80186 | 6 MHz |
| Picture | Oscillator `U61` | 14.31818 MHz ± 400 Hz |
| System MCU | The picture's clock, halved | 7.16 MHz |
| Sound chip | Its own crystal `Y2` | 12 MHz |
| Floppy | Its own oscillator in the Expansion Unit, 16 MHz | 8 MHz |
| Keyboard | Its own crystal | 6 MHz |

### The module connector

These were open questions in the [Module Maker's Guide](module-guide.md#the-connector):

| Pin | Answer | How we know |
| :---: | :--- | :--- |
| 25 `RESET` | **High while the computer resets** | It comes from the 80186's `RESET` pin through a buffer that does not invert (`U77`). The hard disk drawing calls it `*RESET`, but does not use it |
| 26 `CLOCK 0` | **A short low pulse 18.2 times a second** | It is the output of timer 0, the system clock. A program that changes the timer changes this, too |
| 27 `CLOCK 1` | 1.5 MHz, as we thought | It is the output of timer 1, which the BIOS sets to 1 |
| 34 `SYSCLK` | **6 MHz** | It is the processor's clock, also through `U77` |
| 32, 33 `AUDIO IN`, `AUDIO OUT` | **Probably connected to nothing** | Sheet 9 gives no other sheet for them. The sound chip goes only to the socket at the back and to the TV output |

The drawings show the wires. How strong and clean the signals are can only be measured.

### Ports

- **`82C0` and `82E0` are spare**, and nothing is connected at `8200`. See [What the Schematic Says](memory-and-ports.md#what-the-schematic-says).
- **The decoder looks at two address lines** in the area of the graphics chips. So it selects the graphics chip at every port from `8300` to `831E`, and the display chip from `8320` to `833E`. The graphics chip gets nothing but a start signal, so all 16 even ports should start it.
- **It does not look at reading or writing.** Reading `8300` should start the graphics chip as well. Our programs only use the known ports, and yours should, too. The [accuracy test](accuracy-test.md#6-undocumented-the-graphics-chip) asks a real Mindset about both.

### The System MCU

It does more than keyboard and clock. All its pins on sheet 6:

| Pin | Signal | What for |
| :---: | :--- | :--- |
| `P10` | `LONG RESET` | Resets modules, sound and graphics |
| `P11` | `AUX OUT` | [Auxiliary output](bios-reference.md), through an inverter |
| `P12` | | Auxiliary input |
| `P13` | `−WAKE UP` | A module wants the computer to switch on |
| `P14` | `FREQ SEL` | Channel of a radio receiver, see below |
| `P15` | `−CMD EN` | Lets the processor's read and write signals out |
| `P16` | `−186 RESET` | Resets the processor |
| `P17` | `−RHB INTR` | Tells it that the graphics chip interrupts |
| `P20` | `−YEL LED` | Yellow light |
| `P21` | `LED` | Green light |
| `P22` | `−POWER ON` | The relay that switches the computer on |
| `P23` | `CART WAIT` | A wait state for cartridges |
| `P24` | `B/W` | Black and white |
| `P25` | | Beeper |
| `P26` | `−MOD ID` | Modules answer with their number |
| `P27` | `−KB INTR` | Interrupts the processor |

The **red light** is connected to the power and nothing else. No program can switch it.

**A wireless keyboard was planned.** Sheet 6 has an *FM receiver* with two channels. Its data goes the same way as that of the keyboard plug, and a plugged-in keyboard switches it off. We know of no Mindset that has it.

---

## What Has Been Checked

| Checked | How |
| :--- | :--- |
| All 37 files in the tables above | Looked at. The sheets for sound, processor, decoder, modules, main and video memory were read closely, the others only for what they contain |
| Speed of `CLOCK 0` and `CLOCK 1` | Calculated from the values that BIOS 1.07 gives the timers |
| The `NMI`, the interrupts and the ports | Agree with the code of the BIOS |
| **On a real Mindset** | **Nothing.** A drawing also can be wrong, or older than the machine |

## See Also

- [Every Chip and What It Does](chips.md)
- [A Replacement Keyboard](replacement-keyboard.md), [A Mouse or Joystick](mouse-and-joystick.md), [Replacing the Power Supply](power-supply.md), [Modern Screens and Drives](modern-screens-and-drives.md)
- [Hardware Architecture](hardware-architecture.md)
- [Memory and Port Map](memory-and-ports.md)
- [Module Maker's Guide](module-guide.md)
- [Repair Guide](repair-guide.md)
- [What We Still Don't Know](open-questions.md)
