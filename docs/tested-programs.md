# Tested PC Programs

[← Back to README](../README.md)

IBM PC programs that were started on an emulated Mindset, and what happened. For the reasons behind the failures, see the [PC Compatibility Guide](pc-compatibility.md).

**Everything here ran in [Mindset_Rust](https://github.com/thePublicer/Mindset_Rust), not on a real Mindset.** "Works" means that the program started and did the first useful thing named in the table. It does not mean that every function was tried.

---

## The Short Version

| | Programs |
| :--- | ---: |
| Work | 72 |
| Work only with the [game loader](../tools/guides/pc-programs.md#pc-game-loader) | 4 |
| Do not work, or only on one BIOS version | 30 |

**Do not read this as a percentage of all PC software.** Most of the programs come from the hard disk and floppies of Mindset owners, who will have kept what worked. Of the 30 failures, 28 are parts of MS-DOS 3 and 4 or IBM's own BASIC. Games that drive the PC's hardware directly are hardly represented.

What the results show:

- Ordinary business programs and utilities run well, even those from 1988 and 1989.
- The commands of **another DOS version** do not run, just as on a PC. Use the ones that came with your Mindset's DOS.
- **Set 80 columns first.** The Mindset can start in 40, and programs such as WordStar then draw a jumbled screen. Type `MODE 80` or `IBM80`, then `SETEQUIP`.

## How They Were Run

- **BIOS 1.07**: a Mindset M1001 with 256 KB of memory, MS-DOS 2.11 and a hard disk, in 80 columns with `SETEQUIP`. A few directory and archive tools were run in 40 columns only.
- **BIOS 2.10**: a Mindset II with 512 KB, from floppy disks. Only a selection was run, marked in the last column.

## Programs That Work

### Office and Editing

| Program | What was tried | 2.10 |
| :--- | :--- | :---: |
| Lotus 1-2-3 Release 2.01 | Empty sheet, status screen, menus. It has 49 KB free for sheets with 256 KB of memory | ✓ |
| Lotus Access menu (`LOTUS`) | Started 1-2-3 from it | |
| WordStar Professional Release 4 | Opened a new document and typed in it | ✓ |
| WordStar's `WSCHANGE` | First question only | |
| Word count `WC` | Counted an 80 KB file | |
| Editor `VI` (Manx) | Opened a file and typed in it | ✓ |
| ARC's text viewer `BROWSE` | Showed a file | ✓ |

### BASIC and Programming

| Program | What was tried | 2.10 |
| :--- | :--- | :---: |
| GW-BASIC 3.23 | A sum, a circle in `SCREEN 1`, a tune. `STICK(0)` gives 0 | ✓ |
| GW-BASIC 3.22 (MS-DOS 3.30) | A sum | |
| GW-BASIC 2.01 (Mindset's own) | Graphics, sprites, sound, joystick: see the [guide](basic-guide.md) | ✓ |
| Microsoft Linker 3.05 | First question only | |
| `DEBUG` of PC-DOS 1.00 | Showed memory | |

### Games and Pictures

| Program | What was tried | 2.10 |
| :--- | :--- | :---: |
| Rogue | Walked and fought | ✓ |
| Looper (pinball) | The table appears and `Esc` leaves the game. We did not find the key that starts the ball | ✓ |
| Star3D | The moving stars | ✓ |
| Children's memory game: `PICTURE`, `SAME`, `WORDS`, `BELONG` | Showed the menu and the first question of each | `PICTURE`, `SAME` |
| AllMac (MacPaint viewer) | Showed a picture on 1.07 | Main screen only |
| Donkey Kong (1983, as `DK.EXE`) | Started a game on the first level. Not played any further | ✓ |
| Planet X3 (2019, the 360 KB version) | **Only with [`PCGAME`](../tools/guides/pc-programs.md#games-that-run-under-ms-dos)**, else it hangs before the title. In 4 colors with the PC speaker, a mission began and its clock ran. 256 KB of memory are enough | ✓ |
| Prince of Persia (1990) | **Only with [`PCGAME`](../tools/guides/pc-programs.md#games-that-run-under-ms-dos) and 512 KB**: `PCGAME PRINCE CGA`. The story ran, the prince walked in level 1, and `Ctrl`+`Q` went back to DOS. We left out the files for VGA and sound cards, so that it fits on one floppy. [How](../tools/guides/pc-programs.md#prince-of-persia-on-one-floppy) | ✓ |
| Flight Simulator 2.1 and 2.12 (Tandy) | **Only with the [game loader](../tools/guides/pc-programs.md#pc-game-loader)**: reached the runway. Took off in 2.1 | ✓ |

### Disk and File Utilities

| Program | What was tried | 2.10 |
| :--- | :--- | :---: |
| Norton Utilities Advanced Edition 4.50, 16 programs | Information, sorting, finding and listing ran to the end. `NU`, `NDD`, `NI` and `SD` only up to their menus, `DT` through a third of the disk | `NU`, `NDD`, `NI`, `SD`, `SI` |
| Norton Utilities 3.00: `NORTON`, `DIRSORT` | Main menu, usage text | `NORTON` |
| XTree 2.00 | Showed the disk | ✓ |
| Automenu and Automake 4.5 | Showed their menus. Automake stopped with an error in 40 columns | `AUTOMENU` |
| PKZIP and PKUNZIP 1.02 | Packed files and tested the archive | `PKZIP` |
| ARC 5.21, PKUNPAK | Usage text | |
| Ultra-Zap and Ultra-File 4 | Main menus | |
| CopyWrite, February 1985 | Main menu. **Copying was not tried** | |
| `VTREE`, `SDIR`, `D`, `LS`, `ZDIR`, `WHERE` | Listed files or folders | |
| Fastcopy, Dback, Epson's `DU` | Usage text or menu. Copying was not tried | |

### Tests and Information

| Program | What was tried | 2.10 |
| :--- | :--- | :---: |
| Chips and Technologies MIPS 1.20 | Ran to the end: 1.26 times an IBM PC on 1.07, 1.29 on 2.10 | ✓ |
| CORE Disk Performance Test 2.7 | Ran to the end | |
| Joan Riff's Diagnostics 4.4 (`PDIAGS`, `DIAGS`) | Main menu | `PDIAGS` |
| `MAP`, `MEM`, `PC-STAT`, `VSI`, `STATUS`, `VIDMODES`, `CPUID` | Showed their report. They see a PC with a CGA card, and no useful BIOS date | |
| `MEMWALK`, `DRIVTST2`, `SPINTIME` | First screen, or started measuring | |

Norton's `SI` 4.50 calls the machine 2.5 times as fast as an IBM XT. The speeds are the emulator's and only as good as its timing.

## Programs That Do Not Work

| Program | What happens | Why |
| :--- | :--- | :--- |
| MS-DOS 3.30: `ATTRIB`, `CHKDSK`, `DEBUG`, `FIND`, `JOIN`, `SORT`, `XCOPY` | "Incorrect DOS version" | They want a newer DOS, most of them exactly their own |
| MS-DOS 3.20: `ASSIGN`, `CHKDSK`, `FC` | "Incorrect DOS version" | The same |
| PC-DOS 3.00: `BASICA`, `COMP`, `SHARE` | "Incorrect DOS version" | The same |
| MS-DOS 4: `FC` | "Incorrect DOS version" | The same |
| MS-DOS 4: `ATTRIB`, `CHKDSK`, `COMMAND`, `DEBUG`, `EDLIN`, `MEM`, `MODE`, `SORT`, `TREE`, `XCOPY` | **Hang** | `INT 2Fh`: they check the version too, but then call it, and DOS 2.11 has nothing there |
| `KEYB` of MS-DOS 3.30, `KEYBUK` of 3.20 | **Hang** | `KEYBUK`: `INT 2Fh` as well. `KEYB`: probably the same |
| `BASIC` and `BASICA` of PC-DOS 1.00 | **Hang** | Most of IBM's BASIC sits in the PC's own ROM. Use GW-BASIC |
| `LIST` 5 | Garbled text on BIOS 1.07, **fine on 2.10** | It reads the number of columns at `0040:004A` as two bytes, as on a PC. BIOS 1.07 keeps its screen mode in the second one, so `LIST` counts 848 columns instead of 80. 2.10 puts a 0 there. With the [`columns` patch](../tools/guides/bios-and-testing.md#bios), it is fine on 1.07 too |
| `OPTIMIZE` | **Hangs** | It scrambles its own code. The first obstacle is a fault of the emulator, see below. What stops it after that is not known |

`ATTRIB`, `MEM`, `TREE` and `XCOPY` of MS-DOS 4, `JOIN`, `KEYBUK`, `LIST` and `OPTIMIZE` were followed to the place where they fail, with the [hang finder](../tools/guides/pc-programs.md#hang-finder). The other reasons come from reading parts of the code. Of the MS-DOS 4 programs, only `MEM` was tried on 2.10 as well, where it also hung.

**With [`GUARD`](../tools/guides/pc-programs.md#guard-for-empty-interrupts)** loaded first, nothing hangs at `INT 2Fh` any more. The MS-DOS 4 commands say "Incorrect DOS version" (all but `COMMAND` were tried, and `JOIN` too), and `KEYBUK` of 3.20 loads. `ATTRIB`, `MEM` and `XCOPY` did the same on 2.10. The table shows them without it.

**`OPTIMIZE` and the emulator:** the program changes the instruction that comes next. A real processor has fetched that one already and runs the old version. Mindset_Rust 0.1.3 runs the new one, and the program jumps into nowhere. With a trial change to the emulator it got past that point and stopped at a later one. So a real Mindset may do better here.

## GEM

GEM 1.2 (the edition for Tandy computers) hangs when started from its own first disk. The [hang finder](../tools/guides/pc-programs.md#hang-finder) showed two reasons, and **with both repaired it works**, on BIOS 1.07 and 2.10:

1. **No picture driver.** `ASSIGN.SYS` on the first disk names `TD2000H3`, a driver that is not on that disk. GEM does not notice, gets a screen of size 0 and calculates forever. The driver for the Tandy 1000 works, and so does [our own for the Mindset](../tools/guides/pc-programs.md#screen-driver-for-gem), which also uses up to 16 colors or 400 lines.
2. **No mouse driver.** GEM calls `INT 33h`, where MS-DOS 2.11 has nothing. [`mouse.asm`](../tools/guides/pc-programs.md#mouse-driver-for-pc-programs) is a driver for the Mindset's own mouse. Our screen driver needs none.

**[GEM on the Mindset](gem-guide.md)** shows how to make the disk, how to use it, and what was tried.

### Other versions of GEM

| Version | Result |
| :--- | :--- |
| 1.2 for Tandy computers | Works, as above |
| 1.2 for the IBM PC (September 1985) | **Works** with the same list of files and `ASSIGN.SYS`, on 1.07 and 2.10. `TD1000H3.SYS` must come from the Tandy edition. The pointer moved on both, and a menu opened on 1.07. The rest was not tried |
| The same with its own CGA driver, `IBMCHMP3.SYS` | The desktop begins to appear, then says "Drive B: is not responding" |
| 1.1, 2 and 3 | Not tried: we have no copies |

`IBMCHMP3.SYS` comes set up for a serial mouse and uses the serial port at `3F8h`. A PC's first serial port has interrupt `0Ch`, which the Mindset's disk drive also needs, so that is probably the reason. GEM's setup program can choose another mouse, "Microsoft Buss Mouse (Uses MOUSE.COM)", which may help. We did not try it.

The first disk of the IBM edition also hangs as it comes. Its `ASSIGN.SYS` names `IBMCHMP3`, which is on the second disk.

All this was in the emulator. Neither GEM nor the driver has run on a real Mindset. GEM also takes `INT EFh` away from the Mindset's own graphics, so expect trouble with Mindset programs until you restart.

## How Well the Checker Did

These programs were also a test for [`pccheck.py`](../tools/guides/pc-programs.md#pc-program-checker). Its rules were written with them in view, so it was also tried on programs that it had not seen: AutoCAD 2.62, GEM 1.2, ImageDisk, Civilization, Donkey Kong, tests for later PCs and drivers for a graphics card.

| | Programs above | Other programs |
| :--- | ---: | ---: |
| Failing programs it warns about ("does not run" or "may not run") | 27 of 30 | 14 of 22 |
| Failing programs where it cannot tell | 0 | 6 |
| Working programs it wrongly warns about | 1 of 71 | 3 of 46 |
| Working programs where it cannot tell | 1 | 11 |

- **It cannot tell** when a program is packed in a way that it cannot undo.
- **It misses** `LIST`, `ATTRIB` and `JOIN` of MS-DOS 3.30, GEM's `GEMVDI`, and a driver for *Doom* over a serial cable.
- **False alarms:** CopyWrite drives the floppy controller, so its copying may well fail. `CHKCPU` and the network driver `PDIPX` call `INT 2Fh`, and ran anyway. A small test program mentions a DOS version.

The three games that were added last, Donkey Kong, Planet X3 and Prince of Persia, are not counted under "Programs above". It finds nothing against Donkey Kong, cannot see into Planet X3, which is packed, and says that Prince of Persia probably does not run. Without `PCGAME` that is right.

GEM counts as failing in this table, because it was made before GEM was repaired.

"Working" is generous for the other programs: many only got as far as asking for a missing file, driver or graphics card. 35 more were left out, because they are parts of something bigger or we could not judge them. The demo *Area 5150* is most of these.

AutoCAD 2.62 starts with 512 KB, but we did not have all its files.

---

## See Also

- [Software Catalog](software-catalog.md)
- [PC Compatibility Guide](pc-compatibility.md)
- [PC program checker and game loader](../tools/guides/pc-programs.md#pc-program-checker)
