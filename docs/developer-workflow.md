# Developer Workflow

[← Back to README](../README.md)

From an idea to a cartridge: which tool to use when, and how they fit together. Each step links to the page with the details.

The examples use Catch, the game from [Your First Game](first-game.md). Your own program takes its place.

---

## The Whole Path

| Step | Tool | You need |
| :--- | :--- | :--- |
| 1. [Write and build](#1-write-and-build) | `yasm`, or the [C Starter Kit](c-starter-kit.md) | A computer |
| 2. [Try it in the emulator](#2-try-it-in-the-emulator) | Mindset_Rust, `makecart.py` | A BIOS file |
| 3. [Find mistakes](#3-find-mistakes) | `debugger.py` | An MS-DOS disk for the emulator, or a Mindset with a cable |
| 4. [Run it on a Mindset](#4-run-it-on-a-mindset) | `transfer.py` or `makedisk.py` | A Mindset with an RS-232 module, or a way to write floppies |
| 5. [Test the cartridge](#5-test-the-cartridge) | `ramcart.py` | A RAM cartridge |
| 6. [Make the cartridge](#6-make-the-cartridge) | `makecart.py`, `cartspeed.py` | EPROMs and a programmer |

You can stop after any step. Most of the work is going around steps 1 to 3 many times.

---

## 1. Write and Build

```bash
yasm -f bin examples/first-game/catch.asm -o catch.com
```

In C, `make` in [`examples/c-starter`](https://github.com/thePublicer/mindset_computer_doc/tree/main/examples/c-starter) does the same.

New here? Start with one of these:

| You like | Start with |
| :--- | :--- |
| Assembly | [Your First Game](first-game.md), then [Your Second Game](second-game.md) and [Your Third Game](third-game.md) |
| C | [C Starter Kit](c-starter-kit.md) |
| BASIC | [Your First BASIC Game](basic-game.md), [the second](second-basic-game.md), [the third](third-basic-game.md) and [the fourth](fourth-basic-game.md), then the [Mindset BASIC Guide](basic-guide.md) and the [BASIC Cookbook](basic-cookbook.md) |

Pictures, sounds and levels come from the [other tools](../tools/README.md): `makeimage.py`, `animate.py`, `makefont.py`, `makesound.py`, `midi.py`, and in the browser from the [picture converter](../tools/guides/graphics.md#picture-converter) and the level editor.

**Keep the source files together** with a small script that builds everything. This one is for a Mac or Linux:

```bash
#!/bin/sh
# build.sh: make the program, its names for the debugger, a cartridge and a disk
set -e
echo '[map symbols]' > map.inc
yasm -f bin -I . -P map.inc --mapfile=catch.map examples/first-game/catch.asm -o catch.com
rm -f catch.bin catch.img
tools/makecart.py build catch.com -o catch.bin
tools/makedisk.py create catch.img catch.com
```

---

## 2. Try It in the Emulator

No emulator yet? The [Emulator Guide](emulator-guide.md) shows how to set one up.

The quickest way is a cartridge, because it needs no disk:

```bash
mindset --bios boot.rom --cart1 catch.bin
```

If your program uses files or other DOS functions, use a disk. Put MS-DOS in drive A and your disk in drive B:

```bash
mindset --bios boot.rom --floppy-a dos.img --floppy-b catch.img
```

Test on BIOS 1.07 **and** 2.10 if you can. The [Mindset II](mindset-ii.md) differs in small ways.

An emulator forgives some mistakes that a real Mindset does not. Watch for these:

| In the emulator | On a real Mindset |
| :--- | :--- |
| Cartridges are always fast enough | Slow EPROMs give [wrong data](peripherals-and-storage.md#cartridge-speed) |
| A single byte can be written to a RAM cartridge | It [damages the byte next to it](cartridge-guide.md#always-write-whole-words) |
| Fresh memory is always the same | It holds anything. Clear your variables yourself |

---

## 3. Find Mistakes

[`debugger.py`](../tools/guides/programming.md#debugger) sends your program to the Mindset, stops it where you want, and shows registers and memory **on your computer**. The Mindset's screen stays free for the program, so it also works with games. The emulator can take the place of the Mindset.

**Once:** put the debugger's other half on a disk.

```bash
tools/debugger.py com remote.com
tools/makedisk.py create debug.img remote.com
```

**In the emulator:** start it with the RS-232 module and type `B:REMOTE` at the DOS prompt.

```bash
mindset --bios boot.rom --floppy-a dos.img --floppy-b debug.img --rs232 tcp:2323
```

**On a Mindset:** connect a null-modem cable to its RS-232 module and type `B:REMOTE`. Use the name of your serial port below instead of `tcp:2323`.

**Each time:**

```bash
tools/debugger.py run --map catch.map tcp:2323 catch.com
```

```text
start:
083A:0100  FC             cld
- b wait_frame
083A:021A  wait_frame
- g
breakpoint
ax=FF00  bx=0000  cx=0000  dx=0000  si=0000  di=04EC  bp=0000  sp=FFFA
ds=083A  es=083A  ss=083A  cs=083A  ip=021A  EI ZR PE
wait_frame:
083A:021A* A10204         mov ax,[0x402]               ; frames
- m frames 2
```

There is no need to copy the program to a disk first. After a change, build again and type `restart`.

### What to do when...

| Problem | Try |
| :--- | :--- |
| It hangs | `g`, wait until it hangs, and press Ctrl+C. The debugger shows where it is |
| It crashes at once | `n` again and again from the start. The last line shown is the bad one |
| A variable gets a wrong value | `b` at the place that should set it, then `m name 2` |
| A part of the program is never reached | `b` there, then `g`. If it does not stop, look further up |
| The debugger says `INVALID INSTRUCTION` | The program ran into data, or your assembler wrote [a 386 instruction](#mistakes-that-cost-time) |
| `DIVIDE ERROR` | A division by zero, or a result too big for its register |
| It is too slow | `profile` [shows which parts take the time](../tools/guides/programming.md#profiler). The [Graphics Speed Guide](graphics-speed.md) says what to do about drawing |
| The picture is wrong, or you want to show it to somebody | `screen picture.png` [saves it](../tools/guides/programming.md#screen-pictures) on your computer |
| It only happens in a cartridge | The debugger cannot run there. Check the [calls that a cartridge lacks](../tools/guides/cartridges.md#cartridges) |

---

## 4. Run It on a Mindset

**With a cable:** start [`TRANSFER`](../tools/guides/disks-and-cable.md#serial-file-transfer) on the Mindset. Then:

```bash
tools/transfer.py send /dev/tty.usbserial-10 catch.com --to B:
```

Add `--force` to replace the last version. No `TRANSFER` on the Mindset yet? `transfer.py install` sends it over the same cable. Prefer a window? [Mindset Commander](../tools/guides/disks-and-cable.md#mindset-commander) does the same by dragging files.

**With floppies:** write `catch.img` to a real disk. See [Testing on a Real Mindset](real-mindset-testing.md#2-make-the-test-disk).

**With the debugger:** `debugger.py run`, then `g`. This is the fastest way to try a program for a moment, because nothing is written to a disk.

---

## 5. Test the Cartridge

A [RAM cartridge](cartridge-guide.md#a-ram-cartridge) behaves like the finished one, and you can change it as often as you like:

```bash
tools/ramcart.py ramcart.com
tools/transfer.py send /dev/tty.usbserial-10 ramcart.com catch.bin --to B:
```

On the Mindset, end `TRANSFER` with `Esc` and type:

```text
B>RAMCART CATCH.BIN
```

Then take out the disk and press `Alt+Reset`. The disk should come first in [Program Load Priority](cartridge-guide.md#trying-out-a-program-without-eproms), so that you can get back to MS-DOS.

---

## 6. Make the Cartridge

```bash
tools/makecart.py info catch.bin
tools/makecart.py split catch.bin -d eproms
```

The [Cartridge Maker's Guide](cartridge-guide.md) explains the EPROMs, the board and what to check before you plug it in. [`cartspeed.py`](../tools/guides/cartridges.md#cartridge-speed) tells you whether your chips are fast enough. If they are not, build with `--wait-state`.

A small game leaves most of the cartridge empty. `makecart.py pack` puts [several programs and a menu](../tools/guides/cartridges.md#several-programs-on-one-cartridge) on one.

---

## Mistakes That Cost Time

- **386 instructions.** With `cpu 186`, Yasm still turns a conditional jump that is too far into a form (`0F 8x`) that the Mindset's processor does not have. Write `jc near_label` as `jnc skip`, then `jmp far_label`. To look for them, search the listing (`-l catch.lst`) for instructions that begin with `0F8`.
- **Not giving things back.** Before your program ends, stop the display interrupt (`INT EFh`, `AH=0Fh`, address `0:0`), silence the sound, and go back to a text mode.
- **Odd addresses.** The graphics chip needs pictures to start at an even address.
- **Testing only one way to end.** Try `Esc`, losing the game, and starting it twice in a row.

---

## What Has Been Tested

| | |
| :--- | :--- |
| **In Mindset_Rust, BIOS 1.07 and 2.10** | The debugger with Catch, as shown above |
| **Run as written** | The build script and the commands that make files, on a Mac |
| **Not tested** | Any of the steps on a real Mindset |

What was tried with each tool is in [the tools' own list](../tools/guides/tested.md#what-has-and-has-not-been-tested).

---

## See Also

- [Tools](../tools/README.md)
- [Programming Guide](programming-guide.md)
- [BIOS Reference](bios-reference.md)
- [Testing on a Real Mindset](real-mindset-testing.md)
