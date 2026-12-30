# Repair Guide

[← Back to README](../README.md)

What to check when a Mindset does not start, or starts with an error. Mindset's own *Service Manual* (April 1984) usually ends with "replace the board", and those boards are no longer sold. So this page also uses what we know from the BIOS and from faults we caused on purpose in an emulator.

**A machine that was not used for years?** Go through [You Found a Mindset](found-a-mindset.md) first.

Not sure that anything is broken? Look at the [Troubleshooting](troubleshooting.md) page first.

**None of it was tried on a broken Mindset.** See [What Has Been Tested](#what-has-been-tested).

---

## Safety First

- **Do not open the power supply.** It works with mains voltage, and its parts hold a charge after you pull the plug. Even its fuse is not meant to be replaced, says the manual. If it is bad, [replace the whole supply](power-supply.md) or have a professional look at it.
- **The computer is never fully off while the cord is in.** The switch on the keyboard only works a relay. The supply keeps running, and one 5 V line (*trickle charge*) stays on. Pull the cord before you unplug a board, a chip or a module.
- Wait **at least 5 seconds** between switching off and on.
- Touch bare metal before you touch a chip, and keep chips in antistatic foam.
- Do not turn the sealed adjusting screws in the power supply and the Expansion Unit.

If the machine stood unused for many years, have the power supply checked before the first start. Old capacitors fail, and some of them do it with smoke. (That is general experience with computers of this age, not from a Mindset document.)

---

## The First Ten Minutes

These cost nothing and solve many problems:

1. Pull the cord. Take out all modules, cartridges and disks, the mouse and the joystick.
2. Check the keyboard cable. **The power switch is on the keyboard**, so a bad cable looks like a dead computer. No keyboard at all? [Build one](replacement-keyboard.md).
3. Take off the Expansion Unit (the upper box with the floppy drives). The lower box works alone.
4. Put the cord back, switch on and look for the red light.
5. If it works now, add one thing at a time, with the cord out each time.

If not, open the lower box and clean the contacts: board edges and chip legs, with isopropyl alcohol and cotton swabs. **Press the chips in sockets down, or take them out and put them back.** The manual names bad contacts as a common cause of faults that come and go.

**What a normal start looks like:**

| Time | You see or hear |
| :--- | :--- |
| At once | A click from the relay, the red light, a blank screen |
| After a few seconds | `(c) MINDSET Corp. 1983  Version 1.07` and `System Diagnostics in Progress` |
| Then | The light of drive B flashes, if there is an Expansion Unit |
| After 10–15 seconds | A cartridge or disk starts, or the MINDSET logo appears |
| About 12 seconds later | The logo turns |

After the cord was out, you get the **System Configuration screen with `Power Fail`** instead. That is not a fault: the settings and the clock are lost without power. Press `Alt + Reset` to go on.

**Where to go on:**

| Problem | Go to |
| :--- | :--- |
| No red light | [No Power](#no-power) |
| Red light, but no picture | [Dark Screen](#dark-screen) |
| `... Test Failed` | [Error Messages](#error-messages) |
| Less memory than there should be | [Finding a Bad Memory Chip](#finding-a-bad-memory-chip) |
| Something else | [Other Problems](#other-problems) |

---

## No Power

You need a digital multimeter. Measure at the connector `J8`, on the main board next to the power supply. The numbers are also in the drawing of the manual, on page 4-4.

| Pin | Wire | Voltage | Allowed |
| :---: | :--- | :--- | :--- |
| 1 | Red | +5 V | 4.875 to 5.125 V |
| 2, 5 | Green, blue | Ground | |
| 3 | Orange | +12 V | 11.4 to 12.6 V |
| 4 | Brown | −12 V | −11.4 to −12.6 V |
| 6 | White | Trickle charge | 4.875 to 5.125 V. About 5.2 V while switched off |

Clip the meter on while the cord is out, so that you cannot slip and cause a short circuit. **All voltages should be there as soon as the cord is in**, before you switch on.

| Result | Meaning |
| :--- | :--- |
| All right, and `K1` clicks when you switch on | Fault on the main board |
| All right, but no click | Keyboard cable, keyboard board, `U17` (reads the switch), or the main board, in this order |
| Wrong | Pull the cord, unplug the power supply (`P8`) and measure at its plug |
| Still wrong at the open plug | The power supply. [What can replace it](power-supply.md) |
| Right at the open plug | Something pulls the voltage down: look for a short circuit |

**Looking for a short circuit:** with the cord out and `P8` unplugged, measure the resistance on the main board from pin 2 to pins 1, 3, 4 and 6. It should be high, or climb while you measure. **Zero is a short circuit.** Then take out one thing at a time and measure again: the fan (`J13`), the chips in sockets, the board for the modules, the board for the cartridges. If the short is gone, you have found the part. If it never goes, look on both sides of the board for metal bits and dried liquid.

In the Expansion Unit, measure +12 V across `C2` and +5 V across `C3` on the disk controller board. To find what pulls them down, unplug in this order: fan, lights, drive power, drive cables, `U24`, memory chips.

---

## Dark Screen

**First the simple things:** is the monitor on, the brightness up, the cable good? The Mindset has three picture outputs. Try another one. If one of them works, the computer is fine. With a TV, check the channel switch on the back.

If all three are dark, the manual says to replace these one after the other:

| Order | Chip | What it is |
| :---: | :---: | :--- |
| 1 | `U43` | Graphics chip (GCP), draws |
| 2 | `U42` | Display chip (VDP), makes the picture |
| 3 | `U78` | Main processor, 80186 |

There are no new `U42` and `U43`: Mindset made them itself. You can only try them from another Mindset. So check these before:

- **The memory in the main unit.** We tried it: with a data line or an address line stuck in the first 32 KB, the screen stays **dark, with no message at all**. The BIOS needs this memory to run. One bad *bit*, on the other hand, usually gives `System RAM Test Failed`.
- **The BIOS chips `U59` and `U60`.** Without them nothing runs. If they are in sockets, press them down. If you can read EPROMs, [read and check them](real-mindset-testing.md#6-try-a-changed-bios).
- **`U78` in its socket.** It has a metal cover and a latch. Hold the cover with your thumb when you open it, or it jumps out. One edge of the chip has no notch, and it goes to the same edge of the socket. Clean the contacts.

If the screen has one plain color, such as dark red, the picture memory may be the cause: a stuck data line there gave us exactly that, without a message.

A cartridge with our tester does not help here, because it needs a working BIOS and screen.

---

## Error Messages

The BIOS tests itself at every start and shows what failed. After a key press it goes on, so you can often still use the machine to look for the fault.

| Message | What was tested | First suspect | Manual says, in this order |
| :--- | :--- | :--- | :--- |
| `System RAM Test Failed` | The first 32 KB | Memory chips on the main board | Main board, `U78` |
| `System ROM Test Failed` | The sum of the whole BIOS | `U59`, `U60` and their sockets | Main board, `U78` |
| `Display RAM Test Failed` | 32 KB of picture memory | Memory chips on the main board | Main board, `U78` |
| `Expansion RAM Test Failed` | All memory above 32 KB | [One of 28 chips](#finding-a-bad-memory-chip) | Contacts to the Expansion Unit, its voltages, memory chips, disk controller board |
| `System Timer Test Failed` | The timers in the processor | `U78` | `U78`, main board |
| `DMA Controller Test Failed` | Copying by the processor | `U78` | `U78`, main board |
| `Graphics Coprocessor Test Failed` | A small drawing | `U43` | `U43`, main board, `U78` and `U42` |
| `Display Processor Test Failed` | Colors read back | `U42` | `U42`, main board, `U78` and `U43` |
| `Bad Cartridge in Slot 1` or `2` | The sum of the cartridge | Its contacts | See [Other Problems](#other-problems) |

- **`First suspect` is our own opinion**, from what the BIOS tests. A shop in 1984 swapped the whole main board. You will rather want to find the chip.
- **Only one beep on BIOS 2.10?** It does not write `Display Processor Test Failed`, but beeps.
- **`Fixed Disk Test Failed`** exists only in BIOS 2.10.
- The manual also lists `Printer Module`, `RS-232-C Module`, `Real Time Clock` and `Modem Module`. We found nothing in the BIOS that ever shows them. A module that is broken is simply not found.
- More about the tests: [BIOS Walkthrough](bios-walkthrough.md#2-self-tests-before-the-screen-works).

---

## Finding a Bad Memory Chip

The System Configuration screen (`Alt + Sys Config`) shows the memory size. The normal sizes are 32 KB without the Expansion Unit, 128 KB with an empty one, and up to 256 KB with all sockets filled.

**Too little memory is a fault too, even without a message.** The BIOS looks at the first bytes of each 32 KB. If they are wrong, it stops counting there. So the fault is in the *first missing* 32 KB.

### With Our Hardware Tester

Start [`hwtest`](../tools/guides/bios-and-testing.md#hardware-tester) from a disk or cartridge and press `1`. A bad place looks like this:

```text
Memory         256 KB FAIL at 2F124
  Bad: U43
```

It tests all of the memory, shows the first bad address, and names up to four bad chips. This is the table it uses:

| Address | Bits 0–3 | Bits 4–7 | Bits 8–11 | Bits 12–15 | |
| :--- | :---: | :---: | :---: | :---: | :--- |
| `08000–0FFFF` | `U85` | `U66` | `U47` | `U34` | Not in sockets |
| `10000–17FFF` | `U84` | `U65` | `U46` | `U33` | Not in sockets |
| `18000–1FFFF` | `U83` | `U64` | `U45` | `U32` | Not in sockets |
| `20000–27FFF` | `U82` | `U63` | `U44` | `U31` | Sockets, right column |
| `28000–2FFFF` | `U81` | `U62` | `U43` | `U30` | Sockets |
| `30000–37FFF` | `U80` | `U61` | `U42` | `U29` | Sockets |
| `38000–3FFFF` | `U79` | `U60` | `U41` | `U28` | Sockets, left column |

All of them are on the disk controller board in the Expansion Unit. Left and right are as seen from the front. The manual also lists a board with all 256 KB from the start, where the last 16 chips may not have sockets. **Do not mix them up with `U42`, `U43` and `U60` in the lower box**, which are something else.

**Check before you buy a chip:** swap the named one with its neighbor, if both have sockets, and test again. If the other name appears, the chip is bad. If the same name appears, look at the socket and the board.

| It says | Meaning |
| :--- | :--- |
| `Bad: U81 U62` | Both chips gave wrong bits, at the shown address or at another one |
| `Bad: over 4 chips. Bad contact?` | So many chips rarely fail at once. Look for a bad contact between the two boxes, then on the disk controller board |
| `Bad: chip on the main board` | The first 32 KB (`00000–07FFF`), in the lower box |
| No `Bad:` line | The machine has more than 256 KB, such as a Mindset II. The table does not apply to it |

If `Address lines` fails together with `Memory`, repair the memory first: bad memory can cause both.

**If the tester stops at its menu when you press `1`**, suspect the row `08000–0FFFF`. The cartridge version runs in that memory, so it cannot survive a dead chip there.

The chips are of type **4416** (16K × 4 bits), 200 ns or faster. Mindset used `4416-20`.

`Address lines FAIL line A17` means that two addresses reach the same place. That is rarely a memory chip. Look for bad contacts between the two boxes, then on the disk controller board.

### With Mindset's Diagnostic Disk

If you have the disk with `DIAG.EXE`, start it and press `M`, `A`, and the number for your memory size. After each round it writes something like `FAULT IN CHIP U43`. It does not test the first 64 KB, so use `hwtest` for those. Both use the same table.

---

## Using the Hardware Tester

[`hwtest`](../tools/guides/bios-and-testing.md#hardware-tester) runs on the Mindset, writes to no disk, and needs a working BIOS, screen and keyboard.

```bash
tools/hwtest.py hwtest.com             # to start from MS-DOS
tools/hwtest.py hwtest.bin             # a cartridge, for a machine that cannot start from a disk
```

| Press | If it shows a problem |
| :--- | :--- |
| `1` Automatic | `BIOS ROM`: `U59`, `U60`. `Memory`: [see above](#finding-a-bad-memory-chip). `Display memory`: main board. `Graphics chip`: `U43`. `Clock running`: `U17` |
| `2` Picture | Missing color bars on one output only: cable or monitor. On all of them: `U42` or picture memory |
| `3` Sound | Built-in chip silent: volume, cable, then `U16` |
| `4` Keyboard | A key without a code: clean the keyboard. No key works: cable, [the keyboard's processor](#the-chips), `U17` |
| `5` Joystick, mouse | They are connected to the keyboard: [its processor](#the-chips), or the [receiver of that socket](chips.md#what-is-wrong) |
| `6` Read a disk | Some `X`: try another disk, then clean the heads. All `X`: `U24` in the Expansion Unit, then the drive |

Let the automatic test run for an hour, too: press the space bar now and then. Some faults only show when the machine is warm.

A disk needs the Expansion Unit, and the Expansion Unit may be the problem. For that case a [cartridge](cartridge-guide.md) is worth having **before** something breaks.

---

## Other Problems

| Problem | Check, in this order |
| :--- | :--- |
| **Configuration screen at every start** | Does the cord stay in between? The settings need it. If yes, look at the trickle charge (pin 6 of `J8`) and `U17` |
| **Keyboard dead** | Unplug mouse and joystick. Cable, [the keyboard's processor](#the-chips), keyboard board, `U17` |
| **Wrong letters** | [The keyboard's processor](#the-chips) |
| **Cartridge does not start** | Knob turned? `Cart 1` before `Disk` in the configuration? Contacts clean? Try the other slot, and without the Expansion Unit. Then `U78` and the board with the slots |
| **`Bad Cartridge`** | Clean the contacts of the cartridge. If it stays, a chip in it may have lost data |
| **RAM cartridge forgets** | Leave it in the computer, with the cord in, for 24 hours. If that does not help, its battery is worn out |
| **Disk does not start** | 360 KB double-density disk? Other drive or disk? Clean the heads with a cleaning disk. Cables `P2`–`P5`, then `U24`, the disk controller board, the drive |
| **Works without the Expansion Unit** | Bent pins between the boxes. Then in the upper box: `U24`, memory chips, fan, disk controller board, drives |
| **Works until a module is in** | The module, or a bent contact in its slot |
| **Comes and goes** | Contacts: clean and press in everything that is plugged. Is the fan turning? |

---

## The Chips

**Looking for another number?** [Every Chip and What It Does](chips.md) lists 211 parts of all boards, and the [Chip Finder](https://thepublicer.github.io/mindset_computer_doc/tools/chipfinder.html) searches them in your browser.

**On the main board**, all of these were in sockets in 1984. Later machines may have some soldered in.

| Chip | What it is | Can you replace it? |
| :---: | :--- | :--- |
| `U78` | 80186 processor, 6 MHz | Yes, a standard part. It must have the same package |
| `U59`, `U60` | BIOS, high and low half | Yes, [with EPROMs](real-mindset-testing.md#6-try-a-changed-bios) |
| `U16` | 8042 with the sound program | Only with its program inside. An empty 8042 does nothing |
| `U17` | 8042 for keyboard, clock and settings | The same |
| `U42`, `U43` | Mindset's own display and graphics chips | Only from another Mindset |

**In the keyboard:** a processor with its own program. It is `U5` on the older board 100064-001, and `U3` on the newer 100064-004. **In the Expansion Unit:** `U24`, the floppy controller, and 16 memory chips.

Changing a chip in a socket:

1. Cord out. Take a photo, so that you know which way the notch points.
2. Lift both ends little by little, best with a chip puller.
3. Straighten the legs of the new one, press it in evenly, and look for legs that are bent under.
4. **Check the notch again.** A chip that is the wrong way round is destroyed when you switch on.

## Opening the Machine

Cord out, keyboard, modules and cartridges off, Expansion Unit off (lift it straight up). The screws are on the bottom. Keep them in order, because they differ.

| To reach | Do this |
| :--- | :--- |
| Chips and `J8` on the main board | Take off the top cover: tilt up the rear and slide it back |
| Power supply | Unplug `J8` and the fan (`J13`), then four screws from below |
| Cartridge slots | They come out with the front panel, three screws from below. Watch the three lights behind it |
| Main board | Power supply and front panel out first, then one screw in the middle and the plastic tabs |
| Expansion Unit | Six screws from below |

Chapter 5 of the manual has drawings for all of it.

---

## What Has Been Tested

| | |
| :--- | :--- |
| **In a changed emulator with faults, BIOS 1.07 and 2.10** | A stuck bit in the first 32 KB, the expansion memory and the picture memory. A stuck data line in each of them, a stuck address line in the first 32 KB, and a wrong bit in the BIOS. This gave the messages and dark screens described here. `hwtest` found the bad bit at `2F124` and the bad line `A17`, and named the right chips for single bits, for whole chips and for up to four at once, in four of the seven rows. With a dead chip in the row `08000` it stopped at its menu |
| **With the original diagnostic program in that emulator** | The table of memory chips. 12 faults in six of the seven banks, and the program named the chip from the table each time. For the bank at `08000`, which it does not test, the names come from its own list |
| **Read in the BIOS** | What each test does, the counting of memory, the beep of 2.10 |
| **From the Service Manual** | Voltages, connectors, chip positions, the order of replacing, taking apart |
| **Our own opinion** | The column *First suspect*, and which chips to blame in the table for `hwtest` |
| **Not tested** | Everything on a real machine |

Did you repair a Mindset? Please tell us in an [issue](https://github.com/thePublicer/mindset_computer_doc/issues) what it was. That would be worth more than this whole page.

**Sources:** the *Service Manual* at [Bitsavers](https://bitsavers.org/pdf/mindset/), with fault-finding charts for every part (TS-1 to TS-17), and the disassembled BIOS.

## See Also

- [Every Chip and What It Does](chips.md)
- [Replacing the Power Supply](power-supply.md)
- [A Replacement Keyboard](replacement-keyboard.md) and [A Mouse or Joystick](mouse-and-joystick.md)
- [Modern Screens and Drives](modern-screens-and-drives.md)
- [BIOS Walkthrough](bios-walkthrough.md)
- [Hardware tester](../tools/guides/bios-and-testing.md#hardware-tester)
- [Testing on a Real Mindset](real-mindset-testing.md)
- [Cartridge Maker's Guide](cartridge-guide.md)
- [Module Maker's Guide](module-guide.md)
