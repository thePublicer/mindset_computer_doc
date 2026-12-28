# GEM on the Mindset

[← Back to README](../README.md)

GEM is a desktop with windows, menus and a mouse, made by Digital Research for the IBM PC in 1985. Version 1.2 works on a Mindset with MS-DOS 2.11. This guide makes the disk for it.

All of this was done in the [Mindset_Rust](emulator-guide.md) emulator, not on a real Mindset. For one, write the finished images [back to floppies](floppy-preservation.md).

---

## Why It Needs a Special Disk

GEM's own first disk hangs on a Mindset, for two reasons:

| Problem | Repair |
| :--- | :--- |
| **The wrong picture driver.** The text file `ASSIGN.SYS` names a driver that is not on that disk. GEM does not notice and calculates forever | The driver for the Tandy 1000, `TD1000H3.SYS` |
| **No mouse driver.** GEM calls `INT 33h`, where MS-DOS 2.11 has nothing | Our driver for the Mindset's own mouse, [`MOUSE.COM`](../tools/README.md#mouse-driver-for-pc-programs) |

How we found out is told in [Running PC Software](running-pc-software.md#an-example-gem).

## What You Need

| | Notes |
| :--- | :--- |
| **GEM Desktop 1.2 for Tandy computers** | Images of its first two disks. If you have the IBM PC edition instead, you still need `TD1000H3.SYS` from this one |
| A Mindset MS-DOS 2.11 disk, as an image | With `IBM80.COM` and `SETEQUIP.COM`, from Mindset's `UTILS` disk |
| The [tools](../tools/README.md) of this project | With Python 3 |
| `yasm` or `nasm` | To build the mouse driver |
| A Mindset mouse | GEM is of little use without one |

**Do not use the PC's own CGA driver**, `IBMCHMP3.SYS` of the IBM edition. The desktop begins to appear, then says "Drive B: is not responding". The driver is set up for a mouse on a serial port, and that probably disturbs the Mindset's disk drives.

## Step 1: Collect the Files

In the `tools` folder:

```bash
./makedisk.py extract disk01.img -d gem
./makedisk.py extract disk02.img -d gem
yasm -f bin examples/mouse.asm -o gem/MOUSE.COM
cd gem
mv DESKFPY.INF DESKTOP.INF
```

`DESKTOP.INF` tells GEM which drives and icons to show. `DESKFPY.INF` is the one for two floppy drives.

Now write a new `ASSIGN.SYS`, which names the picture driver and its two fonts:

```bash
printf '01 TD1000H3;Tandy 1000\r\n  IBMLSS10;\r\n  IBMLSS14;\r\n' > ASSIGN.SYS
```

These are the 13 files that GEM needs:

| Files | What they are |
| :--- | :--- |
| `GEMVDI.EXE`, `GEM.EXE`, `GEM.RSC` | GEM itself |
| `DESKTOP.APP`, `DESKTOP.RSC`, `DESKTOP.INF`, `DESKHI.ICN`, `DESKLO.ICN` | The desktop and its icons |
| `ASSIGN.SYS`, `TD1000H3.SYS`, `IBMLSS10.FNT`, `IBMLSS14.FNT` | The picture driver and its fonts |
| `MOUSE.COM` | The mouse driver |

`CALCLOCK.ACC` is optional: a calculator, a clock and a print spooler in the *Desk* menu. GEM loads them only if there is enough memory. With 256 KB they stayed away, and with 384 and 512 KB they were there.

## Step 2: Make the Disk

There are two ways.

### A Disk for Drive B

The simple way, if you have two drives:

```bash
../makedisk.py create ../gem.img GEMVDI.EXE GEM.EXE GEM.RSC DESKTOP.APP DESKTOP.RSC DESKTOP.INF DESKHI.ICN DESKLO.ICN ASSIGN.SYS TD1000H3.SYS IBMLSS10.FNT IBMLSS14.FNT MOUSE.COM CALCLOCK.ACC
```

Start MS-DOS from drive A and type:

```
IBM80
SETEQUIP
B:
MOUSE
GEMVDI
```

### One Disk That Starts by Itself

This one goes into drive A, and GEM comes up without typing anything. It leaves 76 KB free, and drive B for your own disks.

1. Make a copy of your MS-DOS disk, here `gemboot.img`. Look at what is on it with `../makedisk.py list ../gemboot.img`.
2. Delete everything that GEM does not need, to get about 230 KB free. Keep `IO.SYS`, `MSDOS.SYS`, `COMMAND.COM`, `IBM80.COM` and `SETEQUIP.COM`:

   ```bash
   ../makedisk.py delete ../gemboot.img FORMAT.COM CHKDSK.COM DEBUG.COM --in-place
   ```

   with the names from your own list.
3. Write the two files that MS-DOS reads at the start:

   ```bash
   printf 'FILES=20\r\nBUFFERS=10\r\n' > CONFIG.SYS
   printf 'echo off\r\nibm80\r\nsetequip\r\nmouse\r\ngemvdi\r\n' > AUTOEXEC.BAT
   ```
4. Add them and GEM:

   ```bash
   ../makedisk.py add ../gemboot.img GEMVDI.EXE GEM.EXE GEM.RSC DESKTOP.APP DESKTOP.RSC DESKTOP.INF DESKHI.ICN DESKLO.ICN ASSIGN.SYS TD1000H3.SYS IBMLSS10.FNT IBMLSS14.FNT MOUSE.COM CALCLOCK.ACC CONFIG.SYS AUTOEXEC.BAT --replace --in-place
   ```

You can also drag the files in with [Mindset Commander](../tools/README.md#mindset-commander), as long as the disk holds the same ones in the end.

## Step 3: Start It

```bash
cd ..
mindset --bios boot.rom --floppy-a gemboot.img --save-disks
```

`--save-disks` keeps what GEM writes. In the emulator's window, click once to give it the mouse, and press Ctrl+Shift+G to get it back. The desktop is black and white, with 640×200 dots.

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

- **The pointer moves in small jumps.** Our driver looks at the mouse only 18 times a second. For the same reason, very quick double-clicks can get lost.
- **Restart the Mindset** before you run a Mindset program. GEM takes `INT EFh` for itself, and that is how programs reach the [Mindset's own graphics](bios-reference.md).

## If It Does Not Work

| You see | Reason |
| :--- | :--- |
| It hangs before the desktop appears | `ASSIGN.SYS` names a driver that is not on the disk, or `MOUSE` was not started |
| "Drive B: is not responding" | The PC's CGA driver. Use `TD1000H3.SYS` |
| No *Calculator* in the *Desk* menu | Too little memory, or `CALCLOCK.ACC` is missing |
| No pointer that moves | The mouse. The driver finds it in either socket |

**No mouse at all?** Start [`GUARD`](../tools/README.md#guard-for-empty-interrupts) in place of `MOUSE`. The desktop then appears, but there is little to do in it.

## Which Versions Work

| Version | Result |
| :--- | :--- |
| 1.2 for Tandy computers | **Works** |
| 1.2 for the IBM PC (September 1985) | **Works** with the same list of files and `TD1000H3.SYS` from the Tandy edition |
| 1.1, 2 and 3 | Not tried: we have no copies |

## What Has Been Tested

In Mindset_Rust 0.1.3, with the Tandy edition and MS-DOS 2.11:

| | BIOS 1.07 | BIOS 2.10 |
| :--- | :--- | :--- |
| Both kinds of disk from step 2 start | Yes | Yes |
| Menus | Yes | Yes |
| A disk opened with a double-click | Yes | Yes |
| *Quit* | Yes | Yes |
| *Save Desktop*; *Enter DOS Commands* and `EXIT` | Yes | Not tried |
| Calculator | In the menu with 384 KB | Opened, with 512 KB |

A window was dragged, and a small program without graphics was started from the desktop and came back to it. With the IBM edition, the pointer moved on both versions and a menu opened on 1.07; the rest was not tried. GEM's own programs, such as GEM Paint, and its setup and output programs were not tried either. **None of this has run on a real Mindset.**

## See Also

- [Running PC Software](running-pc-software.md): the same steps for other programs
- [Tested PC Programs](tested-programs.md)
- [Mouse driver](../tools/README.md#mouse-driver-for-pc-programs)
