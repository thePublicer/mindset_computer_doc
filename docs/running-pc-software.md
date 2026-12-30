# Running PC Software

[← Back to README](../README.md)

How to get an IBM PC program to run on a Mindset, step by step. Most programs of the 1980s need nothing more than the start-up disk from step 1. The reasons behind each step are in the [PC Compatibility Guide](pc-compatibility.md).

The commands were tried with the [Mindset_Rust](emulator-guide.md) emulator. For a real Mindset, write the finished images [back to floppies](floppy-preservation.md). Nothing here has been tried on one yet.

---

## What You Need

| | Where from |
| :--- | :--- |
| A disk that starts MS-DOS 2.11 | Your Mindset's own |
| `IBM80.COM` and `SETEQUIP.COM` | Mindset's `UTILS` disk |
| The [tools](../tools/README.md) of this project, with Python 3 | Here |
| `yasm` or `nasm`, to build two small helpers | [yasm](https://yasm.tortall.net/), [nasm](https://www.nasm.us/) |
| An emulator and your `boot.rom` | [Emulator Guide](emulator-guide.md) |

## Step 1: Make a Start-Up Disk for PC Programs

You do this once. The disk puts the Mindset into the state that PC programs expect:

| Helper | What it does | Without it |
| :--- | :--- | :--- |
| `IBM80` | Switches to the PC's text screen with 80 columns | Jumbled screens in 40 columns |
| `SETEQUIP` | Tells programs about the 80 columns | "I need an 80x25 display" |
| [`GUARD`](../tools/guides/pc-programs.md#guard-for-empty-interrupts) | Answers calls that MS-DOS 2.11 leaves empty | Some programs hang |
| [`MOUSE`](../tools/guides/pc-programs.md#mouse-driver-for-pc-programs) | Makes the Mindset's mouse a PC mouse | No mouse in PC programs |

Build the two helpers in the `tools` folder:

```bash
yasm -f bin examples/guard.asm -o guard.com
yasm -f bin examples/mouse.asm -o mouse.com
```

Write a text file `autoexec.bat`. MS-DOS runs it at each start:

```
echo off
ibm80
setequip
guard
mouse
b:
```

Then put everything on a **copy** of your MS-DOS disk:

```bash
./makedisk.py add dos.imd autoexec.bat ibm80.com setequip.com guard.com mouse.com --replace -o pcstart.img
```

- `--replace` swaps an `AUTOEXEC.BAT` that is there already. Look first whether yours does something you need.
- **Does not fit?** Delete something from the copy: `./makedisk.py delete copy.img OLD.COM --in-place`.
- **No mouse?** Leave out `mouse`. `GUARD` then tells programs that there is none.
- **Short of memory?** `MOUSE` takes 2.4 KB and `GUARD` about 300 bytes.

## Step 2: Check the Program

Open it in the [PC Program Checker](https://thepublicer.github.io/mindset_computer_doc/tools/pcchecker.html) in your web browser, or use the command line:

```bash
./pccheck.py GAME.EXE
```

[`pccheck.py`](../tools/guides/pc-programs.md#pc-program-checker) reads the program without running it. It is a hint, not a verdict: it missed some programs that fail and warned about a few that work. Look into the [list of tested programs](tested-programs.md) as well.

| It says | Go on with |
| :--- | :--- |
| nothing found, runs with limits, cannot tell | Step 3 |
| starts from its own disk and needs help | The [PC game loader](https://thepublicer.github.io/mindset_computer_doc/tools/gameloader.html) in your browser, or [`gameloader.py`](../tools/guides/pc-programs.md#pc-game-loader). Such games do not use MS-DOS, so skip the rest |
| probably does not run | If it is a game that takes over interrupts, try [`PCGAME`](../tools/guides/pc-programs.md#games-that-run-under-ms-dos). Else look at the reason it gives. An older version of the same program may do |

## Step 3: Start It

```bash
./makedisk.py create program.img GAME.EXE GAME.DAT
mindset --bios boot.rom --floppy-a pcstart.img --floppy-b program.img
```

Use the original disk image if you have it. If the program asks which display you have, choose **Color/Graphics Adapter**, never monochrome or EGA.

## Step 4: If It Does Not Work

| You see | Try |
| :--- | :--- |
| "I need an 80x25 display", or 40 columns | `IBM80`, then `SETEQUIP` |
| `Incorrect DOS version` | It belongs to another DOS. Use the command from your own MS-DOS disk |
| Garbled text, on the first Mindset only | BIOS 1.07 gives some programs a [wrong number of columns](pc-compatibility.md#processor-and-memory). The [`columns` patch](../tools/guides/bios-and-testing.md#bios) repairs it. 2.10 does not need it |
| "Program too big to fit in memory" | More memory. Leave out `MOUSE` |
| Text that is hard to read | An option for black and white |
| Keys go wrong when the mouse or joystick moves | Unplug it, or the [`joystick` patch](../tools/guides/bios-and-testing.md#bios) for the BIOS |
| It ignores the joystick | Keyboard. The PC's joystick port does not exist here |
| It runs too fast | [Nothing so far](pc-compatibility.md#graphics) |
| **It hangs** | Step 5 |

## Step 5: Find Out Why It Hangs

```bash
./hangfind.py GAME.EXE --bios boot.rom --dos dos.imd
```

[`hangfind.py`](../tools/guides/pc-programs.md#hang-finder) runs the program in the emulator and shows where it is stuck. Give it your plain MS-DOS disk, not the one from step 1, to see the call that `GUARD` would hide.

| It shows | It means |
| :--- | :--- |
| `INT 29h`, `2Ah`, `2Fh` or `33h` as the last thing | `GUARD` or `MOUSE` should help |
| Another `INT` as the last thing | A driver is missing that the program needs |
| It waits for a key | It does not hang. Look at the picture with `--screenshot` |
| It reads the same port again and again | It waits for a chip that a Mindset does not have |
| A loop that looks at memory only | Often a missing file or driver that the program did not notice, as in the example below |

## An Example: GEM

GEM 1.2 needed nearly all of this. (Only want to use it? [GEM on the Mindset](gem-guide.md) has the steps.) The example is the edition for Tandy computers. [The one for the IBM PC](tested-programs.md#other-versions-of-gem) works in the same way.

1. **The first start hangs.** `hangfind.py GEMVDI --disk disk01.img` shows a small loop:

   ```
   0998:B4E4  mov ax,[bp+6]
   0998:B4E7  cmp ax,1
   0998:B4EA  jz 0xb4f5
   0998:B4EC  sar word [bp+6],1

   At 0998:B4E7, cmp ax,1 finds 0h in ax every time.
   ```

   It halves a number until 1 is left, but the number is 0. The code before shows where the number comes from: the size of the screen. GEM thinks the screen has no size.
2. **Why?** GEM asks a picture driver for the size. `ASSIGN.SYS`, a text file, names the driver `TD2000H3`, and that file is not on the disk.
3. **The repair:** a disk with the driver for the Tandy 1000, whose screen works like a PC's, and an `ASSIGN.SYS` that names it. The list of files is short: see [GEM on the Mindset](gem-guide.md).
4. **The next start hangs as well**, somewhere else:

   ```
   1B09:3C3A  int 0x33  ; INT 33h, AH=00h
   ```

   That is the call for the mouse. With `MOUSE` from step 1 the desktop appears and can be used. With `GUARD` alone it appears too, without a mouse.

## What Will Not Work

No helper changes these:

- programs for a **286 or 386**, for Windows, or for EGA, VGA and Hercules cards
- programs for a **newer DOS** that insist on it
- games that take over the hardware interrupts `0Ah` to `0Fh`, unless the [game loader](../tools/guides/pc-programs.md#pc-game-loader) knows a way
- tricks with the CGA's screen controller, such as 16 colors in 160×100

## What Has Been Tested

In Mindset_Rust 0.1.3, on BIOS 1.07 and 2.10: the start-up disk from step 1, made from a Mindset MS-DOS 2.11 disk, starts and loads all four helpers. GEM ran on both with `MOUSE`, and on 1.07 with `GUARD` alone. The advice in step 4 comes from the [tested programs](tested-programs.md) and the [compatibility guide](pc-compatibility.md#what-has-been-tested).

## See Also

- [PC Compatibility Guide](pc-compatibility.md): what is different, and why
- [Tested PC Programs](tested-programs.md)
- [Troubleshooting](troubleshooting.md)
- [Floppy Preservation Guide](floppy-preservation.md): images from and to real floppies
