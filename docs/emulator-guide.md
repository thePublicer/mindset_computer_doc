# Emulator Guide

[← Back to README](../README.md)

Three programs can stand in for a Mindset: **Mindset_Rust**, the **MiSTer core** and **MAME**. This page compares them: what each can run, how to set it up, and what is wrong with it.

| You want to | Use |
| :--- | :--- |
| Run Mindset programs on a normal computer | **Mindset_Rust** |
| Try something without installing anything | **Mindset_Rust** [in the browser](#in-the-browser) |
| Be guided step by step | **Mindset_Rust**, with [First Steps](first-steps.md) |
| Write your own programs | **Mindset_Rust**. It starts cartridges, and it works with the [debugger](../tools/guides/programming.md#debugger) |
| Run a Mindset II | **Mindset_Rust** |
| Use real hardware with a real TV | The **MiSTer core**, one day. Nobody has built it for a real MiSTer yet |
| Look inside the FPGA core, with traces | The **MiSTer core's simulator** |
| Run MS-DOS, or have a second opinion | **MAME**. It was written by somebody else, straight from the hardware |

The MiSTer core started from MAME's description of the machine, and Mindset_Rust started from the MiSTer core. So if all three agree, that is **not** proof that a real Mindset does the same.

---

## What Each Can Run

| | Mindset_Rust | MiSTer core | MAME 0.289 |
| :--- | :--- | :--- | :--- |
| **Mindset (M1001), BIOS 1.07** | Yes | Yes | Yes |
| **Mindset II, BIOS 2.10** | Yes | Yes | No |
| **Memory** | 256, 384 or 512 KB | 256 or 512 KB | 256 KB |
| **Floppy drives** | 2 | 2 | 2 |
| **Disk images** | `.img`, `.dsk`, `.imd` | `.img`, `.dsk`. The simulator also reads `.imd` | `.img`, `.imd`, `.dsk`, `.td0`, `.mfm` and more |
| **Changes to a disk are kept** | `.img` and `.dsk`, if you ask for it | `.img` and `.dsk` | Not tried |
| **Cartridges** | 2, up to 128 KB each | 2, up to 128 KB each | No |
| **RAM cartridges** | Yes | Yes | No |
| **Hard disk** | Yes | Yes | No |
| **Serial port** | Yes, over the network | Yes. Over the network in the simulator | Yes |
| **Printer** | Yes, pages become pictures | No | Not tried |
| **Stereo sound module** | Yes | Yes | Yes |
| **Mouse and joystick** | Yes | Yes | Yes |
| **External picture (genlock)** | Yes, a picture or a video | No | No |
| **Composite colors of a TV** | Yes | In the simulator | No |
| **Saved settings and clock** | Yes, in a file | In the simulator. On the MiSTer not yet | No |
| **Runs on** | macOS, Windows, Linux | MiSTer (DE10-Nano). The simulator: macOS, Linux, Windows | Everything that MAME runs on |

This table comes from the documents and source code of the three projects. We did not try every line ([see below](#what-has-been-tested)).

---

## What You Need First

### The ROMs

No emulator comes with the Mindset's ROMs, and we cannot give them to you. All three need the same five files for BIOS 1.07:

```
1.7_lo.u60   1.7_hi.u59   253002-001.u17   253006-001.u16   kbd_v3.0.bin
```

**MAME** wants the five files. **Mindset_Rust** and the **MiSTer core** want them joined into one `boot.rom`. The [BIOS Workshop](https://thepublicer.github.io/mindset_computer_doc/tools/biosworkshop.html) does that in your browser and checks the parts; for BIOS 1.07, so does [`bootrom.py`](../tools/README.md). For the Mindset II, there is also a short Python program on the [MiSTer core's ROM page](https://github.com/thePublicer/Mindset_MiSTer/blob/master/docs/ROM_AND_STORAGE.md#rom-setup-bootrom). The [ROM page](resources-and-preservation.md#firmware-rom-set--bootrom-assembly) has the sizes and checksums.

A `boot.rom` of 38 KB is a Mindset, one of 70 KB is a Mindset II. The emulators choose the machine by the size.

### A disk

Use the Mindset's own MS-DOS. Some disks from an IBM PC start too, such as PC-DOS 1.00, but they do not know the Mindset's extras. The [resources page](resources-and-preservation.md) lists where old disks are kept.

How to copy your own disks: [Floppy Preservation Guide](floppy-preservation.md).

**Work with copies.** [`makedisk.py`](../tools/README.md) lists a disk image, puts files on it, and changes `.imd` to `.img`. [Mindset Commander](../tools/guides/disks-and-cable.md#mindset-commander) does the same in a window.

---

## Mindset_Rust

### Set it up

1. Download the package for your system from the [releases page](https://github.com/thePublicer/Mindset_Rust/releases), or build it yourself with [Rust](https://www.rust-lang.org/):

   ```bash
   git clone https://github.com/thePublicer/Mindset_Rust
   cd Mindset_Rust
   cargo build --release
   ```

   **Use the newest version, 0.1.9.** It can [print](peripherals-and-storage.md#printer-module-any-slot-id-0x70). Versions before 0.1.8 [lose keys](peripherals-and-storage.md#mouse--joystick-interfaces) that you type while the mouse moves. Versions before 0.1.7 leave out every second line in the [640×400 mode with 4 colors](graphics-vdp-gcp.md#640400-with-4-colors-on-the-mindset-ii) of the Mindset II. With `--composite`, its TV colors have the hues of a real Mindset, as seen in a recording of the game Vyper; dark colors are still too light. Versions before 0.1.6 have other hues. Versions before 0.1.5 cannot write down music as MIDI. Versions before 0.1.4 lose slow mouse movement and have a less smooth picture and sound. Versions before 0.1.3 also lack several repairs: ports of the IBM PC that are read through `NMI`, disks with unusual sectors, and the four faults that the [accuracy test](accuracy-test.md#results-so-far) found.

2. Start it. It asks for the `boot.rom` and remembers it. The packages are not signed, so macOS and Windows warn you the first time.
3. Choose a disk in the menu. On Linux, click the right mouse button for the menu.

Or do it all from the command line:

```bash
./target/release/mindset --bios boot.rom --floppy-a dos.img --scale 2
```

| To add | Option |
| :--- | :--- |
| A cartridge | `--cart1 game.bin` |
| A hard disk (BIOS 1.07 also needs the hard disk cartridge) | `--hd c.hdv` |
| The stereo module | `--stereo` |
| A serial port on network port 2323 | `--rs232 tcp:2323` |
| A printer whose pages become pictures (from version 0.1.9) | `--printer pages` |
| What was sent to the printer, for the [Print Viewer](https://thepublicer.github.io/mindset_computer_doc/tools/printviewer.html) ([guide](printing-guide.md)) | `--printer work.prn` |
| Settings and clock that last | `--nvram mindset.nvram` |
| Changes to a disk image that last | `--save-disks` |
| The sound as a recording, or its [notes](../tools/guides/sound.md#record-what-the-mindset-plays) (from version 0.1.5) | `--wav sound.wav`, `--midi tune.mid` |

Without `--save-disks`, what a program writes to a disk is gone when you leave. Changes to an `.imd` are always lost, so change it to `.img` first.

### In the browser

**[Open the Mindset Emulator](https://thepublicer.github.io/mindset_computer_doc/tools/emulator.html).** This is Mindset_Rust as a web page. Nothing is installed, and your files do not leave your computer. The page also works offline, from your copy of [`emulator.html`](../tools/emulator.html).

1. Click **Choose ROM** and pick your `boot.rom`, or all five ROM files at once. The browser remembers it.
2. Open a disk, a cartridge or a `.COM` program, or drop its file on the page.
3. Click the screen and type. **Use mouse** gives your mouse to the Mindset, `Esc` or `Ctrl`+`Shift`+`G` gives it back.

| It can | It cannot |
| :--- | :--- |
| BIOS 1.07 and 2.10, 256, 384 or 512 KB | The SASI hard disk |
| Two floppies (`.img`, `.dsk`, `.imd`) and two cartridges | Serial port, printer |
| A CompactFlash card as a hard disk, up to 256 MB | |
| Sound, also the stereo module, and its notes as a MIDI file | External picture (genlock), composite colors |
| Mouse, game controllers, the arrow keys as a joystick, buttons to touch on a phone | Go on while the page is in the background |

**Try it** in the other [browser tools](https://thepublicer.github.io/mindset_computer_doc/tools/start.html) brings your picture, sprite, level, font, sound or cartridge here with one click. If the emulator is open already, the Mindset restarts with the new program. A changed BIOS from the BIOS Workshop or the Logo Editor is only borrowed: your own ROM and settings come back when you reload the page.

A **disk** from the Disk Builder goes into drive A if it starts by itself. Otherwise it goes into drive B, and you need your own MS-DOS disk in drive A. When MS-DOS waits for a command, type `B:`, and then the program's name. A program from an earlier **Try it** is taken out of cartridge slot 1.

A `.COM` program is put on a cartridge in slot 1. It starts after the logo, without MS-DOS, like one from [`makecart.py`](../tools/guides/cartridges.md). If the program needs MS-DOS, for example to open files, the page says so. Then put it on a disk with the [Disk Builder](https://thepublicer.github.io/mindset_computer_doc/tools/diskbuilder.html).

A **CompactFlash card** is a hard disk for [XTIDE Universal BIOS](https://github.com/thePublicer/XTIDE_Mindset). No real Mindset has such a card yet. You need your own MS-DOS disk, and the cartridge `xub_mindset.bin` from its [release page](https://github.com/thePublicer/XTIDE_Mindset/releases):

1. Open the cartridge in **Cartridge 1** and your MS-DOS disk in **Drive A**.
2. Choose a size next to **Blank card** and click **Make**. The Mindset restarts.
3. Press `A` while the cartridge looks for drives, so that it starts from the disk.
4. Type `A:`, then `SYS C:`, then `COPY COMMAND.COM C:`.
5. Click **Save** next to **Card**. Next time, open that file there: the Mindset starts from it without the disk.

**Changes to a disk or a card are lost when you close the page.** Click **Save** next to it to get it as an `.img` file. Some keys, such as `F5` or `F11`, may belong to your browser. **Type a line** helps where a keyboard is missing.

**Record notes** writes down what the sound chip plays, in any program. Click it again to save the notes as a `.mid` file. [What you get](../tools/guides/sound.md#record-what-the-mindset-plays). *Restart* saves the notes so far, and the recording begins again.

**Why did it stop?** is for a program that no longer answers. It says whether the program hangs or only waits for a key, where it is, and what it asked for last. [What the answers mean](../tools/guides/pc-programs.md#hang-finder-in-the-browser).

To build the page yourself, run `web/build.py` in the source code of Mindset_Rust.

### Known faults

- **The speed of the graphics chip is a guess**, fitted to one video of a real Mindset.
- The hard disk answers at once. A real one is much slower.
- A RAM cartridge in slot 2 has only 32 KB, but the RAM disk of MS-DOS expects 128 KB. Do not put more than 32 KB on it.
- The start-up time of the floppy motor and the pitch of the beeper are usual values, not measured ones.
- Registers of the display are read once for each line. A program that changes them in the middle of a line looks different.
- The window has only been tried thoroughly on macOS.

The project's own list is longer: [ACCURACY.md](https://github.com/thePublicer/Mindset_Rust/blob/main/docs/ACCURACY.md) and [todo.md](https://github.com/thePublicer/Mindset_Rust/blob/main/docs/todo.md).

---

## MiSTer Core

This is a description of the Mindset's chips for an FPGA. You can use it in two ways.

### On a MiSTer

> **Nobody has done this yet.** There is no finished `.rbf` file to download, and the core has never run on a real MiSTer. It may not fit, may be too slow, or may not start.

If you want to be the first:

1. Open `Mindset.qpf` in Intel Quartus Prime 17.0.2 and compile it. The result is `output_files/Mindset.rbf`. Copy it to your MiSTer.
2. Put the ROM file at `/media/fat/games/Mindset/boot.rom`.
3. Choose disks, cartridges and modules in the MiSTer's menu. The modules are off at first.

Please tell the [project](https://github.com/thePublicer/Mindset_MiSTer/issues) how it went.

### In its simulator

The simulator runs the same description on your computer. It needs [Verilator](https://www.veripool.org/verilator/), and SDL2 for the window. The project has [setup scripts](https://github.com/thePublicer/Mindset_MiSTer/blob/master/docs/SIMULATOR.md) for macOS and Windows.

```bash
git clone https://github.com/thePublicer/Mindset_MiSTer
cd Mindset_MiSTer
make -C sim sim TRACE=0
./sim/build/Vmindset_top --gui --scale 2 --bios boot.rom --floppy-a dos.img --nvram mindset.nvram
```

It needs a fast computer. Without a window and without sound, it ran at about 1/23 of the real speed on our Mac, while other programs were busy too. The project says that the window version can be played in real time, but we did not get to try that.

### Known faults

- Never tried on a real MiSTer.
- On the MiSTer, saved settings and RAM cartridges do not last after you switch it off.
- **The graphics chip is several times too fast**, if the guess in Mindset_Rust is right. Games that wait for the chip may run too fast.
- The processor's speed is only roughly right. According to the notes of Mindset_Rust, music in Vyper that is timed by the processor played 13% too fast.
- No external picture (genlock), and no 384 KB of memory.
- Floppy and hard disks need almost no time. The floppy does not turn: ten turns take 2,000 ms on a real drive, and 15 ms here.

---

## MAME

### Set it up

1. Install MAME from [mamedev.org](https://www.mamedev.org/) or your system's package manager.
2. Put the five ROM files in a folder named `mindset` inside MAME's `roms` folder. Check them with `mame -verifyroms mindset`.
3. Start it:

   ```bash
   mame mindset -flop1 dos.img
   ```

4. **The setup screen appears every time**, with a red "Power Fail", because MAME does not keep the settings. Press `Alt`+`F12`. This is the Mindset's `Alt`+`Reset`. Then it starts from the disk.

| To add | Option |
| :--- | :--- |
| A second disk | `-flop2 b.img` |
| The stereo module | `-m0 stereo` |
| A serial port | `-m1 rs232` |

`mame -listslots mindset` shows what can be connected to the serial port.

### Known faults

MAME itself says that the graphics are imperfect. We looked at version 0.289.

- **No cartridges**, no hard disk, no Mindset II.
- **Pictures drawn by the graphics chip can be wrong.** For 105 of the 256 combinations of source and destination position, the picture is damaged if it is wider than one word. [The reason](accuracy-test.md#mame-0289).
- Collisions, the interrupt after drawing, and copying from right to left are not there.
- The display interrupt always comes at the last line, whatever line the program asks for.
- The graphics chip needs almost no time.
- A few instructions behave like those of the 8086. The program can crash if it uses an opcode that the 80186 does not know.
- The clock starts at 01/01/01 each time.

The first list in the [source code](https://github.com/mamedev/mame/blob/mame0289/src/mame/misc/mindset.cpp) says what else is missing.

---

## Keys That Your Keyboard Does Not Have

| On the Mindset | Mindset_Rust | MiSTer simulator | MAME |
| :--- | :--- | :--- | :--- |
| `Alt`+`Reset` (start again) | `Alt`+`F12` | `Alt`+`F12` or `Ctrl`+`Shift`+`A` | Left `Alt`+`F12` |
| `Alt`+`Sys Config` (settings) | `Alt`+`F11` | `F11` | Left `Alt`+`F11` |
| Switch off and on | `Ctrl`+`Shift`+`R` | `Ctrl`+`Shift`+`R` | Leave MAME and start it again |
| Let go of the mouse | `Ctrl`+`Shift`+`G` | Right `Ctrl` | – |

Hold `Alt` first, then press the other key. If macOS or Windows takes `F11` or `F12` for itself, hold `Fn` as well, or use the menu. In the MiSTer simulator, `Ctrl`+`Shift`+`B` also opens the settings.

---

## How Exact Are They?

The [accuracy test](accuracy-test.md) asks each of them the same 95 questions:

| | Passed | Failed |
| :--- | ---: | ---: |
| Mindset_Rust, built from the source, December 2026 | 95 | 0 |
| MiSTer core, in its simulator | 95 | 0 |
| MAME 0.289 | 80 | 15 |

A perfect score does not mean a perfect Mindset. The two that pass everything were repaired with the help of this test. They still disagree about speed:

| | Mindset_Rust | MiSTer core | MAME |
| :--- | ---: | ---: | ---: |
| Drawing a box of 160 × 100 dots, µs | 8,900–9,500 | 1,534 | 260 |
| 100 `NOP`s, clocks | 296–320 | about 500 | 200 |
| Ten turns of a floppy disk, ms | 2,000 | 15 | 2,000 |

Nobody has measured a real Mindset with it. If you own one, [please do](real-mindset-testing.md).

**For your own programs:** test in Mindset_Rust on both BIOS versions, and never rely on how long something takes. The [Developer Workflow](developer-workflow.md#2-try-it-in-the-emulator) lists mistakes that no emulator shows.

---

## When Something Does Not Work

The [Troubleshooting](troubleshooting.md) page has more.

| You see | Try |
| :--- | :--- |
| "Power Fail" and a settings screen | Normal without saved settings. `Alt`+`Reset` goes on. In Mindset_Rust and the simulator, `--nvram` keeps the settings |
| The rotating MINDSET logo, and nothing else | It found nothing to start. Is the disk in drive A, and is it a Mindset disk? |
| A program no longer answers | In the browser, click [**Why did it stop?**](#in-the-browser) |
| A PC program stops or shows garbage | Many do on a real Mindset too. See the [PC Compatibility Guide](pc-compatibility.md) and [Tested PC Programs](tested-programs.md) |
| "Missing ROM" or "not found" | Check names and checksums, see [above](#the-roms) |
| Files you wrote are gone | See [Mindset_Rust](#mindset_rust) and `--save-disks` |

---

## What Has Been Tested

| How | What |
| :--- | :--- |
| **Mindset_Rust** | BIOS 1.07 and 2.10, disks, cartridges, serial port, stereo sound and scripted keys, all on macOS without a window. The menus, Windows and Linux come from its documents |
| **Mindset_Rust in the browser** | In Chromium on a Mac: both BIOS versions, MS-DOS with a file written and the disk saved, cartridges, keys, mouse, arrow keys as a joystick, sound, and the five ROM files. After 1800 pictures it had run exactly as many instructions as the normal program. **Try it** was used from the six tools that make programs, on BIOS 1.07, with a running emulator too. The test browser opens no second tab from a button, so the switch between two tabs was done by hand. From the Disk Builder: a disk with one program, started from MS-DOS, and the test disk, which starts by itself. The phone layout was only looked at. Game controllers, full screen, other browsers and real phones were not tried |
| **MiSTer core** | Its simulator on macOS without a window, with cartridges and a disk, on both BIOS versions. Not on a MiSTer. Hard disk, serial port and window come from its documents |
| **MAME 0.289** | On macOS without a window: BIOS 1.07 with MS-DOS, the accuracy test, both modules at start-up, and that the settings are not kept. Mouse, joystick, serial connections and other disk formats come from its own lists |
| **Not tested** | A comparison with a real Mindset |

## See Also

- [Troubleshooting](troubleshooting.md)
- [Accuracy Test](accuracy-test.md)
- [Resources, ROMs & Preservation](resources-and-preservation.md)
- [Developer Workflow](developer-workflow.md)
- [Mindset II](mindset-ii.md)
