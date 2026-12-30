# GEM on the Mindset

[← Back to README](../README.md)

GEM is a desktop with windows, menus and a mouse, made by Digital Research for the IBM PC in 1985. Version 1.2 works on a Mindset with MS-DOS 2.11. This guide makes the disk for it.

All of this was done in the [Mindset_Rust](emulator-guide.md) emulator, not on a real Mindset. For one, write the finished images [back to floppies](floppy-preservation.md).

---

## Why It Needs a Special Disk

GEM's own first disk hangs on a Mindset, for two reasons:

| Problem | Repair |
| :--- | :--- |
| **The wrong picture driver.** The text file `ASSIGN.SYS` names a driver that is not on that disk. GEM does not notice and calculates forever | Our [screen driver for the Mindset](../tools/guides/pc-programs.md#screen-driver-for-gem) |
| **No mouse driver.** GEM's own drivers call `INT 33h`, where MS-DOS 2.11 has nothing | Our screen driver reads the mouse itself |

There are four versions of our driver. Choose one:

| Driver | Screen | Good for |
| :--- | :--- | :--- |
| `MINDC200` | 640×200, 4 colors | A steady picture, and programs that use color |
| `MINDM400` | 640×400, black and white | Twice as much in a window. The picture is interlaced, so it can flicker |
| `MINDC320` | 320×200, 16 colors | Color. The desktop has a blue background, but only half as much fits across |
| `MINDC400` | 640×400, 4 colors | **Only for a Mindset II.** The space of `MINDM400` and the colors of `MINDC200`. It can flicker too |

The desktop itself is black and white, except with `MINDC320`. There, GEM's dialogs are wider than the screen and lose their edges.

How we found out is told in [Running PC Software](running-pc-software.md#an-example-gem).

## What You Need

| | Notes |
| :--- | :--- |
| **GEM Desktop 1.2 for Tandy computers** | Images of its first two disks |
| A Mindset MS-DOS 2.11 disk, as an image | With `IBM80.COM` and `SETEQUIP.COM`, from Mindset's `UTILS` disk |
| The [tools](../tools/README.md) of this project | With Python 3 |
| `yasm` or `nasm` | To build the screen driver |
| A Mindset mouse | GEM is of little use without one |

**Do not use the PC's own CGA driver**, `IBMCHMP3.SYS` of the IBM edition. The desktop begins to appear, then says "Drive B: is not responding". The driver is set up for a mouse on a serial port, and that probably disturbs the Mindset's disk drives.

## Step 1: Collect the Files

In the `tools` folder:

```bash
./makedisk.py extract disk01.img -d gem
./makedisk.py extract disk02.img -d gem
yasm -f bin -D LINES=200 examples/gemdrv.asm -o gem/MINDC200.SYS
cd gem
mv DESKFPY.INF DESKTOP.INF
```

For another version, change the `yasm` line, and use its name in the steps below:

| Version | Options and name |
| :--- | :--- |
| 640×400, 2 colors | `-D LINES=400 examples/gemdrv.asm -o gem/MINDM400.SYS` |
| 320×200 | `-D WIDTH=320 examples/gemdrv.asm -o gem/MINDC320.SYS` |
| 640×400, 4 colors | `-D LINES=400 -D DEEP=2 examples/gemdrv.asm -o gem/MINDC400.SYS` |

`DESKTOP.INF` tells GEM which drives and icons to show. `DESKFPY.INF` is the one for two floppy drives.

**For 320×200 only**, make the windows narrow enough for the screen:

```bash
sed 's/^\(#W....\)..\(..\)../\101\226/' DESKTOP.INF > NEW.INF
mv NEW.INF DESKTOP.INF
```

Now write a new `ASSIGN.SYS`, which names the picture driver:

```bash
printf '01 MINDC200;Mindset\r\n' > ASSIGN.SYS
```

These are the 10 files that GEM needs:

| Files | What they are |
| :--- | :--- |
| `GEMVDI.EXE`, `GEM.EXE`, `GEM.RSC` | GEM itself |
| `DESKTOP.APP`, `DESKTOP.RSC`, `DESKTOP.INF`, `DESKHI.ICN`, `DESKLO.ICN` | The desktop and its icons |
| `ASSIGN.SYS`, `MINDC200.SYS` | The driver for screen and mouse. It has its own fonts |

`CALCLOCK.ACC` is optional: a calculator, a clock and a print spooler in the *Desk* menu. GEM loads them only if there is enough memory. With 256 KB they stayed away, and with 384 and 512 KB they were there.

## Step 2: Make the Disk

There are two ways.

### A Disk for Drive B

The simple way, if you have two drives:

```bash
../makedisk.py create ../gem.img GEMVDI.EXE GEM.EXE GEM.RSC DESKTOP.APP DESKTOP.RSC DESKTOP.INF DESKHI.ICN DESKLO.ICN ASSIGN.SYS MINDC200.SYS CALCLOCK.ACC
```

Start MS-DOS from drive A and type:

```
IBM80
SETEQUIP
B:
GEMVDI
```

### One Disk That Starts by Itself

This one goes into drive A, and GEM comes up without typing anything. It leaves about 80 KB free, and drive B for your own disks.

1. Make a copy of your MS-DOS disk, here `gemboot.img`. Look at what is on it with `../makedisk.py list ../gemboot.img`.
2. Delete everything that GEM does not need, to get about 230 KB free. Keep `IO.SYS`, `MSDOS.SYS`, `COMMAND.COM`, `IBM80.COM` and `SETEQUIP.COM`:

   ```bash
   ../makedisk.py delete ../gemboot.img FORMAT.COM CHKDSK.COM DEBUG.COM --in-place
   ```

   with the names from your own list.
3. Write the two files that MS-DOS reads at the start:

   ```bash
   printf 'FILES=20\r\nBUFFERS=10\r\n' > CONFIG.SYS
   printf 'echo off\r\nibm80\r\nsetequip\r\ngemvdi\r\n' > AUTOEXEC.BAT
   ```
4. Add them and GEM:

   ```bash
   ../makedisk.py add ../gemboot.img GEMVDI.EXE GEM.EXE GEM.RSC DESKTOP.APP DESKTOP.RSC DESKTOP.INF DESKHI.ICN DESKLO.ICN ASSIGN.SYS MINDC200.SYS CALCLOCK.ACC CONFIG.SYS AUTOEXEC.BAT --replace --in-place
   ```

You can also drag the files in with [Mindset Commander](../tools/guides/disks-and-cable.md#mindset-commander), as long as the disk holds the same ones in the end.

## Step 3: Start It

```bash
cd ..
mindset --bios boot.rom --floppy-a gemboot.img --save-disks
```

`--save-disks` keeps what GEM writes. In the emulator's window, click once to give it the mouse, and press Ctrl+Shift+G to get it back.

## Using GEM

| You want to | Do this |
| :--- | :--- |
| Open a menu | Move the pointer onto its name. No click is needed |
| Open a disk, folder or program | Double-click it. If nothing happens, click it once and choose *File*, *Open* |
| Move a window | Drag its title |
| Close a window | Click the box in its top left corner |
| Keep the desktop as it is now | *Options*, *Save Desktop*. It writes `DESKTOP.INF` |
| Use MS-DOS for a moment | *Options*, *Enter DOS Commands*. `EXIT` comes back |
| Leave GEM | *File*, *Quit* |

- **Restart the Mindset** before you run a Mindset program. GEM takes `INT EFh` for itself, and that is how programs reach the [Mindset's own graphics](bios-reference.md).

### GEM Paint

GEM Paint 1.0 is a separate program on its own disk. It works with our driver:

1. Start GEM from the [disk that starts by itself](#one-disk-that-starts-by-itself), in drive A.
2. Put the GEM Paint disk into drive B. It needs no installation.
3. Open drive B, then `GEMAPPS`, then `PAINT.APP`.

| Driver | Memory |
| :--- | :--- |
| `MINDC200`, `MINDM400` | Runs with 256 KB, but the page is smaller |
| `MINDC320` | Needs more than 256 KB. With 256 KB, Paint goes back to the desktop. 384 KB is enough |
| `MINDC400` | Tried with 512 KB, which every Mindset II has |

**Take a driver built from the present source.** With older ones, colored patterns become plain blocks, the tap spoils the picture, menus cut off the top of their first line, and *Make Pattern* gives a wrong pattern.

#### More Fonts

The driver brings one font, "Mindset". The Tandy edition of GEM has another, "Swiss", on its two driver disks:

| Driver | Files |
| :--- | :--- |
| `MINDC200`, `MINDC320` | `IBMLSS10.FNT`, `IBMLSS14.FNT`, `IBMLSS18.FNT`, `IBMLSS36.FNT` |
| `MINDM400`, `MINDC400` | `TDY2SS10.FNT`, `TDY2SS14.FNT`, `TDY2SS18.FNT`, `TDY2SS36.FNT` |

The number is the size in points. Take the ones you want, and put them on the disk with `GEMVDI.EXE`. Then name them in `ASSIGN.SYS`, below the driver. Each line begins with two spaces and ends with a semicolon:

```
01 MINDC200;Mindset
  IBMLSS10;
  IBMLSS18;
```

Paint shows them in its *Font* menu. It also offers each size doubled. If you choose another font or style while you type, the text you are typing changes, too.

#### Printing

A Mindset needs its [printer module](peripherals-and-storage.md#printer-module-any-slot-id-0x70) for this. *File*, *To Output...* prints a picture. Paint hands it to another program of GEM, `OUTPUT.APP`. For an Epson printer you need these files of the Tandy edition:

| Files | Where |
| :--- | :--- |
| `EPSMONH3.SYS`, `EPSHSS10.FNT`, `EPSHSS14.FNT` | On the disk with `GEMVDI.EXE` |
| `OUTPUT.APP`, `OUTPUT.RSC` | On either disk, in its main folder. The two need 65 KB |

1. Add the printer to the end of `ASSIGN.SYS`:

   ```
   21 EPSMONH3;Epson
     EPSHSS10;
     EPSHSS14;
   ```
2. Put a line with `PATH A:\;B:\` into `AUTOEXEC.BAT`, before `gemvdi`. Without it, GEM says that it cannot find the file.
3. Set the printer to **feed the paper by itself after a carriage return** (*automatic line feed*). GEM sends no line feeds. Without this setting, everything is printed on one line.
4. In Paint, save the picture first. Then choose *To Output...* and press Enter.

A page takes a few minutes. Every color but white comes out in black, or as a pattern of black dots.

**The picture `TIGER.IMG` from the Paint disk does not print.** GEM keeps on working and never ends. The Tandy screen driver does the same. Open it in Paint, save it under another name with *Save as...*, and print that one.

**In the emulator:** Mindset_Rust has a printer from version 0.1.9. Start it with `--printer pages`, and every page becomes a picture in the folder `pages`. It feeds the paper by itself, so step 3 is not needed.

The [Printing Guide](printing-guide.md) has the printer codes, and a viewer for the pages in your browser.

## If It Does Not Work

| You see | Reason |
| :--- | :--- |
| It hangs before the desktop appears | `ASSIGN.SYS` names a driver that is not on the disk |
| The Mindset restarts while the desktop loads | Too little memory. GEM does not check for that. With 256 KB, load nothing else before it, and prefer `MINDC200` |
| "Drive B: is not responding" | The PC's CGA driver. Use ours |
| "This screen driver needs a Mindset II" | `MINDC400` on an older Mindset. Take another driver |
| `MINDC400` looks coarse, and letters have gaps | Mindset_Rust before 0.1.7 shows only half of the lines. Take a newer version |
| Windows hang over the right edge | `DESKTOP.INF` is for 640 dots. See the `sed` command in step 1 |
| No *Calculator* in the *Desk* menu | Too little memory, or `CALCLOCK.ACC` is missing |
| No pointer that moves | The mouse. The driver finds it in either socket |

**No mouse at all?** The desktop appears without one too, but there is little to do in it.

## With the Tandy Driver

Before we had our own driver, GEM ran with the one for the Tandy 1000, and it still does. Take `TD1000H3.SYS`, `IBMLSS10.FNT` and `IBMLSS14.FNT` from GEM's disks and add [`MOUSE.COM`](../tools/guides/pc-programs.md#mouse-driver-for-pc-programs). `ASSIGN.SYS` then says:

```
01 TD1000H3;Tandy 1000
  IBMLSS10;
  IBMLSS14;
```

Type `MOUSE` before `GEMVDI`. The picture is black and white with 640×200 dots, and the pointer moves in small jumps, because `MOUSE.COM` looks at the mouse only 18 times a second.

## Which Versions Work

| Version | Result |
| :--- | :--- |
| 1.2 for Tandy computers | **Works** |
| 1.2 for the IBM PC (September 1985) | **Works** with `TD1000H3.SYS` from the Tandy edition. Not tried with our driver |
| 1.1, 2 and 3 | Not tried: we have no copies |

## What Has Been Tested

In Mindset_Rust 0.1.3, with the Tandy edition and MS-DOS 2.11. BIOS 1.07 had 256 KB of memory and 2.10 had 512 KB.

**With our driver:**

| | `MINDC200` | `MINDM400` | `MINDC320` |
| :--- | :--- | :--- | :--- |
| Both kinds of disk from step 2 start | 1.07 and 2.10 | 1.07 and 2.10 | 1.07 and 2.10 |
| Desktop and menus | 1.07 and 2.10 | 1.07 and 2.10 | 1.07 and 2.10 |
| A disk opened with a double-click | 1.07 and 2.10 | 1.07 and 2.10 | 1.07 and 2.10 |
| A window dragged | 1.07 and 2.10 | 1.07 and 2.10 | 1.07 and 2.10 |
| *Quit*, then GEM started again | 1.07 and 2.10 | 1.07 and 2.10 | 1.07 |
| *Enter DOS Commands* and `EXIT` | 1.07 | 2.10 | 2.10 |
| With `MOUSE.COM` loaded too | 1.07 | 1.07 and 2.10 | 1.07 |
| GEM Paint starts and draws a shape | 1.07 and 2.10 | 1.07 and 2.10 | 1.07 with 384 KB, and 2.10 |
| GEM Paint fills a shape with a pattern | 1.07 and 2.10 | 1.07 with 384 KB, and 2.10 | 2.10 |
| GEM Paint opens its picture `TIGER.IMG` | 2.10 | 2.10 | 2.10 |

In GEM Paint, these also worked with `MINDC200` on 2.10: line, pencil, brush, spray, eraser, text, polygon, zoom, flipping a selected part, and saving a picture and opening it again. *Quit* came back to the desktop, tried with `MINDM400`. `SNAPSHOT.ACC` was not tried. This was in Mindset_Rust 0.1.6.

Fonts, patterns and printing were tried on 30 December 2026 in Mindset_Rust 0.1.8:

| | Tried with |
| :--- | :--- |
| Fonts "Mindset" and "Swiss" from 10 to 72 points; bold, italic, underlined | `MINDC200` on 2.10 |
| Pattern changed in the editor, then drawn with | `MINDC200` on 1.07 and 2.10 |
| *Make Pattern* | `MINDC200` on 1.07 with 384 KB and on 2.10; `MINDC400` and `MINDC320` on 2.10 |
| *Load Patterns*, *Save Patterns*, *Hide Patterns* | `MINDC200` on 2.10 |
| Printing to an Epson: page drawn from what GEM sent to the BIOS | `MINDC200` on 1.07 and 2.10; `MINDM400` and `MINDC400` on 2.10 |
| Printing to the emulator's printer | `MINDC200` on 1.07 and 2.10 |
| *To Output* on the screen | `MINDC200` on 2.10 |

With 256 KB, the printed tiger lacked its lower edge, because Paint's page is smaller. With 512 KB it was complete. The other printer drivers, plotters and cameras were not tried.

**`MINDC400`** was tried on 30 December 2026, on BIOS 2.10. It needs Mindset_Rust 0.1.7 or later: older versions lack a [port](graphics-vdp-gcp.md#640400-with-4-colors-on-the-mindset-ii) and show only half of its lines. We used a copy of 0.1.6 with that port added, and looked at the desktop and Paint again in 0.1.7. These worked: both kinds of disk from step 2, desktop and menus, opening a disk, dragging a window, *Quit* and starting again, *Enter DOS Commands* and `EXIT`, and `MOUSE.COM` loaded too. GEM Paint drew shapes, filled one with red and opened `TIGER.IMG`. On BIOS 1.07 the driver gives its message and returns to MS-DOS.

The calculator, clock and print spooler were in the *Desk* menu with 512 KB, and not with 256 KB. They were not opened. *Save Desktop* was not tried.

**With the Tandy driver:**

| | BIOS 1.07 | BIOS 2.10 |
| :--- | :--- | :--- |
| Both kinds of disk from step 2 start | Yes | Yes |
| Menus | Yes | Yes |
| A disk opened with a double-click | Yes | Yes |
| *Quit* | Yes | Yes |
| *Save Desktop*; *Enter DOS Commands* and `EXIT` | Yes | Not tried |
| Calculator | In the menu with 384 KB | Opened, with 512 KB |

A window was dragged, and a small program without graphics was started from the desktop and came back to it. With the IBM edition, the pointer moved on both versions and a menu opened on 1.07; the rest was not tried. GEM Paint was run with the Tandy driver only to compare a few pictures. GEM's setup program was not tried at all. **None of this has run on a real Mindset.**

## See Also

- [GEM Programming Guide](gem-programming.md): write a program for it
- [Running PC Software](running-pc-software.md): the same steps for other programs
- [Tested PC Programs](tested-programs.md)
- [Screen driver for GEM](../tools/guides/pc-programs.md#screen-driver-for-gem)
- [Mouse driver](../tools/guides/pc-programs.md#mouse-driver-for-pc-programs)
