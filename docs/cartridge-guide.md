# Cartridge Maker's Guide

[← Back to README](../README.md)

[`makecart.py`](../tools/guides/cartridges.md#cartridges) turns a program into a cartridge *file*. This page is about the real thing: a board with chips that you plug into the front of a Mindset.

**Nobody has built a board from this page yet.** The connections come from three of Mindset's own drawings, which agree with each other. What the software does was tried in an emulator. See [What Has Been Tested](#what-has-been-tested).

---

## What You Can Build

| | Chips | Good for |
| :--- | :--- | :--- |
| [ROM cartridge](#a-rom-cartridge) | Two 27C256 EPROMs | A game or tool that starts by itself. Start with this one |
| [RAM cartridge](#a-ram-cartridge) | Two 62256 RAMs and a battery | Files that stay when the power is off, or trying out a program without burning EPROMs |
| Both | Four chips | A program that saves something |

- A slot has room for 128 KB, in two halves of 64 KB. `makecart.py` uses the first half.
- Chips always come **in pairs**: the *low* one holds the even bytes (D0–D7), the *high* one the odd bytes (D8–D15).
- The easiest start is an existing Mindset cartridge with sockets. Look first at what is on its chips and save it.
- For anything with ports, sound or lights, build a [module](module-guide.md) instead. A cartridge can only be memory, and it has no interrupt.

---

## The Connector

The board has an edge with 44 gold contacts, 22 on each side, 0.1 inch (2.54 mm) apart. Odd numbers are on the side with the parts. Seen from that side with the contacts pointing left, pin 1 is at the top and 43 at the bottom. Pin 2 is behind pin 1.

A `−` after a name means active when low.

| Odd pin | Signal | Even pin | Signal |
| :---: | :--- | :---: | :--- |
| 1 | GND | 2 | GND |
| 3 | D0 | 4 | D3 |
| 5 | D2 | 6 | D4 |
| 7 | D1 | 8 | D5 |
| 9 | D6 | 10 | D7 |
| 11 | D11 | 12 | A12 |
| 13 | D10 | 14 | D12 |
| 15 | D9 | 16 | D13 |
| 17 | D8 | 18 | D14 |
| 19 | A1 | 20 | D15 |
| 21 | A2 | 22 | **SELECT 1−** |
| 23 | A3 | 24 | A11 |
| 25 | A4 | 26 | **RD−** |
| 27 | A5 | 28 | A10 |
| 29 | A6 | 30 | A9 |
| 31 | A7 | 32 | A8 |
| 33 | A13 | 34 | **WR−** |
| 35 | **SELECT 2−** | 36 | Not used |
| 37 | A15 | 38 | A14 |
| 39 | +5 V | 40 | +5 V |
| 41 | PRESENT− | 42 | GND |
| 43 | **Trickle charge** | 44 | **Trickle charge** |

The order looks random, but it makes the tracks to the chips short.

- **SELECT 1−** is low for the first 64 KB of the slot, **SELECT 2−** for the second:

  | | SELECT 1− | SELECT 2− |
  | :--- | :---: | :---: |
  | Slot 1 (left) | `80000–8FFFF` | `90000–9FFFF` |
  | Slot 2 (right) | `C0000–CFFFF` | `D0000–DFFFF` |

- **PRESENT−** is connected to ground on Mindset's cartridges. Do the same.
- **Trickle charge** is about +5 V **also while the computer is switched off**. It is only for charging a battery. Never connect it to +5 V or ground.
- **There is no A0.** The connector always carries whole 16-bit words. That does not matter for ROM, but it does for [writing to RAM](#always-write-whole-words).
- The bus is 5 V. A 3.3 V chip would need level shifters.

How much current Mindset's own cartridges took, from the Service Manual:

| Cartridge | +5 V | Trickle |
| :--- | ---: | ---: |
| ROM | 80 mA | |
| ROM and RAM | 40 mA | 10 mA |
| RAM | | 30 mA |

---

## A ROM Cartridge

Two **27C256** EPROMs hold a full 64 KB. Both chips get the same address and control lines and differ only in the data lines:

| Chip pin | Name | Connector | | Chip pin | Name | Connector |
| :---: | :--- | :--- | :---: | :---: | :--- | :--- |
| 1 | Vpp | +5 V | | 28 | Vcc | +5 V |
| 2 | A12 | 33 (A13) | | 27 | A14 | 37 (A15) |
| 3 | A7 | 32 (A8) | | 26 | A13 | 38 (A14) |
| 4 | A6 | 31 (A7) | | 25 | A8 | 30 (A9) |
| 5 | A5 | 29 (A6) | | 24 | A9 | 28 (A10) |
| 6 | A4 | 27 (A5) | | 23 | A11 | 12 (A12) |
| 7 | A3 | 25 (A4) | | 22 | OE− | 26 (RD−) |
| 8 | A2 | 23 (A3) | | 21 | A10 | 24 (A11) |
| 9 | A1 | 21 (A2) | | 20 | CE− | 22 (SELECT 1−) |
| 10 | A0 | 19 (A1) | | 14 | GND | GND |

**The chip's A0 goes to the computer's A1**, and so on. This is the easiest mistake to make.

| Chip pin | Name | Low chip | High chip |
| :---: | :--- | :--- | :--- |
| 11 | D0 | 3 (D0) | 17 (D8) |
| 12 | D1 | 7 (D1) | 15 (D9) |
| 13 | D2 | 5 (D2) | 13 (D10) |
| 15 | D3 | 4 (D3) | 11 (D11) |
| 16 | D4 | 6 (D4) | 14 (D12) |
| 17 | D5 | 8 (D5) | 16 (D13) |
| 18 | D6 | 9 (D6) | 18 (D14) |
| 19 | D7 | 10 (D7) | 20 (D15) |

Then:

- connect 41 (PRESENT−) to ground
- put a 100 nF ceramic capacitor between +5 V and ground next to each chip
- leave 34, 35, 36, 43 and 44 unconnected
- use sockets, and print `LOW` and `HIGH` next to them

Use chips of **250 ns or faster**. [How fast must the EPROMs be?](peripherals-and-storage.md#cartridge-speed) has the reasons. For slower ones, build the file with `--wait-state`.

### Making the Files

```bash
tools/makecart.py build game.com -o game.bin
tools/makecart.py split game.bin -d eproms
```

This gives `game_lo.bin` and `game_hi.bin`. If each is 32 KB, they fit a 27C256 as they are. A small program gives smaller files. **Repeat those until the chip is full**, 4 times for 8 KB or 2 times for 16 KB:

```bash
cat eproms/game_lo.bin eproms/game_lo.bin eproms/game_lo.bin eproms/game_lo.bin > lo256.bin
cat eproms/game_hi.bin eproms/game_hi.bin eproms/game_hi.bin eproms/game_hi.bin > hi256.bin
```

To put several programs on one board, with a menu to choose from, use [`makecart.py pack`](../tools/guides/cartridges.md#several-programs-on-one-cartridge) instead of `build`. You can do all of this [in a web browser](../tools/guides/cartridges.md#cartridge-builder-in-the-browser) too.

### Other Chips

- **27C64 and 27C128** need +5 V on pin 27. On this board it carries A15, so use a 27C256 instead.
- **27C512** should work: with +5 V on pin 1 it shows its upper half. Put the 32 KB in there, at `8000h` in the chip. Check the data sheet of yours.
- **28C256 EEPROMs do not fit.** Two of their pins are in different places: A14 is on 1 and the write signal on 27.
- **More than 64 KB** needs a second pair of chips, wired the same but with pin 20 to 35 (SELECT 2−). The BIOS does not check or start that half: your program has to use it.

### Mindset's Own Board

The RAM/ROM cartridge (drawing 100109-001) has four sockets for smaller chips, and jumpers to choose their type:

| Socket | Half | Bytes |
| :---: | :--- | :--- |
| `U3` | First: ROM | Low |
| `U1` | First: ROM | High |
| `U4` | Second: RAM or ROM | Low |
| `U2` | Second: RAM or ROM | High |

| Jumper | Use |
| :--- | :--- |
| `E1` | +5 V on pin 26, for 8 KB ROMs (27C64) |
| `E2` | A14 on pin 26, for 16 KB ROMs (27C128) |
| `E3` | +5 V on pin 23, for 2 KB ROMs |
| `E4` | A12 on pin 23, for larger ROMs |
| `E5` | Write signal on pin 23, for 2 KB RAMs |
| `E6` | A12 on pin 23, for larger RAMs |

Pin 27 is fixed at +5 V and A15 is not connected, so a pair of ROMs can have 32 KB at most.

---

## A RAM Cartridge

Two **62256** static RAMs (32 KB each, low-power type) hold 64 KB. The wiring is the same as [for the EPROMs](#a-rom-cartridge), except for these pins:

| Chip pin | Name | Connection |
| :---: | :--- | :--- |
| 1 | A14 | 37 (A15) |
| 27 | WE− | 34 (WR−) |
| 28 | Vcc | The battery-backed supply below, **not** pins 39 and 40 |

As the *only* memory on the board, connect it to SELECT 1−. The BIOS looks for files there. Next to ROM, connect it to SELECT 2−.

### The Battery

This is how Mindset did it:

```text
 43, 44 ──►|──┬────────────┬──────────┬──────────► pin 28 of both RAMs
 trickle  D1  │            │          │
             R1 510       R2 4.7k    R3 10k
              │            │          │
             BT1        SELECT−      WR−
             2.4 V
              │
             GND
```

- **D1** (1N4148) stops the battery from feeding the computer. All the current for the RAMs flows through it. Mindset's sheet for a 128 KB cartridge says to change this diode, but not into what, so check that yours can carry what your RAMs need.
- **BT1** is a rechargeable 2.4 V battery: two NiCd or NiMH cells. The drawing gives 3.3 mA of charging current through **R1**.
- **R2 and R3** hold the select and write lines high while the computer is off, so nothing is written by accident.
- Mindset's cartridges kept their contents for up to five months, and an empty battery took 24 hours to charge. It charges while the computer is plugged in, even when switched off.

**Never put a lithium coin cell in place of BT1.** It would be charged, and it can burst. If you want one, it needs its own diode so that no current can flow into it. That is general electronics knowledge, not from a Mindset drawing.

### Always Write Whole Words

The connector has no signal for "only this byte". By the drawings, a single write signal goes to both chips, so writing one byte also changes the byte next to it.

```asm
        mov     [es:di],ax              ; right: a word, at an even address
        rep     movsw                   ; right
        mov     [es:di],al              ; wrong: destroys the neighbor
        rep     movsb                   ; wrong
```

The BIOS follows this rule too: everything it stores in a cartridge, it stores as words. MS-DOS and `DEBUG` do not know about it, so do not load a file straight into a cartridge. Load it into normal memory and copy it from there with `rep movsw`.

**Emulators do not show this mistake.** Mindset_Rust writes single bytes correctly.

### Files

The BIOS can keep simple files on a RAM cartridge, with `INT EEh`:

| `AH` | Function |
| :---: | :--- |
| `14h` | What is in the slot? Also sets the wait state |
| `15h` | Format |
| `16h`, `17h` | Read or write a directory entry |
| `18h`, `19h` | Read or write blocks |
| `1Ah` | Delete blocks |

This formats 64 KB in slot 1 for up to 4 files:

```asm
        mov     ax,1500h                ; format; al = 0: slot 1
        mov     bx,04FFh                ; 4 files, 256 blocks (minus 1)
        mov     cx,0122h                ; RAM, one wait state, with files
        mov     dx,256                  ; bytes per block
        mov     si,16                   ; size: 16 x 4 KB
        int     0EEh
```

The registers of the other calls are in the [BIOS Reference](bios-reference.md#files-on-a-ram-cartridge), and there is [a complete example](bios-cookbook.md#a-file-on-a-ram-cartridge) that writes a file and reads it back.

- Function `19h` takes the address of the data in `ES:SI`. The *Developers Guide* says `ES:BX`, but `BL` is already the block number, and the BIOS uses `SI`.
- For 64 KB of unformatted RAM, function `14h` reports a size of 0: its counter is 16 bits wide and starts again from zero.

### Trying Out a Program Without EPROMs

The BIOS cannot tell whether a program is in ROM or RAM. A cartridge file in a RAM cartridge starts like any other cartridge. [`ramcart.py`](../tools/guides/cartridges.md#ram-cartridge-loader) makes a program that puts it there:

```bash
tools/makecart.py build game.com -o game.bin
tools/ramcart.py ramcart.com
tools/makedisk.py create test.img ramcart.com game.bin
```

Then, under MS-DOS on the Mindset:

```text
B>RAMCART GAME.BIN
This replaces everything in the RAM cartridge. Go on (Y/N)? Y
Copied and compared. It starts when you press ALT-RESET.
```

**Put the disk first in [Program Load Priority](bios-reference.md) before you begin.** With an MS-DOS disk in the drive you then get MS-DOS, for the next version of your program. Without a disk the cartridge starts. With the cartridge first, a program that never ends keeps you out of MS-DOS.

`RAMCART /E` makes the cartridge stop starting. To write your own loader, copy the whole file in words: its last word balances the checksum.

---

## The Board

Bitsavers has a drawing with hand-measured sizes of a Mindset cartridge board (100198-001), `Mindset_PCB_Dimensions`:

| Part | Size |
| :--- | :--- |
| Length, with the contact edge | 93 mm |
| Contact edge | 9 mm long, 58.5 mm wide |
| Width | 68.5 mm, 5 mm more than the edge on each side |
| Notches in the long direction | Two, each 5 mm wide and 2.5 mm deep |
| Case, from the Service Manual | 3.8 × 3.2 × 1.0 inch (97 × 81 × 25 mm) |

- **Measure a real cartridge before you order boards.** The drawing does not show the thickness, and leaves out where some holes are. Print your outline on paper and lay it on a real one.
- The contact spacing matters most: 21 steps of 2.54 mm from the first to the last.
- Ask for gold contacts and a beveled edge if your board maker offers them.
- The slot closes on the contacts when you turn the knob on the left. It does not need force.

---

## Before You Plug It In

With a multimeter, and without chips in the sockets:

1. No connection between +5 V (39, 40), ground (1, 2, 42) and trickle charge (43, 44).
2. No connection between contacts next to each other, except 1–2, 39–40 and 43–44, and 41–42.
3. Every line of the [table](#a-rom-cartridge) goes from the contact to the chip pin, and nowhere else.
4. The notch of each chip points the right way.

Then:

1. **Switch the Mindset off** at the keyboard, wait 5 seconds, plug the cartridge in and turn the knob. According to the Service Manual, the power cord may stay in for cartridges. It has to come out for modules.
2. Start with [`hwtest.bin`](real-mindset-testing.md#5-try-a-cartridge). Its menu should come up by itself.
3. Then use [`cartspeed.bin`](../tools/guides/cartridges.md#cartridge-speed), to see whether your chips are fast enough.

## When It Does Not Start

These were tried in the emulator with damaged copies of `hwtest.bin`. **For most mistakes there is no message**, because the BIOS only looks further when it finds the letters `AD` at the start:

| What you see | Likely cause |
| :--- | :--- |
| The turning logo, or the disk starts | Low and high swapped, one chip missing or empty, two data or address lines mixed up, or the program in the wrong part of the chip |
| `Bad Cartridge in Slot 1` | The start is right, but something else is not: one wrong bit, or a high address line that is stuck |
| The message, and then it works | The same. After a key press the BIOS starts the program anyway |
| It works, but sometimes crashes | Chips too slow (try `--wait-state`), or a bad contact |
| Nothing at all, or no red light | Switch off at once. Look for a short circuit |

Also check that `Cart 1` or `Cart 2` comes before `Disk` in the [System Configuration](bios-reference.md).

If you started from a disk, `hwtest` shows what is in both slots. With `DEBUG`, `D 8000:0` shows the first bytes of slot 1. They should be `41 44`. If you see `44 41`, the chips are swapped.

---

## What Has Been Tested

| | |
| :--- | :--- |
| **In the emulator, BIOS 1.07 and 2.10** | A repeated image as in [Making the Files](#making-the-files), the mistakes in the table above, the file functions `14h`, `15h`, `17h`, `18h` and `19h` on 64 KB of RAM, and programs of 16 and 64 KB that `RAMCART` put into RAM |
| **In a changed emulator that writes both bytes, like the drawing** | The BIOS functions and `RAMCART` still work, and a single byte destroys its neighbor |
| **By calculation** | The chip tables: following every line from contact to chip gives back the original file |
| **From Mindset's drawings** | All connections, the battery circuit and the jumpers |
| **Measured by somebody else** | The size of the board |
| **Not tested** | A real board, in a real Mindset. The 27C512, and the RAM cartridge with 62256 chips |

If you build one, please tell us through an [issue](https://github.com/thePublicer/mindset_computer_doc/issues), also when it does not work.

**Sources:** at [Bitsavers](https://bitsavers.org/pdf/mindset/), the drawings *Cartridge Backplane* (100061-001) and *RAM/ROM Cart* (100109-001), the sheet about changing an 8 KB cartridge to 128 KB, the photos in `hd_cartridge/`, the *Service Manual* and the *Software Developers Guide*. The rest comes from the disassembled BIOS.

## See Also

- [Cartridge header, checksum and speed](peripherals-and-storage.md#cartridge-header)
- [Cartridge tools](../tools/guides/cartridges.md#cartridges)
- [Your First Game](first-game.md), which ends up on a cartridge
- [Module Maker's Guide](module-guide.md)
- [Testing on a Real Mindset](real-mindset-testing.md)
- [Repair Guide](repair-guide.md)
