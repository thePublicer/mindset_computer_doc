# Mindset Tools

[← Back to README](../README.md)

Tools for making sound, pictures, animations and disks for the 1984 Mindset. The command-line ones need **Python 3** and nothing else; the playground needs only a web browser. Most preview on your computer and also write `.COM` programs for the Mindset itself.

| Tool | What it does |
| :--- | :--- |
| [`makesound.py`](makesound.py) | Notes, sound effects, songs, MIDI files and digitized sound for the Custom Sound Processor |
| [`playground.html`](playground.html) | Design sound effects and songs in a web browser, and hear them as you adjust |
| [`animate.py`](animate.py) | PNG frames, sprite sheets and GIFs to moving sprites drawn by the graphics chip |
| [`makeimage.py`](makeimage.py) | PNG to full screens and sprites, test cards, frame buffer dumps back to PNG |
| [`makefont.py`](makefont.py) | A picture of letters to a font for `BLT STRING` |
| [`makedisk.py`](makedisk.py) | Create, list and extract 360 KB MS-DOS floppy images |
| [`makecart.py`](makecart.py) | Turn a `.COM` program into a cartridge that starts without a disk |
| [`palette.py`](palette.py) | Encode, decode and view dual monitor/TV palette words |
| [`blitinfo.py`](blitinfo.py) | Explain a 14-word GCP blit descriptor |
| [`bootrom.py`](bootrom.py) | Build, CRC-check and split `boot.rom` from your own ROM dumps |
| [`disasm.py`](disasm.py) | Disassemble programs and ROMs, with BIOS calls and ports named |
| [`biospatch.py`](biospatch.py) | Fix a flaw in the BIOS and repair its checksum |

Run any command-line tool with `--help` for its options.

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

## Sound

`-o` picks the output by extension: `.wav` (preview), `.com` (runs on the Mindset) or `.h` (register table for C).

```bash
./makesound.py tone A4 --seconds 2 -o a4.wav
./makesound.py sfx --list
./makesound.py pcm voice.wav --rate 8000 -o voice.com
```

Digitized sound uses See-Through mode. A `.COM` holds about 8 seconds at 8000 Hz; the fastest rate is 11000. The screen goes blank while it plays.

### Sound playground

Open `playground.html` in a web browser. It works offline, straight from your copy of this folder (GitHub only shows its source).

- **Sound effect**: start from a built-in effect, then change its pitch, volume, slide, wobble and noise. Extra steps change the sound partway through.
- **Song**: type a [song](#song-files) or add notes from the on-screen keyboard.

It saves the same `.COM`, `.WAV` and `.H` files as `makesound.py`, plus `.TXT` songs that `makesound.py song` can read. The page address holds your current sound, so you can bookmark or share it.

### MIDI files

```bash
./makesound.py song tune.mid --play
./makesound.py song tune.mid -o tune.com
./makesound.py song tune.mid --mode 3 --channels 1,2,4 --transpose 12 -o tune.com
```

The Mindset has four sine voices (`--mode 1`) or six harsher ones without individual volume (`--mode 3`). When a song needs more, the highest and lowest notes are kept, and the tool reports how many others were left out or cut short. Picking the important `--channels` often sounds better. Drums (channel 10), instruments and pitch bends are ignored.

### Stereo

The optional Stereo Sound Module is a second sound chip that plays on the right, so stereo songs have eight voices, or twelve in mode 3.

```bash
./makesound.py song tune.mid --stereo -o tune.com          # follows the MIDI file's panning
./makesound.py pcm music.wav --stereo --rate 10000 -o music.com
./makesound.py sfx siren --side both -o siren.com          # left, right or both
```

In a song file, add a line saying `stereo`; voices 5-8 (7-12 in mode 3) are then on the right. Programs check for the module and play only the left side without it. Stereo digitized sound takes twice the space and reaches 10000 samples per second. The browser playground is mono.

### Song files

```
mode 1            ; 1 = four sine voices, 3 = six ramp-wave voices
tempo 132         ; beats per minute
volume 210        ; 0-255
decay 1 2.0       ; voice 1 fades by 2 volume steps per frame (mode 1 only)

1: E4 E4 F4/2 | G4/.5 R/.5 Bb3
2: C4/4
```

A note is `NAME/BEATS`; the length defaults to 1 beat and `R` is a rest. Bars (`|`) are ignored, `;` starts a comment, and repeated lines for a voice continue it. Lengths are rounded to 1/60 second.

## Pictures

```bash
./makeimage.py screen photo.png --mode 2 -o preview.png
./makeimage.py screen photo.png --mode 2 -o photo.com
./makeimage.py sprite ship.png -o ship.h
./makeimage.py dump vram.bin --mode 2 -o vram.png
```

`--mode` is the `INT EFh` screen mode, 0-6. Input must be PNG; on a Mac, `sips -s format png in.jpg --out in.png` converts other formats. Sprites keep color 0 for transparent pixels, as a transparent `BLT COPY` expects.

## Fonts

```bash
./makefont.py examples/font.png --size 8x8 --proportional --text "Hello, Mindset!" -o hello.png
./makefont.py examples/font.png --size 8x8 --proportional --text "Hello, Mindset!" -o hello.com
./makefont.py digits.png --size 16x24 --chars 0123456789 -o digits.h
```

Draw the characters in a grid of equal cells, reading left to right and then down. They are taken as ASCII starting with the space unless you list them with `--chars`. The most common color is the paper. `--proportional` trims each character to its own width. A font only suits screen modes with the same number of colors as its `--mode`; the default is mode 2.

## Animations

```bash
./animate.py examples/ball.png --sheet 8x1 --motion bounce --color 0000aa -o ball.gif
./animate.py examples/ball.png --sheet 8x1 --motion bounce --color 0000aa -o ball.com
./animate.py walk1.png walk2.png walk3.png --fps 8 --motion across --background street.png -o walk.com
./animate.py cat.gif --width 80 -o cat.com
```

`-o` picks the output: `.gif` (preview), `.com` (runs on the Mindset until you press a key) or `.h` (frames, timing and palette for C). `--motion` is `still`, `bounce` or `across`, and `--speed` is in pixels every 1/30 second.

- Everything must fit in one 64 KB `.COM`. In mode 2 that is about 25 frames of 64x64, or half as many with a background picture. `--width` shrinks large frames.
- The sprite and the background share one palette. With a background picture, the sprite gets up to 7 of the 16 colors.
- Very large sprites can tear while moving, because copying them takes longer than the screen's blank period.

## Cartridges

```bash
./makecart.py build ode.com -o ode.bin
./makecart.py info ode.bin
./makecart.py split ode.bin -d eproms               # low and high EPROM files
```

The result starts by itself when the Mindset is switched on, in either slot. Try it with `mindset --bios boot.rom --cart1 ode.bin`. It works with the programs the other tools here write, and with your own `.COM` files up to about 63 KB.

- There is no DOS on a cartridge. The image includes a stand-in for the keyboard, text, interrupt vector, time and exit calls. `build` warns when a program seems to use others, such as opening files, but cannot spot every case.
- When the program ends, the Mindset goes on to the next cartridge or the disk. `--on-exit restart` starts the program again instead.
- `--wait-state` allows for slow EPROMs.

For writing a program to put on one, see the tutorial [Your First Game](../docs/first-game.md).

## Disassembler

```bash
./disasm.py game.com -o game.lst
./disasm.py boot.rom --at F800:14D0 --lines 40      # part of the BIOS
./disasm.py boot.rom --refs F800:1450               # what calls this routine
./disasm.py cart.bin --base 8000:0 --entry 8000:0010
```

It reads `.com` and `.exe` files, both BIOS versions, and raw memory with `--base`. It follows the code from its starting point, including most jump tables, and lists the rest as data. Code that is only reached in other ways needs `--entry`.

[`bios_notes/`](bios_notes) holds names and comments for BIOS 1.07 and 2.10, but no ROM contents. Use `--notes` for a file of your own in the same format.

## BIOS

```bash
./biospatch.py list boot.rom
./biospatch.py apply boot.rom joystick -o fixed.rom
./biospatch.py split fixed.rom -d eproms            # low and high EPROM files
./biospatch.py checksum edited.rom -o good.rom      # after your own changes
```

You need your own ROM dump, version 1.07 (M1001) or 2.10 (Mindset II). There is one patch so far:

- **`joystick`**: when a PC program takes over the keyboard interrupt, the BIOS passes it joystick and mouse movement as if they were key presses, and misses them itself. The patch sends them to the BIOS and leaves only keys for the program. A program that takes over `INT 09h` on purpose to read those packets would no longer see them.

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

- The songs, effects, digitized sound and test cards were run under MS-DOS 2.11 in Mindset_Rust with the M1001 BIOS; one song and one digitized sound were also run with the Mindset II BIOS. None have been run on a **real Mindset**.
- The `.wav` preview models the firmware's pitch, envelopes and voice levels as measured in that emulator. It leaves out the small clicks the chip makes when registers change, and noise is only similar.
- Animations were compared pixel by pixel with their preview in the same emulator, in all seven screen modes, and one was run with the Mindset II BIOS. Most screens matched exactly. In the interlaced modes (5 and 6), three of six differed by 78 pixels, probably because the two halves of the picture were caught a moment apart.
- Fonts, fixed and proportional, were compared pixel by pixel with their preview in all seven screen modes, with no differences.
- Stereo was run with and without the module on the M1001 BIOS, and one song with it on the Mindset II BIOS.
- `playground.html` has its own copy of the sound code. The unit tests check that it writes the same files as `makesound.py`; that check needs Node.js or a Mac.
- The `joystick` patch was run on both BIOS versions in Mindset_Rust with its NMI for PC port reads ([why](../docs/bios-reference.md#emulated-ibm-pc-ports)); in versions without it, PC keyboard handlers read 0. Normal startup, typing and a song were also run in an older version. It has **not** been run on a real Mindset, so keep your original EPROMs.
- `disasm.py` agreed with LLVM on the length of about 61,000 instructions covering every opcode it accepts.
- Cartridges were run in Mindset_Rust with both BIOS versions and in both slots: a game, a song, digitized sound, a test card, a font and an animation. Ending a program led on to the next cartridge, to MS-DOS or to the logo, as it should. **No EPROMs have been made**, so check the wiring of your cartridge board first.
- `bootrom.py` was tested with made-up data, not real ROMs.

Unit tests, from the repository root:

```bash
python3 -m unittest discover tools/tests
```
