# Testing on a Real Mindset

[← Back to README](../README.md)

Nothing the [tools](../tools/README.md) here make has been tried on a real Mindset. It all ran in an emulator, [Mindset_Rust](https://github.com/thePublicer/Mindset_Rust). If you have the machine, this page takes you through a test, from harmless to risky. For only the test disk, the short page [Help Us Test](help-us-test.md) is enough. **You can stop after any step.** Even the first three answer a lot. [What We Still Don't Know](open-questions.md) lists what we hope to learn.

| Step | You need | Risk |
| :--- | :--- | :--- |
| [1. Look at your machine](#1-look-at-your-machine) | The Mindset | None |
| [2. Make the test disk](#2-make-the-test-disk) | A way to write 360 KB floppies | None |
| [3. Run the tests](#3-run-the-tests) | The disk | None. Part 4 of the menu can stop the machine until you switch it off and on |
| [4. Send the results](#4-send-the-results) | The file from the disk | None |
| [5. Try a cartridge](#5-try-a-cartridge) | A cartridge board, two EPROMs | Some |
| [6. Try a changed BIOS](#6-try-a-changed-bios) | Two EPROMs, your own ROM dump | **Highest**: you open the machine |

## Before You Start

- If the machine does not start or shows an error, go to the [Repair Guide](repair-guide.md) first.
- A machine that has stood unused for years should have its power supply checked before you switch it on. If you are not used to that work, ask somebody who is.
- Use copies of your disks, never the only one.
- Switch the machine off before you plug in or remove a module, a cartridge or a chip.
- Change one thing at a time. Then you know what caused a problem.

## 1. Look at Your Machine

Has it been standing for years? Then read [You Found a Mindset](found-a-mindset.md) first.

Switch it on without a cartridge or disk and write down:

- the model on the label, and the modules and cartridges you have
- the BIOS version on the first screen, such as `Version 1.07` or `BIOS Version V2.10`
- any line with `Test Failed` ([what they mean](bios-walkthrough.md#2-self-tests-before-the-screen-works))
- what is connected: TV, composite or RGB monitor

After a while the turning MINDSET logo should appear. If you get the System Configuration screen instead, the machine has lost its settings. That is normal after it was unplugged.

## 2. Make the Test Disk

One disk has everything: a menu, the [hardware tester](../tools/guides/bios-and-testing.md#hardware-tester), the [accuracy test](accuracy-test.md), tests of the [processor's](processor-speed.md) and the [graphics chip's](graphics-speed.md) speed, two tests with the mouse, a picture for the Mindset II and four small programs. It writes the results to a file by itself. **[Download `test.img`](https://github.com/thePublicer/mindset_computer_doc/releases/download/test-disk-9/test.img)**, or make the same file yourself with Python 3. From the repository root:

```bash
tools/testdisk.py test.img
```

Try the image first, if you like. Start the emulator with your own `boot.rom`:

```bash
mindset --bios boot.rom --floppy-a test.img --save-disks
```

Then write `test.img` to a double-density (360 KB) floppy. With a [Greaseweazle](https://github.com/keirf/greaseweazle) and a **360 KB drive**, the command should be this one. We have not tried this step ourselves:

```bash
gw write --format=ibm.360 test.img
```

A 1.2 MB drive writes narrower tracks and needs extra options. Its disks often cannot be read in a 360 KB drive, above all if the floppy was used before. Borrow a 360 KB drive if you can.

More about drives, floppies and copying your old disks: [Floppy Preservation Guide](floppy-preservation.md).

## 3. Run the Tests

Put the disk in drive A and switch the Mindset on. The menu appears by itself. You need no MS-DOS, and one drive is enough. The disk must **not** be write-protected, because the results go onto it. Leave it in the drive until the end.

If it does not start, that is worth a report, too. Try it from MS-DOS then: start the Mindset from its own MS-DOS disk, go to the drive with the test disk, and type `test`.

```
MINDSET TEST DISK

The results go to RESULT.TXT on this disk.

  1  Automatic tests, about 4 minutes. Please start with this
  2  Picture, sound, keyboard, joystick, disks and lights
  3  Small programs to look at
  4  Undocumented behavior. This can stop the machine, so do it last
  5  Write a note, such as your model and monitor
  6  Mouse, if you have one: does slow movement get lost?
  7  Keys and mouse, if you have one: do keys get lost?
  8  Mindset II only: a picture of 640x400 with 4 colors

Esc  End
```

A star marks the parts that are done.

1. **Automatic tests.** The screen flickers and shows patterns. Leave a disk in drive A, and hold the space bar for two seconds when the screen asks for it. Otherwise touch nothing, and do not switch off: one test [sets the clock](accuracy-test.md#is-it-safe) and puts it back.
2. **Picture, sound, keyboard …** Follow what the [tester](../tools/guides/bios-and-testing.md#hardware-tester) says. After each part the menu asks whether everything was right.
3. **Small programs.** The same with these:

   | Program | You should get |
   | :--- | :--- |
   | Test card | 16 color bars, diagonal lines and a checkerboard inside a thin white frame. All four edges are visible |
   | Ode to Joy | The tune in several voices. To compare, make `ode.wav`: see below |
   | Ball and pointer | [Nothing flickers](sprites-and-pointer.md), until you press the space bar |
   | Star Catcher | The game from [Your First Game](first-game.md), with the keys and with a joystick |

4. **Undocumented behavior.** These answers are the most valuable of all, because no document has them. But they can stop the machine: read [the warning](accuracy-test.md#6-undocumented-the-graphics-chip). Everything before is already on the disk.
5. **A note.** Please write at least your model, monitor or TV, and modules.
6. **Mouse.** Only with a Mindset mouse. The keyboard's program seems to [lose slow movement to the left and up](peripherals-and-storage.md#mouse--joystick-interfaces), and nobody has checked that on a real one. Put two marks on the table, about as far apart as a hand is wide. The screen tells you how to move between them, six times. Press the space bar before and after each. `Esc` stops.

   The table at the end compares each way there with the way back:

   | It says | Meaning |
   | :--- | :--- |
   | `nothing lost` | 85 to 115 % came back |
   | `MOVEMENT WAS LOST` | Less came back. If only the slow ways say this, the fault is real |
   | `more than went there` | You probably missed a mark. Please try again |
   | `too little movement to tell` | Move further, or check the plug |

7. **Keys and mouse.** The keyboard's program seems to [forget keys while the mouse moves](peripherals-and-storage.md#mouse--joystick-interfaces). You hold down `F` for 5 seconds, first without touching the mouse. Then you do it for 10 seconds while you move the mouse in circles that never stop. Only `F` is pressed, so any other key that comes was made up by the Mindset. Strange letters and beeps do no harm there. If a key does nothing afterwards, press it again.

   | It says | Meaning |
   | :--- | :--- |
   | `no key was lost` | The fault did not show. Your keyboard may have another program inside, or a real mouse sends less than the emulator's |
   | `KEYS WERE LOST` | The fault is real |
   | `KEYS WERE LOST AND WRONG ONES CAME` | The same, and the numbers of the wrong keys are in the file |
   | `the mouse rested too often to tell` | Move it faster and in bigger circles |

8. **Mindset II.** One picture of [640×400 dots with 4 colors](graphics-vdp-gcp.md#640400-with-4-colors-on-the-mindset-ii). How to get it is known only from the code of BIOS 2.10 and of a program. The word `EVEN` is in the even lines only, and `ODD` in the odd lines only. You should see both, and slanted lines that are straight. The screen then asks what you saw. Please take a photo, above all if something is different. If the monitor cannot show the picture, press the space bar, then `4` and `3`. On a Mindset with BIOS 1.07 it only says that it needs a Mindset II.

   **Then a second picture.** [One drawing](mindset-ii.md#a-schematic-changed-by-hand) uses the auxiliary output for the same job, so the program switches that on and off about once a second. If `EVEN` and `ODD` take turns, the drawing is right. If the word stays the same, it is not. Unplug what you may have in the `AUX OUT` socket. `Esc` leaves this picture out.

`Esc` ends the test. Then you can take the disk out, or press a key to start again. You can also go on another day. New results are added to the end of the file.

To hear on your computer how "Ode to Joy" should sound:

```bash
tools/makesound.py song tools/examples/ode_to_joy.txt -o ode.wav
```

If a test fails, run it again. A real machine can have a real fault, but the test itself could also be wrong. Both are worth a report.

### What the file says

It begins like this. The answers are those of the emulator with BIOS 1.07:

```
==== Mindset test disk, version 9 ====
DOS none, started from this disk
Memory (KB): 256
Equipment: 1065
BIOS at F800, sum 8E78
Last bytes: BA A0 FF B8 3C E0 EF EA 00 00 00 F8 FF FF FF FF
Port 201: F0  Port 3DA: 09 00 09 00
```

| Line | Meaning |
| :--- | :--- |
| `DOS` | The version of MS-DOS, if you started `test` from there |
| `BIOS at` | `F800` is the Mindset, `F000` the Mindset II. The sum is `8E78` for version 1.07 and `924C` for 2.10. **Another number is a BIOS we have not seen** |
| `Port 201`, `Port 3DA` | What a program gets when it *reads* a PC's ports. The emulator does it [as the drawing and the BIOS code say](bios-reference.md#emulated-ibm-pc-ports), but nobody has checked it on a real one: `F0`, and `09` and `00` in turn, starting with either. This needs the Expansion Unit with the floppy drive |

Then come the [saved settings](../tools/guides/bios-and-testing.md#saved-settings), four digits that you need if you ever want to put them back, and the text of every test screen. If a `****` title has nothing below it, the machine stopped there. That is a result, too.

## 4. Send the Results

Copy `RESULT.TXT` from the disk. A PC with a 5.25" drive can read it, and so can a Greaseweazle:

```bash
gw read --format=ibm.360 back.img
tools/makedisk.py extract back.img -d results
```

**See what it says.** Open the file in the [Result Reader](https://thepublicer.github.io/mindset_computer_doc/tools/results.html), or drop the whole `back.img` on it. It compares your Mindset with three emulators, says which [open questions](open-questions.md) your file answers, and lists what went wrong. Your file stays on your computer. *Show an example* shows the page without a Mindset.

With a serial cable, [Mindset Commander](../tools/guides/disks-and-cable.md#mindset-commander) gets it without any disk. Then open an [issue](https://github.com/thePublicer/mindset_computer_doc/issues) and add the file. Good news helps as much as bad news.

The file holds nothing about you except what you type into it. Photos and a sound recording are welcome. Please do **not** attach ROM files or commercial software: they belong to their owners, and issues are public.

For cartridges and a changed BIOS, please add:

```
Cartridge (board, EPROM type, speed):
Changed BIOS (which patches):
What was different from this page:
```

## 5. Try a Cartridge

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

## 6. Try a Changed BIOS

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

The [BIOS Workshop](https://thepublicer.github.io/mindset_computer_doc/tools/biosworkshop.html) does steps 2 and 4 in your browser: open both chip files together.

What to look for with each [patch](../tools/guides/bios-and-testing.md#bios):

| Patch | Check |
| :--- | :--- |
| All | No `System ROM Test Failed`, and `hwtest` shows `BIOS ROM ... OK` |
| `bootmenu` | `Press Esc for boot menu` for about three seconds. Try each number, and no key |
| `joystick` | GW-BASIC or another PC program: moving the joystick or mouse types nothing |
| `ports` | PC programs work as before, and floppy, keyboard and mouse too |
| `cartstart` | 2.10 only. Needs a cartridge made for it, so a normal start is enough |

## What Has Been Tested

The commands in steps 2, 5 and 6 were run, except `gw`. In Mindset_Rust:

- The disk started by itself on BIOS 1.07 and 2.10. Part 1 ran to the end on both, and the file held every screen. The space bar was not held, so those three lines said `not run`.
- Part 2 was tried with the picture test, part 3 with the test card and the pointer. Part 4 ran to the end on both versions, and part 5 on 1.07.
- Ending and starting again added new results to the file. A full disk gave a message, and the file system stayed in order.
- Part 6 ran on both versions, with the mouse in either socket. One step per frame gave about 52 % for the slow ways left and up, and 100 % for the fast ones. Two steps per frame gave 100 % everywhere. `Esc` in the middle goes back to the menu. No hand has moved a real mouse for it.
- Part 7 ran on both versions, with the mouse in either socket. In socket B, keys were lost and wrong ones came. In socket A, keys were lost. With the emulator's own remedy switched on, no key was lost.
- Part 8 ran on 2.10, and all 400 lines were there. In a copy of the emulator without port `8200h`, only `EVEN` appeared. On 1.07 it says that it needs a Mindset II.
- The second picture of part 8 always showed `EVEN` in Mindset_Rust 0.1.8. In a copy that was wired like the drawing, the words took turns, and the text came back afterwards at eight different moments.
- `TEST` also works from MS-DOS 2.11. Started from the wrong drive, it gives a message.

Not tried: changing disks during the test, a write-protected disk, and a machine that really stops. Nothing on this page was done with a real Mindset, a real floppy or real EPROMs. The advice about handling them is general and not special to the Mindset.

---

## See Also

- [Tools](../tools/README.md)
- [BIOS Walkthrough](bios-walkthrough.md)
- [Peripherals, MCUs & Storage](peripherals-and-storage.md): the cartridge header and the EPROM order
- [Resources, ROMs & Preservation](resources-and-preservation.md)
