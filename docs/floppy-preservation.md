# Floppy Preservation Guide

[← Back to README](../README.md)

Mindset disks are about 40 years old, and they are failing. This page shows how to copy one to a modern computer, how to check that the copy is good, and how to make a new floppy from it.

**The short version**

1. Look at the disk. If it is moldy, do not put it into a drive.
2. Cover its write-protect notch.
3. Record the whole surface once, as [flux](#three-kinds-of-copy).
4. Turn that into an `.imd` and [check it](#3-check-the-copy).
5. Keep both files, with a photo of the label.

> We did not have a Greaseweazle or a real drive for this page. The commands follow the documents and source code of its version 1.23. The checking and repairing was tried on real disk images. See [What Has Been Tested](#what-has-been-tested).

---

## What You Need

| | |
| :--- | :--- |
| **A 5¼-inch drive** | Best: a 360 KB drive with 40 tracks, like the Mindset's. A 1.2 MB drive from a later PC can read these disks too, but is [bad at writing them](#5-write-a-floppy) |
| **A [Greaseweazle](https://github.com/keirf/greaseweazle/wiki)** | A small board between the drive and a USB port. It records what the drive's head sees, so it can also copy protected disks |
| **Power and a cable for the drive** | A 5¼-inch drive needs 5 V and 12 V, and a 34-pin ribbon cable with the wide connector for the drive |
| **Cleaning things** | Isopropyl alcohol and cotton swabs for the drive's heads |
| **A floppy that does not matter** | To try everything first |

Other ways:

- **An old PC with MS-DOS** and a 5¼-inch drive can make `.imd` files with [ImageDisk](http://dunfield.classiccmp.org/img/).
- **The Mindset itself** can send the files, but not an image of the disk, over a serial cable with [`transfer.py`](../tools/guides/disks-and-cable.md#serial-file-transfer). That is enough for your own texts and pictures.

---

## Three Kinds of Copy

| | Holds | Good for | Not good for |
| :--- | :--- | :--- | :--- |
| **Flux** (`.scp`) | What the head saw, several turns of each track | Keeping. You can read it again later with better software, without touching the disk | Emulators. Files are large |
| **`.imd`** | The sectors, their numbers and sizes, and **which ones were bad** | Checking, emulators, simple copy protection | Protection that needs more than sectors |
| **`.img`** | Only the contents of the sectors | Emulators, putting files on and off | Damaged or protected disks: it cannot say what is missing |

Make the flux copy first and the others from it. Then the old disk goes through the drive **only once**. That may be the last time it works.

---

## 1. Look at the Disk

- **White, gray or fuzzy spots** on the shiny surface are probably mold. Do not use the disk: the dirt scratches it, sticks to the heads, and gets onto the next disk. Keep it away from the others and look for somebody with experience.
- Turn the disk in its sleeve by hand, with a finger on the hub ring in the middle. It should move easily.
- Never touch the surface in the long window.
- **Cover the notch** at the side with tape. A 5¼-inch disk with a covered notch cannot be written. This protects it from your mistakes, and the Mindset's.
- Photograph the label and the sleeve.

Clean the heads before you start and whenever reading gets worse, with the drive switched off: a swab, a little alcohol, light pressure. Let them dry. If a disk squeals or the drive slows down, stop at once and clean the heads.

---

## 2. Read the Disk

Try everything on the disk that does not matter first.

`gw info` shows whether the Greaseweazle is there. Then record the disk, both sides:

```bash
gw read --revs=5 --tracks=c=0-41:h=0-1 label.scp
```

Always read 42 tracks, though a disk normally has 40. The original GW-BASIC disk hides a sector on the 41st track, for example. We have two copies of that disk, and in one of them this track is missing. If the drive knocks against its end, use `c=0-40`.

**In a 1.2 MB drive**, the tracks are twice as close together. Tell it to move two steps at a time:

```bash
gw read --revs=5 --tracks=c=0-41:h=0-1:step=2 label.scp
```

Now make the `.imd` from the recording. The disk can go back into its sleeve:

```bash
gw convert --format=ibm.scan --tracks=c=0-41:h=0-1 label.scp label.imd
```

`ibm.scan` looks for any sectors that are there. The Greaseweazle prints every track and what it found: 9 sectors on most Mindset disks, 8 on some.

Tracks without sectors at the end, or on the whole second side, can be normal: some disks use only one side or fewer tracks.

---

## 3. Check the Copy

[`diskcheck.py`](../tools/guides/disks-and-cable.md#disk-checker) from this project tells you whether anything is missing. The [Disk Checker](https://thepublicer.github.io/mindset_computer_doc/tools/diskchecker.html) does the same in your web browser, and also shows a map of the disk. On the command line:

```bash
tools/diskcheck.py check label.imd
```

A good copy looks like this:

```
label.imd
  40 cylinders, 2 sides, 9 sectors of 512 bytes (360 KB)
  All 720 sectors were read without errors.
  MS-DOS disk "GWBASV1_01": 7 files, 245760 bytes free
  No problems found.
```

This one is real, and has a bad sector:

```
11-4POI.IMD
  40 cylinders, 2 sides, 9 sectors of 512 bytes (360 KB)
  1 sector could not be read:
    cylinder 33 side 1: sector 8
  MS-DOS disk "4POINTV1_02": 14 files, 92160 bytes free
  What the bad sectors hit:
    PALETTE: 1 sector
  This image has problems.
```

So one file, `PALETTE`, is damaged, and the other 13 are fine.

**Old images from other people deserve a check too.** Of 17 Mindset disks in one collection we have, three contain sectors that could not be read, and nothing about them says so.

At last, [start the copy in an emulator](emulator-guide.md). For an MS-DOS disk, put it in drive B and look at some files.

---

## 4. When Sectors Are Bad

Try these in order. Stop when the check is clean.

1. **Clean the heads**, and read again into a **new** file. Never write over the first one.
2. **Read more turns**, only the bad track. For cylinder 33:

   ```bash
   gw read --revs=20 --tracks=c=33:h=0-1 label-track33.scp
   gw convert --format=ibm.scan --tracks=c=33:h=0-1 label-track33.scp label-track33.imd
   ```

3. **Try another drive.** The heads of two drives never sit in quite the same place. This helps most often.
4. **Look for the same disk from somebody else.**

To see what a second copy has that the first one lacks:

```bash
tools/diskcheck.py compare label.imd second.imd
```

It lists the sectors that are good in only one of them, and those that differ. If both read without errors but differ, they are probably two different versions, or somebody used one of the disks.

**If each copy has other bad sectors, put them together:**

```bash
tools/diskcheck.py merge label.imd label-track33.imd second.imd -o best.imd
```

It takes each sector from the first copy that has it without errors, and says which came from where and what is still missing. It also takes a recording of a single track. If two copies disagree about a sector that both could read, they are different versions, or somebody wrote on one of the disks. Then it writes nothing, because a mixture would be worse than a gap.

The [Disk Checker](https://thepublicer.github.io/mindset_computer_doc/tools/diskchecker.html) in the browser can compare and merge too.

If a sector stays bad, save the rest. This also finds deleted files:

```bash
tools/diskcheck.py recover label.imd -d saved
```

**Look at which file is hit.** A sector in free space or behind the end of a file does not matter. A bad `.EXE` that also came on another disk can be replaced.

---

## Copy-Protected Disks

Some Mindset programs come on disks that ordinary copying cannot copy:

| Disk | What is special |
| :--- | :--- |
| GW-BASIC | A sector on a 41st track |
| Vyper | Ten sectors on the first track, one of them with the number 12 |
| Odesta Chess 7.0 | Sectors with the numbers 130 and 131 on the first track |

These three work from an `.imd` in [Mindset_Rust](emulator-guide.md#mindset_rust). An `.img` loses the special sectors. `diskcheck.py` warns about such disks. For Vyper and Chess it reports missing sectors although the copies work, because their first track is unusual.

Keep the flux file of every protected disk. Other protections may need it.

---

## 5. Write a Floppy

**Use new or unimportant floppies marked "double density", "DD" or "360 KB".** High-density floppies (1.2 MB) need a stronger magnetic field and do not hold the data in a 360 KB drive. Never write on an original.

With a **360 KB drive**:

```bash
gw write --format=ibm.360 dos.img
```

For the smaller formats, use `ibm.320`, `ibm.180` or `ibm.160`. An `.imd` needs no format, because it describes itself:

```bash
gw write label.imd
```

The Greaseweazle reads each track back and compares it.

- **Check the `.imd` first.** From its source code, the Greaseweazle writes a sector that could not be read as an ordinary good one. The new floppy then hides the damage.
- **Do not use a 1.2 MB drive** if you can avoid it. Its narrow head leaves the edges of the old track in place, and the Mindset's wide head reads both. If you must, use a floppy that has never been written, and add `--tracks=step=2`.
- Start the Mindset from the new floppy, and keep the original in its box.

[`makedisk.py`](../tools/guides/disks-and-cable.md#disks), or [Mindset Commander](../tools/guides/disks-and-cable.md#mindset-commander) in a window, makes disks from your own files. MS-DOS must come from a Mindset MS-DOS disk.

---

## 6. Keep It

For each disk, keep in one folder:

- the flux file and the `.imd`
- photos of label, sleeve and manual
- a text file: what the label says, who made the copy, when, with which drive, and what `diskcheck.py` said
- a checksum, so that you notice when a file goes bad:

  ```bash
  shasum -a 256 label.scp label.imd > checksums.txt
  ```

Store copies in two places. **Do not tidy up:** a disk with somebody's old files on it is worth keeping as it was. But look before you share it, for letters, names and addresses.

If you have a Mindset disk that is not in the [known collections](resources-and-preservation.md), tell us in an [issue](https://github.com/thePublicer/mindset_computer_doc/issues). Most Mindset programs still belong to somebody, so please say what you have rather than attaching it.

---

## What Has Been Tested

| How | What |
| :--- | :--- |
| **With real images** | `diskcheck.py` on 22 images of Mindset disks. Two copies of the same disk were compared, and the two GW-BASIC copies. `merge` restored 47 different real images, each from three copies that we had damaged in different places. Vyper started from its merged copy. It refused three pairs of similar disks that were different versions. We had no two damaged copies of the same real disk |
| **In Mindset_Rust** | MS-DOS deleted three files, and `recover` brought them back unchanged, on BIOS 1.07 and 2.10. Vyper, Chess and GW-BASIC start from `.imd` files |
| **From documents and source code** | All Greaseweazle commands (version 1.23), and what it does with bad sectors |
| **General knowledge** | Handling, cleaning, mold, drives and floppies |
| **Not tested** | A real drive, a Greaseweazle, ImageDisk, a real floppy |

If you try it, please tell us what worked.

## See Also

- [You Found a Mindset](found-a-mindset.md)
- [Software Catalog](software-catalog.md)
- [Disk checker](../tools/guides/disks-and-cable.md#disk-checker)
- [Emulator Guide](emulator-guide.md)
- [Testing on a Real Mindset](real-mindset-testing.md)
- [Resources, ROMs & Preservation](resources-and-preservation.md)
