# Mindset Tools

[← Back to README](../README.md)

Tools for making sound, pictures, games, disks and cartridges for the 1984 Mindset, for running PC programs on it, and for testing it. The command-line ones and Mindset Commander need **Python 3** and nothing else; the [browser tools](#in-the-browser) need only a web browser. Each group has a page that shows how to use it.

Run any command-line tool with `--help` for its options.

## In the browser

**[Open the browser tools online](https://thepublicer.github.io/mindset_computer_doc/tools/start.html)**: picture converter, sprite, level and font editors, sound playground, BASIC editor, PC program checker, cartridge builder, disk builder, BIOS and logo tools, and an emulator to try the results. **Try it** in a tool shows your work on an emulated Mindset at once. There is nothing to install, and your files stay on your computer.

They also work offline: open `start.html` from your copy of this folder.

## Quick start

```bash
cd tools
./makesound.py sfx laser --play
./makesound.py song examples/ode_to_joy.txt --play

# Put a song and a test card on a floppy image for the Mindset
./makesound.py song examples/ode_to_joy.txt -o ode.com
./makeimage.py testcard -o card.com
./makedisk.py create demo.img ode.com card.com
```

File names must fit DOS's 8.3 format. On the Mindset, boot MS-DOS, insert the disk and type `ODE` or `CARD`. The image holds data only and does not boot.

## All tools

### Sound

<a id="sound-playground"></a><a id="midi-files"></a><a id="stereo"></a><a id="song-files"></a>

**How to use them: [Sound](guides/sound.md)**

| Tool | What it does |
| :--- | :--- |
| [`makesound.py`](makesound.py) | Notes, sound effects, songs, MIDI files and digitized sound for the Custom Sound Processor |
| [`playground.html`](playground.html) | Design sound effects and songs in a web browser, open MIDI files and BASIC programs, hear them as you adjust, and save tunes as MIDI or for BASIC |

### Graphics

<a id="pictures"></a><a id="fonts"></a><a id="animations"></a><a id="levels"></a><a id="graphics-speed"></a>

**How to use them: [Graphics](guides/graphics.md)**

| Tool | What it does |
| :--- | :--- |
| [`pictures.html`](pictures.html) | See a picture in all seven screen modes in a web browser, adjust it, and save it as a program, for a game, for BASIC or as a sprite |
| [`makeimage.py`](makeimage.py) | PNG to full screens and sprites, also for BASIC, test cards, frame buffer dumps back to PNG |
| [`fonteditor.html`](fonteditor.html) | Draw letters in a web browser, type a text and see it on the screen, and save the font for assembly or C |
| [`makefont.py`](makefont.py) | A picture of letters to a font for `BLT STRING` |
| [`animate.py`](animate.py) | PNG frames, sprite sheets and GIFs to moving sprites drawn by the graphics chip |
| [`spriteeditor.html`](spriteeditor.html) | Draw sprites and animations in a web browser, and save them for assembly, C or BASIC |
| [`leveleditor.html`](leveleditor.html) | Draw tiles and build game levels in a web browser |
| [`makelevel.py`](makelevel.py) | Turn saved levels into programs, data and pictures from a build script |
| [`palette.py`](palette.py) | Encode, decode and view dual monitor/TV palette words |
| [`palette.html`](palette.html) | The same in a web browser: mix the 16 colors and copy them as assembly or C ([how](guides/graphics.md#palette-calculator-in-the-browser)) |
| [`blitinfo.py`](blitinfo.py) | Explain a 14-word GCP blit descriptor |
| [`cpuspeed.py`](cpuspeed.py) | A program that measures how fast the processor is ([guide](../docs/processor-speed.md)) |
| [`gfxspeed.py`](gfxspeed.py) | A program that measures how fast a Mindset draws |
| [`basicsprite.asm`](examples/basicsprite.asm) | The machine program that moves many sprites for [Mindset BASIC](../docs/basic-guide.md#many-sprites-at-once). The sprite editor puts it into the `.SPR` file |
| [`basicscroll.asm`](examples/basicscroll.asm) | The machine program that scrolls a level for [Mindset BASIC](../docs/basic-scrolling.md), with sprites on top. The level editor puts it into the `.LVL` files |
| [`pointer.asm`](examples/pointer.asm) | An example: a mouse pointer over a picture and a moving sprite, without flicker ([guide](../docs/sprites-and-pointer.md)) |
| [`printviewer.html`](printviewer.html) | Shows printer data as pages in a web browser, and saves them as pictures, PDF or text ([guide](../docs/printing-guide.md)) |
| [`printpic.asm`](examples/printpic.asm), [`printscreen.bas`](examples/printscreen.bas) | Examples: print a picture from assembly and from BASIC ([guide](../docs/printing-guide.md)) |

### Disks and cable

<a id="disks"></a><a id="disk-checker"></a><a id="mindset-commander"></a><a id="serial-file-transfer"></a>

**How to use them: [Disks and cable](guides/disks-and-cable.md)**

| Tool | What it does |
| :--- | :--- |
| [`diskbuilder.html`](diskbuilder.html) | Put files on floppy images and take them out in a web browser |
| [`makedisk.py`](makedisk.py) | Make floppy images, copy files in and out, and convert between `.IMD` and `.IMG` |
| [`diskcheck.py`](diskcheck.py) | Check floppy images for bad sectors and damaged files, compare copies, make one good copy from several damaged ones, and save deleted or lost files |
| [`diskchecker.html`](diskchecker.html) | The same in a web browser, with a map of all sectors ([how](guides/disks-and-cable.md#disk-checker-in-the-browser)) |
| [`commander.py`](commander.py) | A file manager window: drag files between your computer, floppy images and a Mindset on a serial cable |
| [`transfer.py`](transfer.py) | Send files to and from a Mindset over a serial cable |

### Cartridges

<a id="several-programs-on-one-cartridge"></a><a id="cartridge-speed"></a><a id="ram-cartridge-loader"></a>

**How to use them: [Cartridges](guides/cartridges.md)**

| Tool | What it does |
| :--- | :--- |
| [`cartbuilder.html`](cartbuilder.html) | Build a cartridge in a web browser, with a menu for several programs, or check one |
| [`makecart.py`](makecart.py) | Turn a `.COM` program into a cartridge that starts without a disk, or several into one with a menu |
| [`cartspeed.py`](cartspeed.py) | A program that measures cartridges and finds chips that are too slow |
| [`ramcart.py`](ramcart.py) | A program that copies cartridge files into a RAM cartridge, to try them without EPROMs |

### Programming helpers

<a id="debugger"></a><a id="profiler"></a><a id="screen-pictures"></a><a id="limits"></a><a id="basic-programs"></a><a id="disassembler"></a>

**How to use them: [Programming helpers](guides/programming.md)**

| Tool | What it does |
| :--- | :--- |
| [`debugger.py`](debugger.py) | Stop a program on the Mindset, step through it, look at its memory, find out what makes it slow, and save its screen as a PNG, all from this computer |
| [`basiceditor.html`](basiceditor.html) | Write BASIC programs in a web browser, and save them on a floppy image ([how](guides/programming.md#basic-editor-in-the-browser)) |
| [`basic.py`](basic.py) | Turn saved GW-BASIC programs into text and back |
| [`disasm.py`](disasm.py) | Disassemble programs and ROMs, with BIOS calls and ports named |

### PC programs

<a id="pc-program-checker"></a><a id="hang-finder"></a><a id="guard-for-empty-interrupts"></a><a id="mouse-driver-for-pc-programs"></a><a id="screen-driver-for-gem"></a><a id="unpacking-pc-programs"></a><a id="pc-game-loader"></a>

**How to use them: [PC programs](guides/pc-programs.md)**

| Tool | What it does |
| :--- | :--- |
| [`pccheck.py`](pccheck.py) | Look through PC programs and disks for things a Mindset cannot do |
| [`pcchecker.html`](pcchecker.html) | The same check in a web browser, without Python ([how](guides/pc-programs.md#checker-in-the-browser)) |
| [`hangfind.py`](hangfind.py) | Run a program in an emulator and show where it hangs and what it waits for. The [browser emulator](guides/pc-programs.md#hang-finder-in-the-browser) has a button for this |
| [`gameloader.py`](gameloader.py) | Make PC games work that hang or ignore the keyboard, such as Flight Simulator, Planet X3 and Prince of Persia |
| [`gameloader.html`](gameloader.html) | The same in a web browser, without Python ([how](guides/pc-programs.md#game-loader-in-the-browser)) |
| [`unpack.py`](unpack.py) | Undo EXEPACK and LZEXE, which many PC programs are packed with |
| [`mouse.asm`](examples/mouse.asm) | A driver that lets PC programs use the Mindset's mouse |
| [`gemdrv.asm`](examples/gemdrv.asm) | A screen and mouse driver for GEM 1.2, with up to 16 colors or 400 lines, and both 400 lines and 4 colors on a Mindset II |

### BIOS and testing

<a id="bios"></a><a id="the-boot-menu"></a><a id="the-turning-logo"></a><a id="saved-settings"></a><a id="hardware-tester"></a><a id="accuracy-test"></a>

**How to use them: [BIOS and testing](guides/bios-and-testing.md)**

| Tool | What it does |
| :--- | :--- |
| [`biospatch.py`](biospatch.py) | Fix flaws in the BIOS, add a boot menu, and repair the checksum |
| [`biosworkshop.html`](biosworkshop.html) | The same in a web browser: check your ROM, choose fixes, try the new BIOS, and join or split files of the chips ([how](guides/bios-and-testing.md#bios-workshop-in-the-browser)) |
| [`logo.py`](logo.py) | Take the turning MINDSET logo out of your BIOS as a GIF or 3D model, or put in your own |
| [`logoeditor.html`](logoeditor.html) | The same in a web browser: type a word and watch it turn ([how](guides/bios-and-testing.md#logo-editor-in-the-browser)) |
| [`bootrom.py`](bootrom.py) | Build, CRC-check and split `boot.rom` from your own ROM dumps |
| [`nvram.py`](nvram.py) | Show and change the settings a Mindset remembers, such as boot order and screen position |
| [`makegames.py`](makegames.py) | The three games of the tutorials as cartridges, programs and a floppy that starts by itself |
| [`cookdisk.py`](cookdisk.py) | A floppy with a menu for the 14 programs of the [BASIC Cookbook](../docs/basic-cookbook.md) ([how](guides/programming.md#the-basic-cookbook-disk)) or the five BASIC games ([how](guides/programming.md#the-basic-games-disk)), or one that starts by itself and shows the 16 examples of the [BIOS Cookbook](../docs/bios-cookbook.md) with their sources ([how](guides/cartridges.md#the-cookbook-disk), [download](https://github.com/thePublicer/mindset_computer_doc/releases/download/cookbook-1.0/cookbook.img)) |
| [`testdisk.py`](testdisk.py) | One floppy that starts by itself, tests a real Mindset and writes the results to a file |
| [`results.html`](results.html) | Reads that file in a web browser: which open questions it answers, and how it compares with the emulators ([how](../docs/real-mindset-testing.md#4-send-the-results)) |
| [`chipfinder.html`](chipfinder.html) | Search the chips of a Mindset in a web browser: what each one does, and which to suspect when something is wrong ([the list](../docs/chips.md)) |
| [`arduino/mindset_keyboard`](arduino/mindset_keyboard/mindset_keyboard.ino) | Arduino program: a PS/2 keyboard and mouse for a Mindset without a keyboard ([how](../docs/replacement-keyboard.md)) |
| [`arduino/mindset_mouse`](arduino/mindset_mouse/mindset_mouse.ino) | Arduino program: a PS/2 mouse for the socket of the Mindset keyboard ([how](../docs/mouse-and-joystick.md)) |
| [`hwtest.py`](hwtest.py) | A program that tests the hardware of a real Mindset, from a disk or a cartridge |
| [`emulator.html`](emulator.html) | Run cartridges, disks and CompactFlash cards on a Mindset in a web browser, and record the music of a game as MIDI. It needs your own ROM files ([how](../docs/emulator-guide.md#in-the-browser)) |
| [`accuracy.py`](accuracy.py) | A program that tests whether an emulator or FPGA core behaves exactly like a Mindset |

## Trying programs in an emulator

[Mindset_Rust](https://github.com/thePublicer/Mindset_Rust) runs these programs on the real BIOS and sound firmware. You need your own ROMs and MS-DOS disk:

```bash
mindset --bios boot.rom --floppy-a dos.imd --floppy-b demo.img
```

To record a program without a window, let it type the commands once DOS has started:

```bash
mindset --bios boot.rom --floppy-a dos.imd --floppy-b demo.img --headless --frames 3500 --type '1850:b:\node\n' --wav ode.wav
```

## What has and has not been tested

Nothing here has been run on a **real Mindset** yet. Almost everything was tried in the Mindset_Rust emulator: [what was tried for each tool](guides/tested.md). Do you have a Mindset? [Testing on a Real Mindset](../docs/real-mindset-testing.md) shows how you can help.

## Unit tests

From the repository root:

```bash
python3 -m unittest discover tools/tests
```

GitHub also runs them on Linux after every push, with the oldest and the newest Python, and checks the links between the documents. To check the links yourself: `python3 tools/tests/check_links.py`.
