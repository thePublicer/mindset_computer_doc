# BIOS and Testing

[← All tools](../README.md)

BIOS patches, the logo, saved settings, a test disk, and tests for emulators and real machines. Run the commands in the `tools` folder.

## BIOS

```bash
./biospatch.py list boot.rom
./biospatch.py apply boot.rom joystick ports bootmenu -o fixed.rom
./biospatch.py split fixed.rom -d eproms            # low and high EPROM files
./biospatch.py checksum edited.rom -o good.rom      # after your own changes
```

You need your own ROM dump, version 1.07 (M1001) or 2.10 (Mindset II). Choose any of these patches:

- **`joystick`**: when a PC program takes over the keyboard interrupt, the BIOS passes it joystick and mouse movement as if they were key presses, and misses them itself. The patch sends them to the BIOS and leaves only keys for the program. A program that takes over `INT 09h` on purpose to read those packets would no longer see them.
- **`ports`**: fixes [two flaws](../../docs/bios-reference.md#emulated-ibm-pc-ports) in how the BIOS imitates PC ports. A program whose timer or keyboard handler uses a port can no longer hang the machine or make the ports stop working, and changing the video mode through a port no longer hangs version 2.10. Flight Simulator still needs the [game loader](pc-programs.md#pc-game-loader), because it has other problems too.
- **`bootmenu`**: adds a boot menu, like SeaBIOS has.
- **`cartstart`** (2.10 only): lets cartridges that begin with `RB` or `XB` [start early](../../docs/bios-walkthrough.md#what-changed-in-210), as 2.10 intends. Without it they hang the machine. Other cartridges start as before.
- **`columns`** (1.07 only): PC programs that read the number of columns as two bytes get 80 instead of 848, so `LIST` no longer draws garbled text. BIOS 1.07 keeps its own screen mode in the [second byte](../../docs/memory-and-ports.md#bios-data-at-0040h). The patch moves it to `0040:006A`. A Mindset program that reads the mode from there directly would get 0. It should ask with `INT EFh`, `AH=01h`.

### BIOS Workshop in the browser

[**Open the BIOS Workshop**](https://thepublicer.github.io/mindset_computer_doc/tools/biosworkshop.html) for the same without Python. Your ROM stays on your computer, and the page contains none.

1. Open your `boot.rom`, or all files read from single chips together. Their order does not matter. The two BIOS chips alone will do as well.
2. Read what it says about the file: version, checksum, and whether anything is damaged.
3. Tick the changes you want. Untick one to take it out again.
4. Click `Try it` to start the new BIOS in the [browser emulator](../../docs/emulator-guide.md#in-the-browser). It is not kept there: reload that page to get your own ROM back.
5. Save it as a `boot.rom`, or as files for the chips. In the ZIP file, `bios_lo.bin` holds the even bytes and `bios_hi.bin` the odd ones.

If the version is unknown, there are no changes to choose. If the checksum is wrong too and you did not edit the file, read the chips again. Saving repairs the checksum, but not the damage.

### The boot menu

```
Press Esc for boot menu
Start from:
1 Cartridge 1
2 Cartridge 2
3 Floppy disk
4 Hard disk
```

After the self-test you have three seconds to press `Esc`. Any other key skips the wait. The menu then stays until you press a number, or `Esc` for the usual order.

- A cartridge is only listed if it can start by itself. `4 Hard disk` exists on version 2.10 and only with a drive. On 1.07 a hard disk starts through its own cartridge, so choose that slot.
- If your choice does not start, the others are tried, cartridges first. Only `3` on version 2.10 goes on to the hard disk before them. After a failed `4` the menu waits for another number.
- With a hard disk, 2.10 first shows its own `Press any key to continue...` for a few seconds. Wait for the menu's line before you press `Esc`.
- The choice counts once. [`nvram.py`](#saved-settings) changes the order for good.

### The turning logo

```bash
./logo.py extract boot.rom -o logo.gif              # the logo turning
./logo.py extract boot.rom -o logo.obj              # a 3D model
./logo.py make "HELLO" -o hello.gif                 # preview your own
./logo.py replace boot.rom "HELLO" -o hello.rom     # a BIOS that shows it
```

The logo is not stored as a picture. The BIOS holds a small 3D model of each letter and works out 36 views when there is nothing to start from. That is why it stands still for a few seconds first.

- **Your own text** can have 7 characters: A–Z, 0–9 and `! - . +`. Letters with many edges, such as B, R and S, take more room; if seven of them do not fit, you get a message. `--front`, `--top`, `--sides`, `--bottom` and `--back` set the colors, for example `--front ff8000`.
- **Your own shapes**: extract to `.json`, change the numbers, and give that file to `make` or `replace`. Each letter has a position and a list of four-cornered faces. Faces are drawn in the order listed, so put the front ones last.
- The other BIOS functions stay as they are and the checksum is repaired. You can apply the patches before or after the logo.
- To see it, start the new ROM without a disk or cartridge. `biospatch.py split` makes the two EPROM files for a real machine.

The original logo belongs to its owners, like the rest of the ROM. The letters for your own text are drawn by the tool.

### Logo Editor in the browser

[**Open the Logo Editor**](https://thepublicer.github.io/mindset_computer_doc/tools/logoeditor.html), type a word and watch it turn. You need no ROM for that. Click a color to change it; the Mindset has 512, so you get the nearest one.

- Save the turning word as a GIF, as a 3D model (`.obj`), or as `.json` to change it later. `logo.py` reads the same `.json`.
- To put it into a BIOS, open your own `boot.rom`. Then `Try it` starts it in the browser emulator, and `Save boot.rom` saves a copy with your logo. Take disks and cartridges out of the emulator, or it starts from them.
- `Show the logo in it` shows the logo of the ROM you opened, so you can save that too.

## Saved settings

```bash
./nvram.py show my.nvram
./nvram.py create my.nvram --display monitor        # a new file for an emulator
./nvram.py set my.nvram --position 7,7 --beeper on --in-place
./nvram.py set my.nvram --boot disk,cart1,cart2 -o new.nvram
```

These are the settings of the System Configuration screen, in the 32-byte file of `mindset --nvram my.nvram`. Close the emulator before changing its file, because it writes the file when it ends. Files for cartridge memory are something else.

For a real Mindset, make a program and copy it to a disk:

```bash
./nvram.py com settings.com                         # only shows the settings
./nvram.py com setnvram.com --position 7,7
```

- It prints the old settings first, as four digits such as `346D`. **Write them down.** `./nvram.py show 346D` explains them, and `./nvram.py com undo.com --raw 346D` makes a program that puts them back.
- The screen position and beeper change at once, the display and boot order after `Alt+Reset`.
- `--boot` may leave out a cartridge, which then never starts. The BIOS screen cannot do that.
- If the picture ends up out of sight, press `Alt+Sys Config` and use the arrow keys under *Adjust Screen Position*.

The program is [`examples/setnvram.asm`](../examples/setnvram.asm). Assembled as it is, it only prints the settings.

## Test disk

```bash
./testdisk.py test.img
```

One 360 KB floppy image for owners of a real Mindset, also [ready to download](https://github.com/thePublicer/mindset_computer_doc/releases/download/test-disk-9/test.img). It starts by itself from drive A, without MS-DOS. `TEST` on it shows a menu, runs the hardware tester, the accuracy test, two speed tests, two tests with the mouse, a picture for the Mindset II and four small programs, and writes what they show to `RESULT.TXT` on the disk. [Testing on a Real Mindset](../../docs/real-mindset-testing.md) shows every step.

[`results.html`](https://thepublicer.github.io/mindset_computer_doc/tools/results.html), the Result Reader, explains such a file: which open questions it answers, what failed, and how each value compares with three emulators. It also takes the image of the whole disk, and saves a report. It works offline, from your copy of this folder.

The programs are the same as on this page and know nothing about the file. [`examples/testdisk.asm`](../examples/testdisk.asm) takes over the keyboard interrupt, `INT 16h`. When a program waits for a key, its screen is complete: `TEST` copies the text and gives the next key by itself. The lists `auto_list` and `look_list` in the source say what to start and which keys to give, so other text programs can be added the same way. The tests with the mouse are [`examples/mousetest.asm`](../examples/mousetest.asm) and [`examples/keymouse.asm`](../examples/keymouse.asm). [`examples/hires.asm`](../examples/hires.asm) shows the picture, and is also a short example of 640×400 dots with 4 colors.

The disk starts with [`examples/minidos.asm`](../examples/minidos.asm): a boot sector and a 2.5 KB system of our own, `MINIDOS.SYS`. It is not MS-DOS. It knows only the calls that these programs use, has one open file at a time, and writes only at the end of a file. Another program may need more. One thing to know for a boot disk of your own: the BIOS expects 8 sectors on a track, so the boot sector gives it a disk table with 9.

## Hardware tester

```bash
./hwtest.py hwtest.com             # to start from MS-DOS
./hwtest.py hwtest.bin             # a cartridge, for a machine that cannot start from a disk
```

It runs on the Mindset itself and shows a menu:

| Key | Test |
| :---: | :--- |
| 1 | **Automatic**: BIOS ROM, memory, address lines, display memory, graphics chip, clock, frames and timer ticks per second. It also lists the modules in the back and both cartridges. Space repeats it |
| 2 | **Picture**: color bars and a border for adjusting the screen |
| 3 | **Sound**: every voice in turn, noise, the stereo module and the beeper |
| 4 | **Keyboard**: the code of each key you press |
| 5 | **Joystick and mouse**, on both ports |
| 6 | **Read a disk**: a dot for each good track, an `X` for a bad one. It never writes |
| 7 | **Lights** on the front |

- A memory fault is shown with its address, such as `FAIL at 2F124`, and below it the bad chips, such as `Bad: U43`. An address fault is shown with its line, such as `A17`.
- The chip names are for a Mindset with up to 256 KB, where they are in the Expansion Unit. With more memory, such as in a Mindset II, only the address appears.
- The memory test puts everything back, so MS-DOS keeps working afterwards. It skips the 512 bytes that hold the test itself.
- The program needs working memory, BIOS and display to start at all. A machine that shows nothing is beyond its help, and a serious memory fault can stop it partway.

The program is [`examples/hwtest.asm`](../examples/hwtest.asm).

What to do when something fails: see the [Repair Guide](../../docs/repair-guide.md), which also shows where the memory chips are.

For modules you build yourself, see [`examples/modtest.asm`](../examples/modtest.asm) and the [Module Maker's Guide](../../docs/module-guide.md).

## Accuracy test

```bash
./accuracy.py accuracy.com        # or accuracy.bin for a cartridge
```

This program checks 95 things about the processor, timers, interrupts, DMA, graphics chip, display, sound chip, keyboard, clock, disk controller and BIOS calls. Most answers are promised by a manual. It measures 74 more that no manual says. 43 of these are on two pages of their own, for undocumented behavior of the graphics chip, display chip, processor, memory and ports. Those pages can stop the machine, so they run only when you ask for them. It is meant for people who write emulators or FPGA cores. To find a broken chip, use the [hardware tester](#hardware-tester) instead. The [Accuracy Test](../../docs/accuracy-test.md) page explains every test. Results from a real Mindset would be very welcome.

The program is [`examples/accuracy.asm`](../examples/accuracy.asm).
