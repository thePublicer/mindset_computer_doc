# Testing on a Real Mindset

[← Back to README](../README.md)

Nothing the [tools](../tools/README.md) here make has been tried on a real Mindset. It all ran in an emulator, [Mindset_Rust](https://github.com/thePublicer/Mindset_Rust). If you have the machine, this page takes you through a test, from harmless to risky. **You can stop after any step.** Even the first three answer a lot.

| Step | You need | Risk |
| :--- | :--- | :--- |
| [1. Look at your machine](#1-look-at-your-machine) | The Mindset | None |
| [2. Make a test disk](#2-make-a-test-disk) | A way to write 360 KB floppies | None |
| [3. Test the hardware](#3-test-the-hardware) | The disk, MS-DOS for the Mindset | None: it writes to no disk |
| [4. Try the programs](#4-try-the-programs) | The same | None |
| [5. Answer an open question](#5-answer-an-open-question) | `DEBUG` from an MS-DOS disk | None |
| [6. Try a cartridge](#6-try-a-cartridge) | A cartridge board, two EPROMs | Some |
| [7. Try a changed BIOS](#7-try-a-changed-bios) | Two EPROMs, your own ROM dump | **Highest**: you open the machine |

## Before You Start

- If the machine does not start or shows an error, go to the [Repair Guide](repair-guide.md) first.
- A machine that has stood unused for years should have its power supply checked before you switch it on. If you are not used to that work, ask somebody who is.
- Use copies of your disks, never the only one.
- Switch the machine off before you plug in or remove a module, a cartridge or a chip.
- Change one thing at a time. Then you know what caused a problem.

## 1. Look at Your Machine

Switch it on without a cartridge or disk and write down:

- the model on the label, and the modules and cartridges you have
- the BIOS version on the first screen, such as `Version 1.07` or `BIOS Version V2.10`
- any line with `Test Failed` ([what they mean](bios-walkthrough.md#2-self-tests-before-the-screen-works))
- what is connected: TV, composite or RGB monitor

After a while the turning MINDSET logo should appear. If you get the System Configuration screen instead, the machine has lost its settings. That is normal after it was unplugged.

## 2. Make a Test Disk

You need Python 3, and [Yasm](https://yasm.tortall.net/) for the game. From the repository root:

```bash
tools/hwtest.py hwtest.com
tools/nvram.py com settings.com
tools/makesound.py song tools/examples/ode_to_joy.txt -o ode.com
tools/makesound.py song tools/examples/ode_to_joy.txt -o ode.wav
tools/makeimage.py testcard -o card.com
yasm -f bin -o catch.com examples/first-game/catch.asm
tools/makedisk.py create test.img hwtest.com settings.com ode.com card.com catch.com
```

Try the image first. Start the emulator with your own `boot.rom` and an MS-DOS disk, and type `b:` and `hwtest`:

```bash
mindset --bios boot.rom --floppy-a dos.img --floppy-b test.img
```

Then write `test.img` to a double-density (360 KB) floppy. With a [Greaseweazle](https://github.com/keirf/greaseweazle) and a **360 KB drive**, the command should be this one. We have not tried this step ourselves:

```bash
gw write --format=ibm.360 test.img
```

A 1.2 MB drive writes narrower tracks and needs extra options. Its disks often cannot be read in a 360 KB drive, above all if the floppy was used before. Borrow a 360 KB drive if you can.

More about drives, floppies and copying your old disks: [Floppy Preservation Guide](floppy-preservation.md).

The disk has no MS-DOS on it. Start the Mindset from its own MS-DOS disk, then put the test disk in drive B, or in A after the prompt appears.

## 3. Test the Hardware

```
B>settings
```

This prints your settings as four digits, such as `Settings: 346D`, and changes nothing. **Write them down**: with them you can [put everything back](../tools/guides/bios-and-testing.md#saved-settings) later.

```
B>hwtest
```

Press `1` for the automatic test. In the emulator it looks like this:

```
AUTOMATIC TESTS

BIOS ROM       1.07 OK
Memory         256 KB OK
Address lines  OK
Display memory 32 KB OK
Graphics chip  OK
Clock running  OK
Frames/second  60 OK
Timer/second   18 OK

Modules in the back: none
Cartridge 1 none
Cartridge 2 none

All tests passed.
```

A Mindset II shows `V2.10`, 512 KB and 128 KB. `Timer/second` may be 18 or 19. Take a photo of the screen. Then press another key for the menu and go through the tests from `2` to `7`: picture, sound, keyboard, joystick and mouse, disk, lights ([details](../tools/guides/bios-and-testing.md#hardware-tester)).

If a test fails, run it again. A real machine can have a real fault, but the test itself could also be wrong. Both are worth a report.

## 4. Try the Programs

| Type | You should get |
| :--- | :--- |
| `card` | 16 color bars, diagonal lines and a checkerboard inside a thin white frame |
| `ode` | "Ode to Joy". Compare it with `ode.wav` on your computer: same tune, speed and loudness of the voices? The chip may click a little more |
| `catch` | The game Star Catcher from [Your First Game](first-game.md). Play it with the keys and with a joystick |

For the picture, note whether all four edges of the frame are visible and which colors look wrong or alike. A TTL RGB monitor and a TV do not show the same shades.

## 5. Answer an Open Question

We do not know for sure how the Mindset imitates *reading* an IBM PC port. The emulator does it [the way the BIOS code suggests](bios-reference.md#emulated-ibm-pc-ports). `DEBUG` can check it. Start it from an MS-DOS disk and type the lines after the `-`:

```
A>debug
-i 201
F0
-i 3da
09
-i 3da
00
-i 3da
09
-q
```

- **`F0`, and `09` and `00` in turn:** the emulator is right. It does not matter which of the two comes first.
- **Anything else**, such as `00` or `FF` every time: the emulator is wrong. Please report what you got.

This needs the Expansion Unit with the floppy drive, because without it the BIOS does not imitate ports.

## 6. Try a Cartridge

```bash
tools/hwtest.py hwtest.bin
tools/makecart.py info hwtest.bin
tools/makecart.py split hwtest.bin -d eproms
```

This gives `hwtest_lo.bin` (even bytes) and `hwtest_hi.bin` (odd bytes), 8 KB each, for two EPROMs of type 27C64.

- Use an existing board with EPROM sockets, or build one with the [Cartridge Maker's Guide](cartridge-guide.md). On Mindset's own RAM/ROM board the low half goes into `U3` and the high half into `U1`. Others may differ.
- Read an EPROM back after programming it and compare it with the file.
- Before you use a board for this, save what is on its chips.

The menu of the tester should appear by itself, without a disk. If you get `Bad Cartridge in Slot 1`, the copy is probably bad. If there is no message and the cartridge is ignored, the halves are probably swapped or a chip has no contact ([more causes](cartridge-guide.md#when-it-does-not-start)). For EPROMs slower than the original ones, build the cartridge with `makecart.py build hwtest.com --wait-state -o slow.bin`.

To find out how fast your chips are, program `cartspeed.bin` instead:

```bash
tools/cartspeed.py cartspeed.bin
tools/makecart.py split cartspeed.bin -d eproms
```

It starts with the wait state on, and shows how many reads went wrong with and without it. Please report the whole screen and what is printed on the chips. We only have [calculated numbers and measurements from an emulator](peripherals-and-storage.md#cartridge-speed).

## 7. Try a Changed BIOS

Only do this if you have worked with chips in sockets before. With a wrong BIOS the machine will not start until the old one is back. A chip that is put in the wrong way round can be destroyed, and so can what it is connected to.

1. **Look at the BIOS chips.** On the M1001 they are `U60` (low, even bytes) and `U59` (high, odd bytes). If they are soldered in, stop here. Some machines have mask ROMs whose connections may differ from an EPROM's. Compare the data sheets.
2. **Save the old BIOS.** Read both chips twice and compare. Then join them and check the result:

   ```bash
   tools/makecart.py join old_lo.bin old_hi.bin -o bios.bin
   tools/biospatch.py list bios.bin
   ```

   It must say `1.07 (M1001)` or `2.10 (Mindset II)` and `checksum: ok`. If the version is unknown, you may have found one we have not seen, so do not patch it. Please report it.
3. **First burn an unchanged copy.** If the Mindset starts with the copy, your chips and your programmer are fine. Version 1.07 needs two chips of 16 KB (27128 type), 2.10 two of 32 KB (27256 type).
4. **Then one patch**, for example the boot menu. Try it in the emulator first, which needs a whole `boot.rom`:

   ```bash
   tools/biospatch.py apply boot.rom bootmenu -o trial.rom
   mindset --bios trial.rom
   tools/biospatch.py apply bios.bin bootmenu -o new.bin
   tools/biospatch.py split new.bin -d eproms
   ```

5. **Burn, check, swap.** Mark the notch of the old chip on a photo before you pull it out. Keep the old chips in antistatic foam: they are your way back.

What to look for with each [patch](../tools/guides/bios-and-testing.md#bios):

| Patch | Check |
| :--- | :--- |
| All | No `System ROM Test Failed`, and `hwtest` shows `BIOS ROM ... OK` |
| `bootmenu` | `Press Esc for boot menu` for about three seconds. Try each number, and no key |
| `joystick` | GW-BASIC or another PC program: moving the joystick or mouse types nothing |
| `ports` | PC programs work as before, and floppy, keyboard and mouse too |
| `cartstart` | 2.10 only. Needs a cartridge made for it, so a normal start is enough |

## Reporting

Good news helps as much as bad news. Open an [issue](https://github.com/thePublicer/mindset_computer_doc/issues) and copy this:

```
Model and modules:
BIOS version:
Monitor or TV:
MS-DOS version:

Settings (settings.com):
hwtest, automatic:         passed / failed at:
hwtest 2-7:                picture, sound, keyboard, joystick/mouse, disk, lights
accuracy, the five lines of the summary:
card / ode / catch:
DEBUG i 201, i 3da (x3):
Cartridge (EPROM type, speed):
Changed BIOS (which patches):

What was different from this page:
```

Photos and a sound recording are welcome. Please do **not** attach ROM files or commercial software: they belong to their owners, and issues are public.

**An hour to spare?** The [Accuracy Test](accuracy-test.md) asks questions that only a real Mindset can answer. Press `A` in it, and send us the five lines it shows at the end. Put a disk in drive A for page 5. Page 6 asks what no document says and is the most valuable of all, but it can stop the machine: read [its warning](accuracy-test.md#6-undocumented) and run it last.

## What Has Been Tested

The commands in steps 2, 6 and 7 were run, except `gw`. All five programs and the `DEBUG` lines were run in Mindset_Rust with BIOS 1.07 and 2.10, and the answers above come from there. Nothing on this page was done with a real Mindset, a real floppy or real EPROMs. The advice about handling them is general and not special to the Mindset.

---

## See Also

- [Tools](../tools/README.md)
- [BIOS Walkthrough](bios-walkthrough.md)
- [Peripherals, MCUs & Storage](peripherals-and-storage.md): the cartridge header and the EPROM order
- [Resources, ROMs & Preservation](resources-and-preservation.md)
