# Mindset Tools

[← Back to README](../README.md)

Command-line tools for making sound, pictures and disks for the 1984 Mindset. They need **Python 3** and nothing else. Most preview on your computer and also write `.COM` programs for the Mindset itself.

| Tool | What it does |
| :--- | :--- |
| [`makesound.py`](makesound.py) | Notes, sound effects, multi-voice songs and digitized sound for the Custom Sound Processor |
| [`makeimage.py`](makeimage.py) | PNG to full screens and sprites, test cards, frame buffer dumps back to PNG |
| [`makedisk.py`](makedisk.py) | Create, list and extract 360 KB MS-DOS floppy images |
| [`palette.py`](palette.py) | Encode, decode and view dual monitor/TV palette words |
| [`blitinfo.py`](blitinfo.py) | Explain a 14-word GCP blit descriptor |
| [`bootrom.py`](bootrom.py) | Build, CRC-check and split `boot.rom` from your own ROM dumps |

Run any tool with `--help` for its options.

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

On the Mindset, boot MS-DOS, insert the disk and type `ODE` or `CARD`. The image holds data only and does not boot.

## Sound

`-o` picks the output by extension: `.wav` (preview), `.com` (runs on the Mindset) or `.h` (register table for C).

```bash
./makesound.py tone A4 --seconds 2 -o a4.wav
./makesound.py sfx --list
./makesound.py pcm voice.wav --rate 8000 -o voice.com
```

Digitized sound uses See-Through mode. A `.COM` holds about 8 seconds at 8000 Hz.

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

## What has and has not been tested

- The generated `.COM` programs were run on an emulated x86 CPU with stand-in BIOS handlers. Their BIOS calls, data, timing and exit were checked. They have **not** been run on a real Mindset, MAME or the MiSTer core.
- The `.wav` preview follows [the sound documentation](../docs/sound-processor.md), not the sound chip's firmware. Pitch should match; the exact tone of noise, AM/FM and mode 3 may differ.
- `bootrom.py` was tested with made-up data, not real ROMs.

Unit tests, from the repository root:

```bash
python3 -m unittest discover tools/tests
```
