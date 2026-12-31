# You Found a Mindset

[← Back to README](../README.md)

In a cellar, in an attic, at an auction: you have a Mindset from 1984 and do not know what to do with it. This page goes through it in a safe order. Each step tells you when to stop.

You need no knowledge of electronics for steps 1, 4 and 6. Step 2 needs a screwdriver, and one part of it a multimeter.

**The three rules**

1. **Do not switch it on yet.** Look first.
2. **Do not put an old disk into it yet.** A dirty or badly set drive can destroy the only copy of something.
3. **Do not throw anything away.** A sheet of paper or an odd plug-in module may be [the only one known](#6-what-is-rare).

---

## 1. Look at What You Have

A complete Mindset looks like this:

| Part | How to know it | Without it |
| :--- | :--- | :--- |
| **System Unit** | The lower box, with two openings for cartridges in front | Nothing works |
| **Keyboard** | On a cable. **It has the power switch** | The machine cannot be switched on. [Build one](replacement-keyboard.md) |
| **Expansion Unit** | The upper box, with the floppy drives | It works, with 32 KB of memory and only from cartridges |
| **Modules** | Small plug-in boxes in the back | Fine. They are extras: sound, printer, serial port, modem |
| **Cartridges** | They lock with a knob on the left | Fine |
| **Mouse or joystick** | Plugs into the side of the keyboard | Fine. [What fits](mouse-and-joystick.md) |

**Take photos before you move anything:** all sides, the label with the model, the modules and where they sat, the disks with their labels.

| The label says | You have |
| :--- | :--- |
| `M1001`, also with `-S`, `-V` or `-VS` | The first Mindset. Nearly all of our pages are about this one |
| `M1000II`, `M1500` | A [Mindset II](mindset-ii.md). Rarer. Its memory module in the back must stay in |

The label is not always right: some machines were changed to a Mindset II later. The version on the screen tells you more ([step 3](#3-switch-it-on)).

---

## 2. Before You Switch It On

**Never open the power supply itself.** It works with mains voltage, and its parts stay charged after you pull the plug.

1. **It was made for America: 110 to 120 V, unless its label says something else.** In a country with 220–240 V, do not plug it in without a transformer that gives the right voltage and enough power.
2. **Is the cord good?** No cracks, no bare wire.
3. **Shake the boxes gently.** If something rattles, find it. A loose screw can cause a short circuit.
4. **Take out everything that you can:** disks, cartridges, modules, mouse, joystick, and the Expansion Unit (lift it straight up). *On a Mindset II, leave the memory module in.*
5. **Look inside.** The screws are on the bottom ([how to open it](repair-guide.md#opening-the-machine)). Look for dirt, rust, dried liquid, burnt places and nests. Clean with a soft brush. After water damage, stop and ask somebody with experience.

### The Power Supply

It is as old as the machine, and it is the part most likely to fail. If it fails badly, it can take the chips with it. The two chips that Mindset made itself cannot be bought anywhere.

**The careful way** is to test it alone. With the cord out, unplug its plug `P8` from `J8` on the main board. Then put the cord in and measure at the open plug:

| Pin | Must be |
| :---: | :--- |
| 1 and 6 | 4.875 to 5.125 V. On pin 6 about 5.2 V is fine |
| 3 | 11.4 to 12.6 V |
| 4 | −11.4 to −12.6 V |
| 2 and 5 | Ground: the black lead of the meter goes here |

- **Right:** pull the cord, plug it in again, and go to step 3.
- **Wrong, or it smells, hums or smokes:** pull the cord. [Have it repaired, or replace it](power-supply.md).
- **Nothing at all:** a few supplies need a load to start. We do not know whether this one does.
- **You have no meter, or are not sure?** A repair shop for old radios or a retro computer club can do this in minutes.

A good result means that it works today. It says nothing about next year.

---

## 3. Switch It On

Connect the keyboard and a screen, and nothing else.

**Which screen?** Use the round plug `Composite Video` and a TV that takes American pictures (NTSC). Most do. If the TV stays dark, it may be the TV: [Modern Screens and Drives](modern-screens-and-drives.md#screens).

Stay with the machine, and keep a hand near the plug. **Pull it at the first smoke, crackling or smell of burning.**

| Time | You should see or hear |
| :--- | :--- |
| Cord in | Nothing. But parts of it have power now |
| Switch on (on the keyboard) | A click, a red light |
| A few seconds | `(c) MINDSET Corp. 1983  Version 1.07` and `System Diagnostics in Progress`. **Take a photo of this** |
| 10 to 15 seconds later | A settings screen with `Power Fail` |

**`Power Fail` is good news.** It only means that the machine had no power for a while. It has forgotten the time and its settings. Press `Alt`+`Reset` to go on. After a while, the MINDSET logo appears and begins to turn.

- **Is the version not `1.07` or `V2.10`?** Then your machine has a BIOS that nobody has written about. Please [tell us](https://github.com/thePublicer/mindset_computer_doc/issues).
- **Something else happened?** The [Repair Guide](repair-guide.md) starts at exactly this point.

Let it run for half an hour, and feel now and then whether something gets very hot. Then switch it off and pull the cord. Add the parts again, **one at a time, with the cord out each time**. After each part, switch on and look.

---

## 4. Save the Disks First

This is the step that most people do too late. The disks are 40 years old. Some of them can be read only one more time.

**Do not try them in the Mindset "just to see".** First:

1. **Look at the shiny surface.** White or gray spots are probably mold. Put such a disk aside, away from the others.
2. **Cover the notch at the side with tape.** Now nothing can write on the disk.
3. **Copy it with a modern computer.** You need a 5¼-inch drive and a small board, the *Greaseweazle*. The [Floppy Preservation Guide](floppy-preservation.md) has every command.
4. **Check the copy** in your browser: [Disk Checker](https://thepublicer.github.io/mindset_computer_doc/tools/diskchecker.html).

**You do not want to buy a drive for this?** Ask a retro computer club or a computer museum. Many have one. Go there with the disks rather than mailing them.

Begin with the disks that somebody labeled by hand and the ones in [step 6](#6-what-is-rare). A disk of MS-DOS exists elsewhere. A letter, a drawing or a program that the owner made exists only there. It may be private, too: look before you share it.

---

## 5. Use It, and Test It

Now that the originals are safe, use **copies** in the Mindset.

Clean the heads of its drives before the first disk, with a cotton swab and a little isopropyl alcohol. Then try a disk that does not matter.

**Our test disk** starts by itself and finds bad memory, silent sound channels and more. It takes about half an hour, and you need no knowledge. [How to get it and run it](help-us-test.md).

**Please send us the result.** So far, nothing in this project has run on a real Mindset. Yours could be the first. It would settle dozens of [open questions](open-questions.md).

| And then | Go to |
| :--- | :--- |
| Play new games | [Download](https://github.com/thePublicer/mindset_computer_doc/releases/tag/games-1.0) |
| See which programs exist | [Software Catalog](software-catalog.md) |
| Run programs for the IBM PC | [Running PC Software](running-pc-software.md) |
| Use a USB stick in place of floppies | [Modern Screens and Drives](modern-screens-and-drives.md#a-usb-floppy-emulator) |
| Write a program in BASIC | [Start with BASIC](basic-start.md) |

---

## 6. What Is Rare

Look for these before you clean up. For most of them, **a photo is already a great help**.

| Do you have… | Why it matters | What helps |
| :--- | :--- | :--- |
| An original disk of **Lumena, Designer, 4-Point or Caddraft** | [Our copies do not start](software-catalog.md#missing-software) | A *flux* copy of the disk, which keeps the copy protection |
| Any disk with a number **`M42xx`** | Programs for the Mindset II. We have none | The same |
| Disks of the **First Mindset Users Group** | We have only its newsletters | A copy |
| **A version other than 1.07 and 2.10** on the first screen | Unknown to us | A photo. Later perhaps a [copy of the chips](resources-and-preservation.md) |
| Anything about the **graphics chip or display chip** on paper | It would answer more than all our tests | Photos or a scan of every page |
| **A module**, above all for video or a printer | We have photos of few, and tried none | Photos of both sides, with the numbers on the chips readable |
| A **Mindset II** or anything with **`M-3000`** on it | We know little about their boards | Photos of the boards and the plugs in the back |
| Manuals that are not in the [list of known ones](resources-and-preservation.md#bitsavers-pdfmindset-document-archive) | | The title and the number on the back. Then a scan |

**Tell us in an [issue](https://github.com/thePublicer/mindset_computer_doc/issues):** what it is, and a photo. For that you need a free GitHub account, and what you write there is public. Please do not attach software or ROM files: most of them still belong to somebody.

---

## If You Do Not Want to Keep It

- **Do not recycle it, even if it is dead.** Its two special chips can save another Mindset.
- Do not separate the parts. A keyboard without a computer helps few people, and a computer without its keyboard cannot be switched on.
- A computer museum or a collector will be glad about it. Say whether it was switched on, and what happened.
- For a parcel, take the Expansion Unit off and pack it separately. Put cardboard into the floppy drives, and no disk.

---

## What Has Been Checked

- The start, the messages and the voltages come from Mindset's *Service Manual* of April 1984 and from the BIOS. We have seen the messages in an emulator only.
- The advice about old supplies, mold, cleaning, first tests and parcels is common experience with computers of this age. It does not come from Mindset.
- **We do not own a Mindset**, and nobody has followed this page with one yet. If something was different, please tell us.

## See Also

- [Repair Guide](repair-guide.md)
- [Help Us Test](help-us-test.md)
- [Floppy Preservation Guide](floppy-preservation.md)
- [Full Specifications](specifications.md)
