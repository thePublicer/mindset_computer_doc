# BIOS Walkthrough: From Power-On to the DOS Prompt

[← Back to README](../README.md)

What the Mindset's ROM does between the power switch and `A>`, in order, with the addresses to look at in BIOS **1.07** (M1001) and **2.10** (Mindset II). It comes from reading a disassembly of both, and most of what you can see on the screen was also checked in the [Mindset_Rust](https://github.com/thePublicer/Mindset_Rust) emulator ([what was checked](#how-this-was-checked)).

The ROM itself is not included. To follow along with your own dump:

```bash
tools/disasm.py boot.rom --at F800:0000 --lines 60        # BIOS 1.07
tools/disasm.py mindset2.rom --at F000:0000 --lines 60    # BIOS 2.10
```

---

## The Short Version

1. **Set up**: interrupts off, chip selects programmed.
2. **Test**: first 32 KB of RAM, timers, DMA, ROM checksum, display RAM.
3. **Screen on**: read the saved settings, print the version and any errors.
4. **Look around**: measure RAM, identify the rear modules, count the floppy drives.
5. **Decide**: after an error, wait for a key. If the settings were lost, show System Configuration instead of booting.
6. **Boot** (`INT 19h`): cartridge 1, cartridge 2 and the disk, in the saved order.
7. **Nothing found**: the turning MINDSET logo.

| Step | 1.07 | 2.10 |
| :--- | :--- | :--- |
| First instruction | `FFFF:0000` | `FFFF:0000` |
| Startup begins | `F800:0000` | `F000:0000` |
| RAM, timer and DMA tests | `F800:0065` | `F000:008D` |
| Interrupt vectors | `F800:0145` | `F000:0170` |
| ROM checksum | `F800:0185` | `F000:01B0` |
| Display RAM test | `F800:019F` | `F000:01CA` |
| Screen setup | `F800:59A6` | `F000:6031` |
| Measure and test RAM | `F800:01CA` | `F000:02BF` |
| Identify modules | `F800:0228` | `F000:0202` |
| Count floppy drives | `F800:030B` | `F000:035C` |
| Fixed disk | — | `F000:7CC9` |
| Settings valid? | `F800:0350` | `F000:03BD` |
| System Configuration | `F800:6DF5` | `F000:7533` |
| Bootstrap (`INT 19h`) | `F800:1030` | `F000:1030` |
| Logo | `F800:1AF0` | `F000:1ABA` |

---

## 1. First Instructions

An 80186 starts at `FFFF:0000`, 16 bytes below the top of memory. After a reset only the top 1 KB is mapped, so the code there first widens the ROM window (`UMCS`, port `FFA0h`, value `E03Ch`) and only then jumps to the start of the BIOS.

Startup then turns interrupts off, clears any left in service, points the stack at `0700:1000`, and programs the other [chip-select registers](hardware-architecture.md), which decide where RAM, cartridges and I/O appear.

Next it switches bit 0 of the System MCU's register 0 on, waits, and switches it off again. That looks like a reset pulse for other chips, but we have not confirmed what it is wired to. Reading 256 words of RAM follows, the usual way to wake up dynamic RAM.

## 2. Self-Tests Before the Screen Works

There is no picture yet, so each test only sets a bit in the word at `0040:001E`. The BIOS later shifts that word right 13 times and prints a message for each 1.

| Bit | Message | Test |
| :---: | :--- | :--- |
| 0 | `System RAM` | Write and read back the first 32 KB, all but its last 32 bytes |
| 1 | `System ROM` | All words of the ROM must add up to 0: 32 KB in 1.07, 64 KB in 2.10 |
| 2 | `Display RAM` | The same RAM test on 32 KB at `B800:0000` |
| 3 | `Expansion RAM` | The same on the rest of the RAM (step 4) |
| 4 | `System Timer` | Timer 2 must finish in time, and timer 0 neither too early nor too late |
| 5 | `DMA Controller` | Both channels copy 1 KB of `55h` from `1000h` to `2000h` |
| 6–10 | `Printer Module`, `RS-232-C Module`, `Real Time Clock`, `BSR Module` (2.10: `400 Line Module`), `Modem Module` | None: we found no code in the BIOS that sets these |
| 11 | `Graphics Co-processor` | A small test blit, during screen setup |
| 12 | `Display Processor` | Palette entries must read back as written, during screen setup |

- The timer test counts how long a loop takes, so it depends on the CPU running at its real speed. It is a good check for an emulator.
- The RAM test clears memory, except the word at `0040:0072`, which tells a restart from a cold start ([below](#restarting)).
- BIOS 2.10 beeps for bit 12 instead of writing the message.
- A serious fault in the first 32 KB leaves the screen dark, without any message. The [Repair Guide](repair-guide.md) has more about finding faults.
- To see an error message for yourself, change a byte of a copy of the ROM and start it in an emulator: `System ROM Test Failed`. `tools/biospatch.py checksum` makes such a copy valid again.

Between the tests, 32 interrupt vectors are copied to address 0, and `INT EEh` and `INT EFh` are added. Interrupts can then go on, starting with the one that refreshes the RAM.

## 3. The Screen Comes On

Screen setup reads two bytes that the System MCU keeps while the machine is switched off:

```asm
        mov     al,9Dh          ; the configuration byte
        call    mcu_read        ; answer in ah
        test    ah,20h          ; still valid?
```

If bit 5 is clear, the memory lost its power. The BIOS then uses position `6Dh` and a TV palette for now. Otherwise it takes the display type, the beeper setting and the screen position from there ([all the bits](peripherals-and-storage.md#the-two-settings-bytes)).

Then it prints its copyright line, version and `System Diagnostics in Progress`, followed by a line for each failed test.

## 4. What Is Plugged In

**RAM.** Starting from 32 KB, the BIOS writes a pattern at the start of each further 32 KB block until one does not answer, so it finds 512 KB at most. The result goes to `0040:0013`, where `INT 12h` reads it. Then it tests each block from the top down.

**Modules.** Bit 6 of MCU register 1 switches the rear slots to *module ID mode*: reading a slot now returns its type instead of its registers. The BIOS reads six slots, from port `8080h` in steps of `40h`. Before each read it writes `FFh` to the same port, which [home-made modules](module-guide.md) must put up with:

| ID (bit 7 ignored) | Used as |
| :---: | :--- |
| `73h`, `5Fh` | Serial port or 300-baud modem: port goes in the `COM` table at `0040:0000` |
| `70h` | Printer: port goes in the `LPT` table at `0040:0008` |
| `13h` | Stereo Sound Module |
| `6Fh` | Hard disk adapter (2.10 only) |

`INT EEh`, function `20h` returns the full table.

**Floppy drives.** If the controller answers a reset, there is one drive. If reading from drive B does not time out, there are two. `INT 11h` reports it.

Last, the [trap for PC ports](bios-reference.md#emulated-ibm-pc-ports) is armed.

## 5. Decision Time

- **A test failed**: `Press any key to continue...`. You can go on, and the machine will try to boot.
- **The settings are not valid**: System Configuration opens with a red `Power Fail`. It never returns; `Alt+Reset` starts everything again.
- **Otherwise**: `INT 19h`.

System Configuration stores each change at once. `Alt+Reset` only restarts, so there is no way to leave without saving.

## 6. Finding Something to Boot

`INT 19h` makes three rounds. The configuration byte gives cartridge 1 and cartridge 2 a round each, 0 to 2. The disk has no number of its own: it gets whichever round no cartridge claims.

```
for round = 0, 1, 2:
    if   (config & 3)      == round:  try cartridge 1
    elif (config >> 2 & 3) == round:  try cartridge 2
    else:                             try the disk
show the logo
```

So a cartridge with number 3 is never started. The BIOS screen cannot set that, but [`tools/nvram.py`](../tools/guides/bios-and-testing.md#saved-settings) can.

**A cartridge** starts if it has the `AD` header, is marked as ROM and has the auto-start bit ([header format](peripherals-and-storage.md)). The words must add up to 0; if not, you see `Bad Cartridge in Slot 1` and a key press *still starts it*. The jump goes to offset 8 of `8000:` or `C000:`. If the program cleans up the stack and returns, the next round begins.

**The disk** in drive A gets four tries (three in 2.10). The first sector goes to `0000:7C00`, as on a PC, and the BIOS jumps there without checking it for a signature. From then on MS-DOS's own boot sector is in charge.

If all three rounds find nothing, both versions show the turning MINDSET logo until you press `Alt+Reset` ([`tools/logo.py`](../tools/guides/bios-and-testing.md#the-turning-logo) can extract or replace it). They do not look for a disk again. Version 2.10 adds `Can't boot. Press ALT-RESET to restart.`

To choose what to start from at power-on, add a [boot menu](../tools/guides/bios-and-testing.md#the-boot-menu) to your own ROM.

## Restarting

`Alt+Reset` and `Ctrl+Alt+Del` store `1234h` at `0040:0072` and jump back to step 1. Unlike on a PC, **every test runs again**. Version 1.07 only uses the value while setting up the display, and 2.10 also waits less for the hard disk.

## What Changed in 2.10

- The ROM area is 64 KB instead of 32 KB, all covered by the checksum.
- **An early start for cartridges, with a bug.** 2.10 checks both slots for two extra markers. `RB` in the first two bytes is meant to start the cartridge before anything is tested, and `XB` to call it after the tests, both at offset 8. But the code at `F000:0083` and `F000:039F` pushes the two halves of the address in the wrong order, so it goes to `0008:8000`, in RAM, and the machine hangs. The [`cartstart` patch](../tools/guides/bios-and-testing.md#bios) swaps the two instructions, and then both work. An `XB` program returns with a far return and must leave `DS`, `CX` and `SI` as they were. For an unpatched BIOS, do not begin a cartridge with these letters. Version 1.07 ignores them.
- **Hard disk support is built in.** It looks for the adapter, waits for the drive to get ready, and prints `Fixed Disk Test Failed` if that goes wrong. In the disk round it tries the hard disk after drive A, and here it does check for the `55 AA` signature. On 1.07 this takes the [Hard Disk BIOS cartridge](peripherals-and-storage.md).
- System Configuration no longer offers TV or Monitor.
- A `400 Line Module` has taken the place of `BSR Module` in the error messages.

## How This Was Checked

In Mindset_Rust, with both versions:

- the version line, the damaged-ROM message, the logo, and System Configuration after a power failure
- three boot orders with a cartridge and a DOS disk, and two of them with the cartridge in slot 2 on 1.07
- a cartridge with a wrong checksum, and cartridges marked `RB` and `XB`, also with a corrected copy of 2.10

The rest is from reading the code, including the hard disk part and the other error messages. Nothing here was checked on a real Mindset. If you have one, [you can help](real-mindset-testing.md).

---

## See Also

- [Memory and Port Map](memory-and-ports.md)
- [ROM BIOS Reference](bios-reference.md)
- [Peripherals, MCUs & Storage](peripherals-and-storage.md)
- [Tools: disassembler and saved settings](../tools/README.md)
