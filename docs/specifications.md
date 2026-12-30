# Full Specifications

[← Back to README](../README.md)

Everything about the original **Mindset Personal Computer (M1001, 1984)** in one place. The [Mindset II](mindset-ii.md#mindset-i-m1001-vs-mindset-ii-m1000ii--m1500-comparison) has a page of its own.

The letter shows where a number comes from:

| | Source |
| :---: | :--- |
| **M** | Mindset's own *Service Manual* (April 1984), brochure (1984) or *Software Developers Guide* (1984) |
| **T** | The technical pages of this repository: drawings, disassembled programs, and work on emulators |
| **C** | Calculated from the others |

---

## Size and Weight

| Part | Width | Depth | Height | Weight | |
| :--- | ---: | ---: | ---: | ---: | :---: |
| System Unit | 16.0 in (406 mm) | 12.2 in (310 mm) | 2.8 in (71 mm) | 6.0 lb (2.7 kg) | M |
| Expansion Unit, one drive | 16.0 in (406 mm) | 12.2 in (310 mm) | 2.5 in (64 mm) | 7.5 lb (3.4 kg) | M |
| Expansion Unit, two drives | the same | the same | the same | 11.0 lb (5.0 kg) | M |
| Keyboard | 16.0 in (406 mm) | 7.0 in (178 mm) | 9° slope | 3.0 lb (1.4 kg) | M |
| Module, single width | 4.1 in (104 mm) | 3.1 in (79 mm) | 1.1 in (28 mm) | | M |
| Module, double width | 8.2 in (208 mm) | 3.1 in (79 mm) | 1.1 in (28 mm) | | M |
| Cartridge | 3.2 in (81 mm) | 3.8 in (97 mm) | 1.0 in (25 mm) | | M |

- A full system with two drives and keyboard weighs 20 lb (9.1 kg). **C**
- The Expansion Unit sits on top of the System Unit without cables, and carries up to 25 lb (11 kg), such as a monitor. **M**
- The brochure says that the System Unit is 1.2 inches deep. That is a misprint for 12.2.

## Power

| | | |
| :--- | :--- | :---: |
| Mains | 110 V AC, 60 Hz | M |
| Power | 50 W | M |
| Voltages | +5 V (± 2.5%), +12 V and −12 V (± 5%), and a 5 V *trickle charge* that stays on while the computer is switched off | M |
| Power switch | On the back of the keyboard. It works a relay in the System Unit | M |

What each part uses, all from **M**:

| Part | +5 V | +12 V | −12 V | Trickle |
| :--- | ---: | ---: | ---: | ---: |
| System Unit | 1500 mA | 150 mA | 10 mA | 160 mA |
| Keyboard | | 200 mA | | |
| Expansion Unit with all memory | 1000 mA | | | |
| Each floppy drive | 600 mA | 250 mA, 650 mA while running | | |

For modules and cartridges, see [Module Maker's Guide](module-guide.md#power) and [Cartridge Maker's Guide](cartridge-guide.md#the-connector). Where to measure: [Repair Guide](repair-guide.md#no-power). What can replace the supply: [Replacing the Power Supply](power-supply.md).

---

## Processor

| | | |
| :--- | :--- | :---: |
| Type | Intel 80186, 16-bit, runs 8086 and 8088 programs | M |
| Clock | 6 MHz, one cycle is 166 ns | M |
| Data bus | 16 bits, 4 MB per second | M |
| Address space | 1 MB (20 address lines) | M |
| Built into the chip | Interrupt controller, 3 timers of 16 bits (1.5 MHz), 2 DMA channels, chip selects | T |
| Math coprocessor | None. We know of no socket for one | T |

## Other Processors

| Chip | Clock | Job | |
| :--- | ---: | :--- | :---: |
| Graphics processor (GCP), Mindset's own | — | Copies and fills areas of the picture | M, T |
| Display processor (VDP), Mindset's own | 14.318 MHz | Makes the picture, holds the colors | T |
| Sound processor, Intel 8042 | 12 MHz | Sound | T |
| Supervisory processor, Intel 8042 | 7.159 MHz | Keyboard data, clock, settings, lights, beeper | T |
| Keyboard processor, Intel 8749 | 6 MHz | Keys, mouse and joystick | T |
| Floppy controller, Intel 8272 | 8 MHz | In the Expansion Unit | M, T |

## Memory

| | Size | |
| :--- | :--- | :---: |
| RAM in the System Unit | 32 KB | M |
| With the smallest Expansion Unit | 128 KB (+ 96 KB) | M |
| With a full Expansion Unit | 256 KB (+ 224 KB, in steps of 32 KB) | M |
| With a memory module (M1008) | 384 KB | T |
| Picture memory | 32 KB, separate from the RAM | M |
| ROM | 32 KB, with BIOS and graphics functions | M |
| Cartridges | Up to 128 KB in each of two slots | T |
| Settings and clock | 32 bytes, kept while the power cord is in | T |

[Memory map](hardware-architecture.md#system-memory-map-1-mb-address-space)

---

## Graphics

| Resolution | Colors | Two pictures in memory? | Interlaced |
| :---: | :---: | :---: | :---: |
| 320 × 200 | 2 | Yes | No |
| 320 × 200 | 4 | Yes | No |
| 320 × 200 | 16 | No | No |
| 640 × 200 | 2 | Yes | No |
| 640 × 200 | 4 | No | No |
| 320 × 400 | 4 | No | Yes |
| 640 × 400 | 2 | No | Yes |

These seven modes are from **M**. Also:

| | | |
| :--- | :--- | :---: |
| Colors | 16 at a time out of 512 on a TV or composite monitor. An RGB monitor on the base model shows 16 fixed colors | T |
| Text | 40 × 25 or 80 × 25 characters of 8 × 8 dots, in 2 colors | M |
| IBM PC modes | 320 × 200 with 4 colors, 640 × 200 with 2, and text | M, T |
| Pictures per second | 59.94 (NTSC) | T |
| In hardware | Block copy and fill with logical operations, transparent color, clipping, collision detection | T |
| In the BIOS | Lines, polygons, ellipses and text | T |
| Interrupts | At the end of the picture, and at a line of your choice | T |

[Graphics subsystem](graphics-vdp-gcp.md)

## Sound

| | | |
| :--- | :--- | :---: |
| Voices | 4 (music), 3 (sound effects), or 6 (simple), plus a direct mode for recorded sound | M, T |
| Effects | Rising and falling volume, vibrato, tremolo, gliding notes, noise | T |
| Highest note | 5000 Hz with 4 or 6 voices, about 4080 Hz with 3 | C |
| Converter | 8 bits, with 8 more bits for the volume | T |
| Stereo | With the Stereo Module, a second sound processor for the right channel: up to 12 voices | M, T |
| Beeper | Separate, for warnings | M |

[Sound subsystem](sound-processor.md)

---

## Disks

| | | |
| :--- | :--- | :---: |
| Drives | One or two, 5¼ inch, half height, in the Expansion Unit | M |
| Capacity | 360 KB, double-sided, double-density, soft-sectored | M |
| Layout | 40 tracks, 2 sides, 9 sectors of 512 bytes | T |
| Also reads and writes | 160, 180 and 320 KB | T |
| Hard disk | With a module and a cartridge: 10, 20 or 57 MB | T |

## Keyboard, Mouse and Joystick

| | | |
| :--- | :--- | :---: |
| Keyboard | Separate, 84 keys, 10 of them function keys, keys repeat | M |
| Cable | 6 feet (1.8 m), coiled, can be unplugged | M |
| Connectors | Two, one on each side, for mouse or joystick | M |
| Mouse | Two buttons | M |
| Joystick | Returns to the center, buttons on both sides | M |
| Joystick signals | Digital: up, down, left, right and two buttons | T |

## Connectors

**On the back of the System Unit**, all from **M**:

| Connector | For |
| :--- | :--- |
| Audio Left | Amplifier |
| Composite Video | Color or black-and-white monitor |
| TV/RF | TV set, picture and sound, with a switch for channel 3 or 4 |
| RGB Video | RGB color monitor. Digital on the base model, [analog on others](../README.md#model-variants) |
| Ext Sync | Set aside for later. Used by the video production models |
| Aux In, Aux Out | Set aside for later |
| Three module slots | [Modules](#modules) |

**On the front:** two cartridge slots with a locking knob, and red (power), green and yellow lights. A program can switch the green and yellow ones.

**On the back of the Expansion Unit:** three more module slots.

## Modules

| Module | Width | What it does | |
| :--- | :---: | :--- | :---: |
| Printer | Single | Parallel printer port | M |
| RS-232-C | Single | Serial port, 110 to 9600 baud | M |
| Stereo Sound | Single | Right sound channel | M |
| Modem 300 | Double | 300 baud, dials and answers by itself, tone and pulse dialing | M |
| Modem 1200 | Double | 1200 and 300 baud, the same, plus redial, voice, and switching the computer on when called | M |
| Hard disk | — | SASI connection for a hard disk | T |
| Memory (M1008) | — | 128 KB of RAM | T |

A double-width module takes two of the three slots. [How modules work](module-guide.md)

## Cartridges

| Type | | |
| :--- | :--- | :---: |
| ROM | Programs such as GW-BASIC, started without a disk | M |
| RAM | 8 KB. A battery keeps the contents for up to 5 months and charges in 24 hours | M |
| ROM and RAM | Both in one | M |

---

## Software

| | | |
| :--- | :--- | :---: |
| Operating system | MS-DOS 2.0 | M |
| Language | Microsoft GW-BASIC, on disk or cartridge | M |
| In ROM | BIOS that works like the IBM PC's, self-test, configuration screen | M |
| IBM PC programs | Many run, [but not all](pc-compatibility.md) | T |

## Price in 1984

| | |
| :--- | ---: |
| System Unit with 32 KB | $1,099 |
| With 128 KB and one drive | $1,798 |
| With 256 KB and two drives | $2,398 |

These prices are repeated from our [Mindset II page](mindset-ii.md). We have not checked them against a price list of 1984.

---

## What Is Missing

We found no numbers from Mindset for temperature, humidity, noise, the weight of modules, or a version for 220–240 V. If you have a document that gives them, please open an [issue](https://github.com/thePublicer/mindset_computer_doc/issues).

## See Also

- [Hardware Architecture](hardware-architecture.md)
- [Peripherals, MCUs & Storage](peripherals-and-storage.md)
- [Mindset II](mindset-ii.md)
- [Resources, ROMs & Preservation](resources-and-preservation.md)
