# Mindset Tools

[← Back to README](../README.md)

Tools for making sound, pictures, animations, levels and disks for the 1984 Mindset. The command-line ones and Mindset Commander need **Python 3** and nothing else; the sound playground and level editor need only a web browser. Most preview on your computer and also write `.COM` programs for the Mindset itself.

| Tool | What it does |
| :--- | :--- |
| [`makesound.py`](makesound.py) | Notes, sound effects, songs, MIDI files and digitized sound for the Custom Sound Processor |
| [`playground.html`](playground.html) | Design sound effects and songs in a web browser, and hear them as you adjust |
| [`animate.py`](animate.py) | PNG frames, sprite sheets and GIFs to moving sprites drawn by the graphics chip |
| [`makeimage.py`](makeimage.py) | PNG to full screens and sprites, test cards, frame buffer dumps back to PNG |
| [`makefont.py`](makefont.py) | A picture of letters to a font for `BLT STRING` |
| [`leveleditor.html`](leveleditor.html) | Draw tiles and build game levels in a web browser |
| [`makelevel.py`](makelevel.py) | Turn saved levels into programs, data and pictures from a build script |
| [`makedisk.py`](makedisk.py) | Make floppy images, copy files in and out, and convert between `.IMD` and `.IMG` |
| [`diskcheck.py`](diskcheck.py) | Check floppy images for bad sectors and damaged files, compare copies, make one good copy from several damaged ones, and save deleted or lost files |
| [`makecart.py`](makecart.py) | Turn a `.COM` program into a cartridge that starts without a disk, or several into one with a menu |
| [`basic.py`](basic.py) | Turn saved GW-BASIC programs into text and back |
| [`cartspeed.py`](cartspeed.py) | A program that measures cartridges and finds chips that are too slow |
| [`ramcart.py`](ramcart.py) | A program that copies cartridge files into a RAM cartridge, to try them without EPROMs |
| [`commander.py`](commander.py) | The same and the inside of floppy images in one window: drag files between them and your computer |
| [`transfer.py`](transfer.py) | Send files to and from a Mindset over a serial cable |
| [`debugger.py`](debugger.py) | Stop a program on the Mindset, step through it, look at its memory, find out what makes it slow, and save its screen as a PNG, all from this computer |
| [`nvram.py`](nvram.py) | Show and change the settings a Mindset remembers, such as boot order and screen position |
| [`palette.py`](palette.py) | Encode, decode and view dual monitor/TV palette words |
| [`blitinfo.py`](blitinfo.py) | Explain a 14-word GCP blit descriptor |
| [`bootrom.py`](bootrom.py) | Build, CRC-check and split `boot.rom` from your own ROM dumps |
| [`gfxspeed.py`](gfxspeed.py) | A program that measures how fast a Mindset draws |
| [`accuracy.py`](accuracy.py) | A program that tests whether an emulator or FPGA core behaves exactly like a Mindset |
| [`hwtest.py`](hwtest.py) | A program that tests the hardware of a real Mindset, from a disk or a cartridge |
| [`pccheck.py`](pccheck.py) | Look through PC programs and disks for things a Mindset cannot do |
| [`hangfind.py`](hangfind.py) | Run a program in an emulator and show where it hangs and what it waits for |
| [`mouse.asm`](examples/mouse.asm) | A driver that lets PC programs use the Mindset's mouse |
| [`gemdrv.asm`](examples/gemdrv.asm) | A screen and mouse driver for GEM 1.2, with up to 16 colors or 400 lines |
| [`unpack.py`](unpack.py) | Undo EXEPACK and LZEXE, which many PC programs are packed with |
| [`gameloader.py`](gameloader.py) | Make PC games that start from their own disk, such as Flight Simulator, work on the Mindset |
| [`disasm.py`](disasm.py) | Disassemble programs and ROMs, with BIOS calls and ports named |
| [`biospatch.py`](biospatch.py) | Fix flaws in the BIOS, add a boot menu, and repair the checksum |
| [`logo.py`](logo.py) | Take the turning MINDSET logo out of your BIOS as a GIF or 3D model, or put in your own |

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

## Levels

Open `leveleditor.html` in a web browser. It works offline, straight from your copy of this folder, and starts with a sample level.

- **Draw** tiles of 16x16 or 8x8 pixels, up to 256 of them, with 16 colors of your choice.
- **Paint** the level with single tiles, rectangles or fills. The right mouse button picks up the tile under it.
- **Import a picture** to add its tiles, or to make a whole level from it. Repeated tiles are stored once.
- **Type** is a number from 0 to 255 for each tile. Your game decides what it means, such as 1 for solid ground.

| Button | What you get |
| :--- | :--- |
| Save .COM | A program that shows the level on the Mindset. The arrow keys scroll and Esc quits |
| Save .ASM, Save .H | Colors, tiles, types and map, for assembly or C |
| Save project | A `.json` file that the editor can open again |

[`examples/levelview.asm`](examples/levelview.asm) is the source of that program, and shows how a game can draw a level with `BLT Copy`. `makelevel.py` makes the same files from a project, plus a picture of the whole level:

```bash
./makelevel.py examples/level.json -o level.com
./makelevel.py examples/level.json -o level.png
```

[Your Second Game](../docs/second-game.md) builds a platform game around a level.

One project holds one level. Tiles and map must fit in about 63 KB.

## Disks

```bash
./makedisk.py create demo.img ode.com card.com      # a new 360 KB disk
./makedisk.py list dos.imd
./makedisk.py extract dos.imd -d files
./makedisk.py add dos.imd ode.com -o new.imd        # or --in-place to change dos.imd itself
./makedisk.py delete new.imd ODE.COM --in-place
./makedisk.py convert dos.imd dos.img               # and back, by file extension
./makedisk.py check game.imd                        # what a plain image would lose
```

`.IMD` files come from [ImageDisk](http://dunfield.classiccmp.org/img/), which records a floppy track by track. `.IMG` files hold only the sectors, in order. Every command reads both, for MS-DOS floppies from 160 KB to 1.44 MB.

- Mindset_Rust forgets changes to `.IMD` disks when it closes. Convert the disk to `.IMG` and start it with `--save-disks` to keep them.
- Copy-protected disks lose their protection as an `.IMG`, so they may not run. `convert` lists everything it left out, and `add` and `delete` refuse such disks.
- Disks that mix sector sizes cannot become an `.IMG`, and are refused.
- `add --to FOLDER` copies into a folder that is already on the disk. It cannot make new folders.

### Disk checker

```bash
./diskcheck.py check dos.imd game.img               # is the copy complete and healthy?
./diskcheck.py compare first.imd second.imd         # two copies of a disk, sector by sector
./diskcheck.py merge a.imd b.imd c.imd -o best.imd  # one good copy from several damaged ones
./diskcheck.py recover old.imd                      # what could be saved from a damaged disk
./diskcheck.py recover old.imd -d saved             # save it into a new folder
```

`check` names every sector that could not be read and the file it belongs to. It also finds broken, shared and lost clusters, file tables that differ, and images that end too early. In `.IMG` files it recognizes the mark that Greaseweazle leaves in place of a bad sector. Other programs fill such sectors with zeros or `F6h`, and nobody can see that afterwards: **use `.IMD` for old disks**.

`merge` takes each sector from the first copy that could read it. The layout of the tracks stays as it is, so copy-protected disks survive, as far as an `.IMD` can hold them. If the copies disagree about a sector that was read without errors, it writes nothing: they are different versions. A copy may also be a recording of a few tracks.

`recover` makes three folders:

- `files`: everything that is on the disk, also from damaged files, as far as it can be read
- `deleted`: deleted files whose space is still free. MS-DOS wipes the first letter of the name, which becomes `_`, and forgets where the pieces were. A file that was in one piece comes back whole. Check it before you trust it
- `lost`: pieces that belong to no file

The images are never changed; `merge` writes a new one. It reads disks of 160 KB to 1.44 MB. For copy-protected disks without MS-DOS files it checks only the sectors. The [Floppy Preservation Guide](../docs/floppy-preservation.md) shows how to use it.

## Cartridges

```bash
./makecart.py build ode.com -o ode.bin
./makecart.py info ode.bin
./makecart.py split ode.bin -d eproms               # low and high EPROM files
```

The result starts by itself when the Mindset is switched on, in either slot. Try it with `mindset --bios boot.rom --cart1 ode.bin`. It works with the programs the other tools here write, and with your own `.COM` files up to about 63 KB.

- There is no DOS on a cartridge. The image includes a stand-in for the keyboard, text, interrupt vector, time and exit calls. `build` warns when a program seems to use others, such as opening files, but cannot spot every case.
- When the program ends, the Mindset goes on to the next cartridge or the disk. `--on-exit restart` starts the program again instead.
- `--wait-state` allows for slow EPROMs. See [below](#cartridge-speed) whether yours need it.

To build the real thing, see the [Cartridge Maker's Guide](../docs/cartridge-guide.md).

For writing a program to put on one, see the tutorials [Your First Game](../docs/first-game.md) and [Your Second Game](../docs/second-game.md), or the [C Starter Kit](../docs/c-starter-kit.md).

### Several programs on one cartridge

```bash
./makecart.py pack "Star Catcher=catch.com" "Ode to Joy=ode.com" photo.com -o games.bin
```

The Mindset then starts with a menu. Choose with the arrow keys and `Enter`, with a joystick and its button, or press the key in front of the name. When a program ends, the menu comes back. `Esc` in the menu goes on to the next cartridge or the disk.

- Write `Title=file.com` to choose the name in the menu, up to 32 characters. Without a title it is the name of the file.
- `--heading "My games"` changes the line above the menu.
- Up to 18 programs fit in the menu, and about 62 KB altogether on the cartridge. The tool picks the smallest EPROMs that are big enough.
- Every program must work [from a cartridge](#cartridges) by itself. A program that never ends keeps the machine until it is switched off.
- On a Mindset with only 32 KB of memory, programs up to about 25 KB run. For a bigger one the menu says `Needs the expansion unit's memory.`

The menu is [`examples/cartmenu.asm`](examples/cartmenu.asm).

### Cartridge speed

```bash
./cartspeed.py cartspeed.bin        # a cartridge that tests itself, and the other slot
./cartspeed.py cartspeed.com        # or start it from MS-DOS with the cartridge plugged in
```

For each cartridge it shows, with and without the wait state:

- **read**: how fast data can be read
- **code**: how fast a program runs from it, compared with RAM (only for `cartspeed.bin`)
- **bad**: how many times the contents were read wrongly, in two seconds of reading

Wrong reads only without the wait state mean that the chips are too slow. Use faster ones, or build the cartridge with `--wait-state`. Wrong reads with it as well point to a bad contact or chip. The results and the chip speed you need are in [Cartridge Speed](../docs/peripherals-and-storage.md#cartridge-speed).

### RAM cartridge loader

```bash
./ramcart.py ramcart.com
./makedisk.py create test.img ramcart.com game.bin
```

On the Mindset, under MS-DOS:

| Command | |
| :--- | :--- |
| `RAMCART GAME.BIN` | Copy a file from `makecart.py` into the RAM cartridge in slot 1 (left) |
| `RAMCART GAME.BIN 2` | The same for slot 2 (right) |
| `RAMCART /E` | Make it stop starting. A slot can follow here too |

- Before it changes anything, it checks the file, looks for memory it can write, checks that there is enough of it, and asks you. Whatever is in the cartridge is lost.
- It writes only whole words, because [single bytes damage their neighbors](../docs/cartridge-guide.md#always-write-whole-words). Afterwards it compares everything. If something differs, it says so and makes sure the program does not start.
- It needs about 128 KB of memory.

The program is [`examples/ramcart.asm`](examples/ramcart.asm). How to use it while you develop: [Trying Out a Program Without EPROMs](../docs/cartridge-guide.md#trying-out-a-program-without-eproms).

## Mindset Commander

`commander.py` does the work of `makedisk.py`, `diskcheck.py check` and `transfer.py` in a window, without typing commands:

```bash
./commander.py
```

It opens in your web browser. The program behind the window must keep running; *Quit* ends it. Each side shows one of these:

- **A folder on your computer.** Double-click a folder to open it.
- **The inside of a floppy image.** Double-click an `.img` or `.imd` file, as if it were a folder.
- **A Mindset.** Press *Mindset*, choose the serial port and connect. `TRANSFER` must be running there. Cable, speed and Windows are as for [`transfer.py`](#serial-file-transfer).

To copy, drag files to the other side, or select them and press *Copy*. You can also drag files in from your computer's own file manager. It asks before it replaces a file, and suggests a short name when MS-DOS cannot use the long one.

| Button | What it does |
| :--- | :--- |
| New disk image | Makes an empty 360 KB floppy in this folder |
| Check disk | Looks for bad sectors and damaged files |
| Convert | Saves the image as the other kind, `.img` or `.imd`. The old one stays |
| Add TRANSFER.COM | Puts the Mindset's half of the serial transfer on this disk |
| Send TRANSFER over the cable | The same without a disk. Type `CTTY AUX` on the Mindset first. Takes about half a minute at 9600 baud |
| Delete | Deletes files from a disk image or from the Mindset's disk |

**Good to know:**

- **Disk images are changed directly.** The first time, the original is kept next to it with `.bak` at the end. If one file does not fit, none is copied.
- **On the Mindset** a deleted file is gone; there is no copy. Folders cannot be deleted, only files.
- **An older `TRANSFER`** on the Mindset works, but without folders and deleting. The window then says so.
- ***Stop* while replacing a file on the Mindset** loses the old one too.
- **Unusual disks,** such as copy-protected ones, can be read but not changed.
- **Only your own computer** can reach the window, and only through the address that the program shows.

You can say what to show at the start: `./commander.py ~/mindset demo.img`, or a port such as `tcp:2323` for an [emulator](../docs/emulator-guide.md).

## Serial file transfer

`transfer.py` copies files both ways over the Mindset's RS-232 module, without floppies. Every block is checked and sent again if it was damaged. The other half is a small program for the Mindset:

```bash
./transfer.py com transfer.com
```

Copy it to a disk and start it on the Mindset with `TRANSFER`. Everything else happens on this computer:

```bash
./transfer.py list /dev/tty.usbserial-10 'B:*.COM'
./transfer.py send /dev/tty.usbserial-10 game.com ode.com --to B:
./transfer.py get /dev/tty.usbserial-10 'A:*.BAT' -d outdir
./transfer.py delete /dev/tty.usbserial-10 B:OLD.TXT # for good; whole names only
./transfer.py quit /dev/tty.usbserial-10             # or press Esc on the Mindset
```

`send` and `get` do not replace files unless you add `--force`. Dates are kept.

**No way to get `TRANSFER.COM` onto a disk?** Send it over the cable. On the Mindset, go to a disk with some room and type `CTTY AUX`. The Mindset now listens to the cable instead of its keyboard. Then:

```bash
./transfer.py install /dev/tty.usbserial-10 --debug A:DEBUG
```

This types the program into DOS's `DEBUG`, checks every character that comes back, and gives the keyboard back. If it goes wrong halfway, restart the Mindset.

- **Cable:** a null-modem cable. `TRANSFER` needs only the two data lines and ground. `install` also needs the handshake lines, because DOS waits for them.
- **Speed:** 9600 baud unless both ends are told otherwise: `TRANSFER 19200` there and `--baud 19200` here. The module's exact rates are 93750 divided by a whole number, so 9600 and 19200 are 2.3% off, which serial ports normally accept. 2400 is almost exact. Some USB adapters can also do 46875 or 93750.
- **Second module:** `TRANSFER 9600 2` uses port 2.
- **Windows** needs `pip install pyserial`, and ports are called `COM3` and so on.
- **Emulator:** start Mindset_Rust with `--rs232 tcp:2323` (and `--rs232-baud`) and use `tcp:2323` as the port.

## Debugger

`debugger.py` runs a program on the Mindset and controls it over the RS-232 module. Everything it shows appears on this computer, so the program has the Mindset's screen and keyboard to itself. The other half is a small program for MS-DOS:

```bash
./debugger.py com remote.com
```

Start it on the Mindset with `REMOTE`. Then, on this computer:

```bash
./debugger.py run /dev/tty.usbserial-10 game.com
./debugger.py run --map game.map tcp:2323 game.com    # with names, in the emulator
```

The program goes over the cable, so it need not be on a disk. `.EXE` files work too. The debugger stops at the first instruction and waits for commands:

| Command | |
| :--- | :--- |
| `g`, `g ADDR` | Run, or run to an address. **Ctrl+C stops the program** |
| `run 2` | Run for two seconds, then stop |
| `profile 10` | Run for ten seconds, then [show which parts take the time](#profiler) |
| `s`, `n`, `n 5` | Step one instruction. `s` goes into calls, `n` runs them to their end |
| `b`, `b main`, `bc main`, `bc *` | List, set and remove breakpoints, up to 15 |
| `r`, `r ax=12` | Show or change registers |
| `d`, `m`, `k` | Disassemble, show memory, show the stack |
| `e ADDR 12 34 "AB"` | Change memory |
| `i 80C0`, `o 61 3` | Read or write a port (`iw` and `ow` for 16 bits) |
| `save B800:0 8000 screen.raw` | Copy memory into a file |
| `screen picture.png` | [Save the picture on the screen](#screen-pictures) |
| `restart` | Load the file again, with your changes, and keep the breakpoints |
| `detach` | Let it run without the debugger. `debugger.py attach PORT` comes back |
| `q` | End the program. `debugger.py quit PORT` also ends `REMOTE` |

Numbers are hexadecimal, except counts and seconds. `help` shows the full list. Commands can also come from a file: `./debugger.py run PORT game.com < commands.txt`.

**Names instead of addresses:** give `--map` a list of names.

| Built with | How to get the list |
| :--- | :--- |
| Yasm | `echo '[map symbols]' > map.inc`, then add `-I . -P map.inc --mapfile=game.map` |
| NASM | Put `[map symbols game.map]` into the source |
| C Starter Kit | `make` writes `bricks.map`. Functions marked `static` are not in it |

### Profiler

`profile` lets the program run and looks up to 200 times a second where it is. Then it shows the share of each routine:

```
- profile 3
1024 samples
  total    own  BIOS/DOS
  97.9%  97.9%      0.0%  wait_frame
   0.6%   0.6%      0.0%  (interrupts and system)
   0.5%   0.0%      0.5%  read_input
   0.4%   0.4%      0.0%  sound_tick
   0.3%   0.0%      0.3%  set_sound
Calls of the BIOS and DOS that take the most time:
   0.5%  INT EEh AH=1Fh Joystick/Mouse I/O  at read_input.joystick+2
   0.3%  INT EEh AH=25h Set Sound Registers  at set_sound+b
Places that take the most time:
  53.5%  0A55:0317  wait_frame.same+4
```

- **own** is the routine's own instructions. **BIOS/DOS** is the time in calls it makes to the BIOS or DOS.
- `(interrupts and system)` is what the machine does by itself. In a text mode that is about a third of the time, because the BIOS redraws the screen in every frame.
- Start with `--map`, or you see addresses instead of names. Labels with a dot count for the routine they are in.
- Without a number it runs for 10 seconds. It keeps at most 1024 samples, so a longer time gives a better mixture, not more samples. A share can be a few percent off by chance.
- The program runs about 2% slower meanwhile. The clock and the program's own timer interrupt keep their speed. If the program has taken over `INT 08h` or set its own timer rate, the profiler goes along with that rate.
- Time with interrupts switched off is counted at the next instruction that allows them.

How long the graphics calls take is in the [Graphics Speed Guide](../docs/graphics-speed.md).

### Screen pictures

`screen picture.png` at the debugger's prompt saves what the Mindset shows, as a PNG of 640×400 dots. Without the prompt it is one command:

```bash
./debugger.py screen /dev/tty.usbserial-10 picture.png
```

For that, `REMOTE` must be running on the Mindset. Start your program with `debugger.py run`, then type `detach` when you want to play. Each `debugger.py screen` stops the program for a moment, copies the picture, and lets it run on.

- It works in all seven Mindset modes, with the first or second frame buffer, and in the PC's text and graphics modes.
- The picture has the 512 colors of the TV and analog RGB outputs. It leaves out the border and anything that genlock mixes in.
- The program stands still while the picture goes over the cable. Count on at least 17 seconds for 16,000 bytes at 9600 baud, twice that in the modes with 32,000 bytes, and half at 19200 baud.
- Colors that a program sends to the display chip itself, past the BIOS, come out wrong.

### Limits

- Breakpoints need memory that can be written. In the BIOS you can step, but not set one. `INT` instructions run to their end, except in ROM, where `n` and `s` go into them.
- Ctrl+C works through the timer interrupt. It cannot stop a program that has switched off interrupts or taken over `INT 08h`. Then only `Alt+Reset` helps.
- Inside MS-DOS, for example while the program waits for a key, `q` cannot end it. Press the key first.
- The program must leave the RS-232 module alone. The clock and the program's own interrupts go on while it is stopped.
- It needs MS-DOS, so it cannot debug a program in a cartridge.

Cable, speed, second module and Windows are as for [`transfer.py`](#serial-file-transfer): `REMOTE 19200 2` there, `--baud 19200` here. The Mindset's half is [`examples/remote.asm`](examples/remote.asm). For the whole path from source to cartridge, see [Developer Workflow](../docs/developer-workflow.md).

## Graphics speed

```bash
./gfxspeed.py gfxspeed.com        # or gfxspeed.bin for a cartridge
```

This program times 22 kinds of drawing in all seven screen modes on the Mindset itself. It takes about a minute. The [Graphics Speed Guide](../docs/graphics-speed.md) has the results from the emulator and explains them. Numbers from a real Mindset would be very welcome.

## Accuracy test

```bash
./accuracy.py accuracy.com        # or accuracy.bin for a cartridge
```

This program checks 80 things about the processor, timers, interrupts, DMA, graphics chip, display, sound chip, keyboard, clock and disk controller, nearly all promised by a manual. It measures 45 more that no manual says. 21 of these are on a page of their own, for undocumented behavior of the graphics chip, display chip and processor. That page can stop the machine, so it runs only when you ask for it. It is meant for people who write emulators or FPGA cores. To find a broken chip, use the [hardware tester](#hardware-tester) instead. The [Accuracy Test](../docs/accuracy-test.md) page explains every test. Results from a real Mindset would be very welcome.

The program is [`examples/accuracy.asm`](examples/accuracy.asm).

## BASIC programs

GW-BASIC saves programs in a packed form. `basic.py` turns them into text that you can edit, and back:

```bash
./basic.py saturn.bas                    # show a program
./basic.py saturn.bas -o saturn.txt      # save it as text
./basic.py game.txt                      # only look for mistakes
./basic.py game.txt -o game.bas          # a program for LOAD and RUN
```

- It knows the words that only Mindset BASIC has, such as `OBJECT` and `COLLISION`. Programs of other GW-BASICs work too, if they use no words that the Mindset lacks.
- Every line starts with its number. It reports missing and double numbers, lines over 255 characters, and jumps to lines that do not exist. It does not check the rest of the grammar: BASIC does that when the program runs.
- Text files are UTF-8. Letters and signs that the Mindset does not have are an error.
- Programs saved with `,P` (protected) are refused.

[`examples/catch.txt`](examples/catch.txt) is a small game. The [Mindset BASIC Guide](../docs/basic-guide.md) explains the language.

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

The program is [`examples/setnvram.asm`](examples/setnvram.asm). Assembled as it is, it only prints the settings.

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

The program is [`examples/hwtest.asm`](examples/hwtest.asm).

What to do when something fails: see the [Repair Guide](../docs/repair-guide.md), which also shows where the memory chips are.

For modules you build yourself, see [`examples/modtest.asm`](examples/modtest.asm) and the [Module Maker's Guide](../docs/module-guide.md).

## PC program checker

```bash
./pccheck.py GAME.EXE EDIT.COM     # programs
./pccheck.py disk.img other.imd    # every program on an MS-DOS disk, or a disk that starts itself
./pccheck.py games/                # every program in a folder
./pccheck.py -s games/             # one line for each program
./pccheck.py -v GAME.EXE           # list every place in the program
```

It reads the program without running it and ends up with one of these:

| Answer | Meaning |
| :--- | :--- |
| nothing found against it | None of the known problems was seen |
| runs with limits | Something will be missing, such as the joystick |
| may not run | A serious problem, but in bytes that may not be code |
| probably does not run | A serious problem in the program's code |
| starts from its own disk and needs help | A self-starting PC disk. It says whether the [game loader](#pc-game-loader) could help |
| cannot tell, it is packed | Most of the program is hidden, and nothing bad was seen in the rest |
| made for the Mindset, or knows it | It calls the Mindset's own BIOS |

Below that come the reasons, with addresses that [`disasm.py`](#disassembler) understands. The [PC Compatibility Guide](../docs/pc-compatibility.md) explains them.

It looks for:

- hardware that the Mindset does not have or uses differently
- instructions of a 286 or 386, protected mode, Windows programs
- programs that want a newer DOS
- **memory**: how much an `.EXE` file needs just to start. MS-DOS 2.11 left 223 KB free with 256 KB of memory and 479 KB with 512 KB
- what the program itself says it needs, such as "requires DOS 3.0"

**Packed programs** hide their code. The checker undoes EXEPACK and LZEXE first. Others, such as PKLITE, it only recognizes.

**Take the answer as a hint.** A program may contain code for hardware that it never uses on your machine, or work out an address in a way the checker cannot follow. It does not check for copy protection. A program may need more memory once it runs.

## Hang finder

```bash
./hangfind.py GAME.EXE --bios boot.rom --dos dos.imd
./hangfind.py LIST.COM --args notes.txt --with notes.txt --bios boot.rom --dos dos.imd
./hangfind.py GEMVDI --disk gem.img --bios boot.rom --dos dos.imd --screenshot gem.png
```

It runs the program in [Mindset_Rust](#trying-programs-in-an-emulator) without a window, and explains how it ended. You need the emulator, your own `boot.rom` and a disk that starts MS-DOS. The program and the files after `--with` go on a new disk in drive B; `--disk` uses a copy of a disk you have. For example, `MEM` of MS-DOS 4:

```
It hangs: the processor has left the program and runs through memory that is no code.
It first went astray at 0000:0000. The program's last steps before that:

  0B3C:0185  mov ax,0x122e
  0B3C:0188  mov dl,0
  0B3C:018A  int 0x2f  ; INT 2Fh, AH=12h

So INT 2Fh, AH=12h is the last thing it asked for. Nothing useful is installed there.
```

| Answer | Meaning |
| :--- | :--- |
| No hang: the program ended by itself | MS-DOS got control back |
| No hang: it waits for a key | Send one with `--type` to go on |
| It hangs: it goes round in a small loop | The loop follows, with the ports, memory and registers it looks at |
| It hangs: the processor has left the program | It called or jumped to a place without code |
| It is inside MS-DOS or the BIOS | With the program's last steps before that |
| Probably no hang | It is still busy. Allow more time with `--seconds` |

- **Time:** the program gets 30 seconds of Mindset time. That takes one to two minutes here, less with a smaller `--seconds`.
- **Keys:** `--type 3000:x` presses `x` at picture 3000. There are 60 pictures in a second, and the program starts at 2700. If your MS-DOS disk needs longer to start, raise `--start`.
- **The emulator** is looked for in the `PATH`, in the variable `MINDSET_RUST` and in the Applications folder. `--emulator` names another one.
- **`?` instead of an instruction** means that the code is in none of the files. The program has unpacked or scrambled it.
- It shows what the **emulator** does, and that has faults of its own. A long calculation in a small loop also looks like a hang.
- Your disks are not changed. `IBM80` and `SETEQUIP` are run first if the MS-DOS disk has them.

**No mouse:** a program that hangs at `INT 33h` wants a mouse driver. Give it the [one below](#mouse-driver-for-pc-programs). If you have no mouse, the guard answers that there is none. [`examples/nomouse.asm`](examples/nomouse.asm) does only that, in 16 bytes.

## Guard for empty interrupts

```bash
yasm -f bin examples/guard.asm -o guard.com          # nasm works too
./makedisk.py create guard.img guard.com
```

PC programs call some interrupts that MS-DOS 2.11 leaves empty. The processor then runs off into nowhere and the Mindset hangs. [`examples/guard.asm`](examples/guard.asm) gives them an answer. Type `GUARD` once, before the program. It stays in memory until you restart and takes about 300 bytes.

| Interrupt | For | Answer |
| :--- | :--- | :--- |
| `29h` | Writing a character fast | Writes it with the BIOS |
| `2Ah` | Network | Not there |
| `2Fh` | Resident parts of newer DOS versions | Not there |
| `33h` | Mouse driver | No mouse |

- **What it does not do:** make MS-DOS newer. `MEM` or `XCOPY` of MS-DOS 4 stop with "Incorrect DOS version" instead of hanging.
- **Together with others:** an interrupt that has an owner is left alone. Load the mouse driver before or after it.
- **Other empty interrupts** stay empty. Programs look for free ones to use for themselves.

## Mouse driver for PC programs

```bash
yasm -f bin examples/mouse.asm -o mouse.com          # nasm works too
./makedisk.py create mouse.img mouse.com
```

[`examples/mouse.asm`](examples/mouse.asm) lets PC programs under MS-DOS 2.11 use the Mindset's own mouse. Type `MOUSE` once, before the program. It stays in memory until you restart and takes 2.4 KB. With it, [GEM 1.2](../docs/gem-guide.md) can be used.

It answers `INT 33h` like Microsoft's driver:

| Function | What it does |
| :--- | :--- |
| `0` | Start afresh, and say that there is a mouse with two buttons |
| `1`, `2` | Show and hide the pointer |
| `3`, `4` | Ask for position and buttons, set the position |
| `5`, `6` | How often a button was pressed or let go, and where |
| `7`, `8` | Limits for the pointer, across and down |
| `9`, `0Ah` | Shape of the pointer in graphics and in text |
| `0Bh` | Movement since the last time |
| `0Ch` | Call the program when the mouse moves or a button changes |
| `0Fh` | Speed |

- **Which socket?** It finds out when you first move or click. With a joystick in the other socket that works too. If it goes wrong, say `MOUSE A` or `MOUSE B`.
- **The pointer** appears in the PC's text modes and in modes 4, 5 and 6. In the Mindset's own modes the driver draws none. Programs such as GEM draw their own. In text, use `MODE 80` or `IBM80` first.
- **How it works:** it asks the BIOS (`INT EEh`, `AH=1Fh`) at each tick of the timer, `INT 08h`. It does not touch the keyboard's interrupts `0Fh` and `09h`.
- **18 times a second** is not much, so the pointer of a program that waits to be called moves in small jumps. A click shorter than 1/18 second can get lost. Programs that keep asking for the position get it fresh each time.
- **It stops working** while a program has the timer interrupt for itself, or takes over the keyboard interrupt `INT 09h` without calling the BIOS. The [`joystick` patch](#bios) should help with the second.
- **Not there:** the blinking cursor as a pointer (function `0Ah` with `BX=1` gives the usual block), a light pen, and functions above `0Fh`. They change nothing.
- It cannot tell whether a mouse is plugged in, and always says yes.

## Screen driver for GEM

```bash
yasm -f bin -D LINES=200 examples/gemdrv.asm -o MINDC200.SYS
yasm -f bin -D LINES=400 examples/gemdrv.asm -o MINDM400.SYS
yasm -f bin -D WIDTH=320 examples/gemdrv.asm -o MINDC320.SYS
```

[`examples/gemdrv.asm`](examples/gemdrv.asm) is a driver that lets [GEM 1.2](../docs/gem-guide.md) use the Mindset's own graphics and mouse. One source makes three drivers:

| Driver | Screen | Size |
| :--- | :--- | :--- |
| `MINDC200.SYS` | 640×200, 4 colors: white, black, red and green | 30 KB |
| `MINDM400.SYS` | 640×400, black and white, interlaced | 32 KB |
| `MINDC320.SYS` | 320×200, 16 colors | 32 KB |

GEM reads the driver's name from `ASSIGN.SYS`. The [guide](../docs/gem-guide.md) shows how.

- **The mouse is built in.** The driver reads it 60 times a second, in either socket. You do not need `MOUSE.COM`. If it is loaded all the same, the driver asks it instead, because two programs cannot share the mouse.
- **What it draws:** lines, wide lines and markers, filled shapes, circles and arcs, 24 patterns and 12 hatches, two sizes of letters, all of GEM's text effects, text turned by 90 degrees, and copies of pictures. GEM can load more fonts.
- **Programs can change the colors** with GEM's own call.
- **Your own version of the letters:** the big ones come from the BIOS. The small ones are in the source, one line of numbers for each pair.

**Limits**

- Text that comes out taller than 45 lines is cut off after part of the screen's width, because the driver keeps its buffers small.
- With 320×200, GEM's dialogs are wider than the screen and lose their edges. They were made for 640 dots.
- With 2 colors, a program that draws in red or green gets black.
- The 640×400 mode with 4 colors of the Mindset II is not used. We know no BIOS call for it.
- It does not know GEM 2 or 3.

**Speed**

Milliseconds for one call, in Mindset_Rust with BIOS 1.07:

| | `MINDC200` | `MINDM400` | `MINDC320` |
| :--- | ---: | ---: | ---: |
| The whole screen in a pattern | 35 | 43 | 37 |
| 20 letters of the big size | 4.4 to 5.8 | 5.3 to 7.8 | 7.5 to 8.9 |
| A filled circle with a radius of 40 dots | 33 | 58 | 66 |
| A slanted line, 100×60 | 2.4 | 2.4 | 2.5 |
| 200×100 dots moved to another place on the screen | 7.6 | 7.3 | 14 |

The graphics chip moves larger parts of the screen, such as a window that you drag. The processor draws everything else. Bold, slanted, outlined, turned or double-size letters, the small letters and loaded fonts take longer than the plain big ones.

## Unpacking PC programs

```bash
./unpack.py GAME.EXE -o GAME2.EXE
```

Useful before [disassembling](#disassembler) an old program: packed with EXEPACK or LZEXE, it would show only the part that unpacks the rest. The new file runs like the old one but is bigger. A program that checks its own file may refuse to run.

## PC game loader

```bash
./gameloader.py patch FS2.IMD -o fs2-mindset.imd   # a copy of the game disk that starts by itself
./gameloader.py boot loader.img                    # a start-up disk, used with the game's own disk
./gameloader.py boot loader.bin                    # the same as a cartridge
```

For PC games that start from their own disk and then ignore the keyboard or hang. [Why Flight Simulator Does Not Run](../docs/pc-compatibility.md#why-flight-simulator-does-not-run) explains what goes wrong and what the loader does about it.

- **`patch`** never changes the file you give it. The copy has one extra sector on the first track, so it has to be an `.imd` file.
- **`boot`** is for an unchanged game disk. Start the Mindset from it, change disks when it asks, and press a key.
- The loader knows no particular game, but only Flight Simulator 2.1 and the Tandy version of 2.12 were tried. **An IBM PC version of 2.12 was not tested**, for lack of a disk.
- In Flight Simulator, `F2` and `F4` open the throttle.
- It takes 1 KB at the top of memory. A game that uses all the memory without asking would overwrite it.
- It does not help with a joystick, EGA graphics or copy protection.
- No game is included. The loader is [`examples/pcload.asm`](examples/pcload.asm).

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
./biospatch.py apply boot.rom joystick ports bootmenu -o fixed.rom
./biospatch.py split fixed.rom -d eproms            # low and high EPROM files
./biospatch.py checksum edited.rom -o good.rom      # after your own changes
```

You need your own ROM dump, version 1.07 (M1001) or 2.10 (Mindset II). Choose any of these patches:

- **`joystick`**: when a PC program takes over the keyboard interrupt, the BIOS passes it joystick and mouse movement as if they were key presses, and misses them itself. The patch sends them to the BIOS and leaves only keys for the program. A program that takes over `INT 09h` on purpose to read those packets would no longer see them.
- **`ports`**: fixes [two flaws](../docs/bios-reference.md#emulated-ibm-pc-ports) in how the BIOS imitates PC ports. A program whose timer or keyboard handler uses a port can no longer hang the machine or make the ports stop working, and changing the video mode through a port no longer hangs version 2.10. Flight Simulator still needs the [game loader](#pc-game-loader), because it has other problems too.
- **`bootmenu`**: adds a boot menu, like SeaBIOS has.
- **`cartstart`** (2.10 only): lets cartridges that begin with `RB` or `XB` [start early](../docs/bios-walkthrough.md#what-changed-in-210), as 2.10 intends. Without it they hang the machine. Other cartridges start as before.
- **`columns`** (1.07 only): PC programs that read the number of columns as two bytes get 80 instead of 848, so `LIST` no longer draws garbled text. BIOS 1.07 keeps its own screen mode in the [second byte](../docs/memory-and-ports.md#bios-data-at-0040h). The patch moves it to `0040:006A`. A Mindset program that reads the mode from there directly would get 0. It should ask with `INT EFh`, `AH=01h`.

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
- The other BIOS functions stay as they are and the checksum is repaired. Apply the patches *before* the logo; `biospatch.py` does not recognize a BIOS with another logo.
- To see it, start the new ROM without a disk or cartridge. `biospatch.py split` makes the two EPROM files for a real machine.

The original logo belongs to its owners, like the rest of the ROM. The letters for your own text are drawn by the tool.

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

Do you have a Mindset? [Testing on a Real Mindset](../docs/real-mindset-testing.md) shows how you can help.

- The songs, effects, digitized sound and test cards were run under MS-DOS 2.11 in Mindset_Rust with the M1001 BIOS; one song and one digitized sound were also run with the Mindset II BIOS. None have been run on a **real Mindset**.
- The `.wav` preview models the firmware's pitch, envelopes and voice levels as measured in that emulator. It leaves out the small clicks the chip makes when registers change, and noise is only similar.
- Animations were compared pixel by pixel with their preview in the same emulator, in all seven screen modes, and one was run with the Mindset II BIOS. Most screens matched exactly. In the interlaced modes (5 and 6), three of six differed by 78 pixels, probably because the two halves of the picture were caught a moment apart.
- Fonts, fixed and proportional, were compared pixel by pixel with their preview in all seven screen modes, with no differences.
- Stereo was run with and without the module on the M1001 BIOS, and one song with it on the Mindset II BIOS.
- `playground.html` has its own copy of the sound code. The unit tests check that it writes the same files as `makesound.py`; that check needs Node.js or a Mac.
- The `joystick` patch was run on both BIOS versions in Mindset_Rust with its NMI for PC port reads ([why](../docs/bios-reference.md#emulated-ibm-pc-ports)); in versions without it, PC keyboard handlers read 0. Normal startup, typing and a song were also run in an older version. It has **not** been run on a real Mindset, so keep your original EPROMs.
- The `ports` patch was run on both BIOS versions in Mindset_Rust. A test disk whose timer handler uses ports made them stop working on the original 1.07, and ran to the end on both patched versions, also with a much faster timer. Flight Simulator 2.1, with its keyboard interrupt kept in place, no longer stopped at a black screen on 2.10. The game loader still works, and nine PC programs behaved the same as before on 1.07. It has **not** been run on a real Mindset.
- The `bootmenu` patch was run on both BIOS versions in Mindset_Rust, together with the other two: each choice, no key, another key, `Esc` twice, nothing to start from, and a hard disk. It has **not** been run on a real Mindset.
- The `cartstart` patch was run in Mindset_Rust with `RB` and `XB` test cartridges in both slots, alone and with the other three patches. It has **not** been run on a real Mindset.
- The `columns` patch was run in Mindset_Rust. `LIST` shows its text correctly, also with `joystick`, `ports` and `bootmenu` in the same BIOS. All seven Mindset modes and PC modes 0 to 7 report the same as before, the accuracy test passes the same 64 tests, and 20 pictures of games, GEM and others are identical. About 550 programs were searched for the usual way to read the byte directly, and none does. It has **not** been run on a real Mindset.
- `logo.py`: all 36 views were compared pixel by pixel with the screen in Mindset_Rust, with no differences: the original logo on BIOS 1.07 and 2.10, and six new ones, one of them on a patched BIOS. Putting the extracted logo back gives the identical ROM. No changed ROM has been run on a real Mindset, so keep your original EPROMs.
- `disasm.py` agreed with LLVM on the length of about 61,000 instructions covering every opcode it accepts.
- Cartridges were run in Mindset_Rust with both BIOS versions and in both slots: a game, a song, digitized sound, a test card, a font and an animation. Ending a program led on to the next cartridge, to MS-DOS or to the logo, as it should. **No EPROMs have been made**, so check the wiring of your cartridge board first.
- `makecart.py pack` was run in Mindset_Rust from slot 1 on BIOS 1.07 and slot 2 on 2.10: five programs, 18 programs with the longest names, keyboard and joystick, coming back to the menu, and `Esc` on to MS-DOS. A modified emulator with 32 KB of memory ran the menu in both slots, a game and the hardware tester, and refused a 32 KB picture. It has **not** been put into EPROMs.
- `basic.py` was compared with Mindset GW-BASIC 2.01 itself in Mindset_Rust: 390 lines, among them many odd ones, went through both. The results were the same except for the last digit of 7 numbers out of 1,560, where BASIC rounds less exactly. When showing numbers it also rounds better: `97.228` where `LIST` says `97.22799`. Thirteen old programs came out unchanged after going to text and back, apart from one such number.
- `cartspeed.py` was run in Mindset_Rust on both BIOS versions, in both slots and from MS-DOS. A modified emulator that sometimes gave wrong data without the wait state stood in for slow chips: the program reported wrong reads there, none with the wait state, and did not crash.
- `ramcart.py` was run in Mindset_Rust under MS-DOS on BIOS 1.07, with files of 16 and 64 KB, one of them with the wait state, and once on 2.10. The cartridge then held the same bytes as the file, also in a modified emulator where a single byte destroys its neighbor. The 16 KB program started from both slots on 1.07, and the 64 KB one from slot 1 on both versions. A damaged, empty, too big or missing file, a different kind of file, ROM, an empty slot and a cartridge that is too small were all refused. The message about a failed comparison was never provoked. It has **not** been used with a real RAM cartridge.
- `transfer.py` was run in Mindset_Rust over its TCP connection. A 60,000-byte file and others went there and back unchanged: on BIOS 1.07 at 19200 and 93750 baud, and on 2.10 at 9600 and 46875. So did a file over a line that damaged or lost bytes, and `install` worked on both. A full disk, an empty drive and existing files gave the right message. It has **not** been used with a real serial port, cable or Mindset. The unit tests use a pretend port on Mac and Linux; the Windows part and unusual baud rates on real ports were never run.
- `commander.py` was used in Chromium on a Mac, with disk images and with Mindset_Rust over its TCP connection: copying both ways, replacing, stopping halfway in both directions on BIOS 1.07 at 19200 baud, and *Send TRANSFER over the cable*, copying to the Mindset and a line that went dead on 2.10 at 9600. Folders and deleting were tried in the window on 1.07. Without the window, copying into a folder and deleting 60 files were tried on both versions, and an older `TRANSFER` on 1.07. The unit tests cover the rest with a pretend Mindset. It has **not** been used with a real serial port, cable or Mindset, on Windows or Linux, or in other browsers.
- `debugger.py` was run in Mindset_Rust over its TCP connection, on BIOS 1.07 and 2.10 at 9600 and 19200 baud, and on 1.07 at 46875. It loaded two `.COM` test programs and the game Catch, and on 1.07 a 70 KB `.EXE` as well. Breakpoints, steps through instructions that change the interrupt flag, steps in the BIOS and DOS, a division by zero, stopping a running game, `detach` and `attach` worked. It could not stop a program with interrupts switched off, and said so. Over a line that damaged one byte in 400, a session of 28 commands gave the right results. The names from the C Starter Kit's map were tried with Brick Break on 1.07. It has **not** been used with a real serial port or Mindset. A real 80186 may treat single steps a little differently.
- The profiler was run in Mindset_Rust on BIOS 1.07 and 2.10 at 19200 baud. A test program with two loops, one twice as long as the other, got 41% and 22%. Catch, Gem Cave and Brick Break, a program that prints through MS-DOS and one that waits for a key gave sensible results. Counting frames against clock ticks showed that the clock stays right, also with a program that hooks `INT 1Ch` or `INT 08h` or sets its own timer rate. It has **not** been used with a real Mindset.
- `gfxspeed.py` was run in Mindset_Rust from a cartridge on both BIOS versions, from MS-DOS, and with 32 KB of memory in a modified emulator. It has **not** been run on a real Mindset.
- `accuracy.py` was run in Mindset_Rust from both cartridge slots and from MS-DOS on BIOS 1.07, from a cartridge on 2.10, in the simulator of the MiSTer core, and in MAME 0.289 from MS-DOS on 1.07. It was also run in emulators with 94 faults and changes put in on purpose. [What it found](../docs/accuracy-test.md#what-has-been-tested). It has **not** been run on a real Mindset.
- `debugger.py screen` was compared dot by dot with Mindset_Rust's own screenshot: on BIOS 1.07 in all seven Mindset modes, the second frame buffer, and PC modes 1, 3, 4 and 6; on 2.10 in mode 2, PC mode 3, the second frame buffer, and the second big one that only the Mindset II has. All were the same, apart from the blinking cursor in PC mode 3. On both versions the game Catch ran on after each picture. The same limits apply: no real serial port, no real Mindset.
- `makedisk.py` was tried on 43 different `.IMD` files. It converted 41 and refused two with mixed sector sizes; two copy-protected ones have no MS-DOS files to list. `mtools` read the same files from 31 of the other 39 (one file name with an unusual character aside). It assumes the wrong layout for the other eight: five 720 KB Tandy 2000 disks and three with an early 320 KB format. On those, every `.EXE` file was checked for the right first bytes instead. MS-DOS 2.11 booted from a converted disk and from one with files added, and its `CHKDSK` agreed on the free space. No image has been written to a **real floppy**.
- `diskcheck.py` was tried on 22 `.IMD` files of Mindset disks, and found unreadable sectors in four. Images with seven kinds of file system damage were also given to the Mac's own `fsck_msdos`, which found the same faults. MS-DOS deleted three files in Mindset_Rust, on BIOS 1.07 and 2.10, and all came back unchanged. 5,000 images damaged at random did not make it crash. `merge` restored 47 different real images, each from three copies damaged in different places. It has **not** been used on images fresh from a real drive.
- Levels were compared pixel by pixel with their picture in Mindset_Rust after scrolling: six levels, three on each BIOS version, with no differences. The unit tests check that `leveleditor.html` and `makelevel.py` write the same files; that needs Node.js or a Mac.
- `nvram.py`: files with different settings were read by the System Configuration screens of both BIOS versions, which showed the same values. Three boot orders started the right thing. The `.COM` was run under MS-DOS on both versions, and the emulator's file then held the new settings, and the old ones after undoing them. It has **not** been run on a real Mindset.
- `hwtest.py`: every test was run in Mindset_Rust on both BIOS versions, and the automatic one also from MS-DOS and with 32 to 512 KB of memory. A modified emulator and damaged ROM files supplied faults: wrong BIOS and cartridge checksums, a stuck bit in memory and in display memory, two joined address lines, stopped interrupts and a disk taken out halfway. All were reported. For stuck bits and dead chips at `08000` to `3FFFF` it named the right chips in all the cases tried, except that a dead chip at `08000`, where the program itself runs, stopped it. The chip names come from [Mindset's own diagnostic program](../docs/repair-guide.md#finding-a-bad-memory-chip). With an address line stuck low, the program hung during the memory test. It has **not** been run on a real Mindset, so treat a failure as a hint, not as proof.
- `gameloader.py`: Flight Simulator 2.1 and 2.12 (Tandy) reached the runway in Mindset_Rust on both BIOS versions, from a changed disk, the start-up disk and the cartridge. With 2.1 we also took off. No other game was tried.
- `pccheck.py` was compared with what programs did in Mindset_Rust. Of the 101 programs that it was improved with, it warned about 27 of the 30 that failed and 1 of the 71 that worked. Of 68 others, it warned about 14 of the 22 that failed and 3 of the 46 that worked, and could not tell for 17 ([details](../docs/tested-programs.md#how-well-the-checker-did)).
- `hangfind.py` was tried in Mindset_Rust 0.1.3 with MS-DOS 2.11 on `LIST`, `OPTIMIZE`, GEM and eight other programs, two of which did not hang. What it found is in the [list of tested programs](../docs/tested-programs.md). `nomouse.asm` was tried with GEM only.
- `guard.asm` was tried in Mindset_Rust on BIOS 1.07 with GEM, 11 commands of MS-DOS 4, `KEYBUK`, `PRINT` of MS-DOS 2.11, the mouse driver and a test program for `INT 29h`, and with a few of these on 2.10. `INT 2Ah` was not called by any of them. The unit tests also run its code.
- `mouse.asm` was run in Mindset_Rust under MS-DOS 2.11 on BIOS 1.07 and 2.10. In GEM 1.2 the pointer moved, menus opened, a double-click opened a disk, a window was dragged, a program was started and came back, and *Quit* ended GEM. A small test program and `MOUSE1.COM`, an old test for Microsoft's driver, showed the right positions, clicks, events and pointers. The mouse was tried in both sockets, also with a joystick in the other. The unit tests run the driver in a small imitation of the processor. No other PC program was tried. A few letters typed while the mouse was moving got lost, but the same ones without the driver. It has **not** been run on a real Mindset or with a real mouse.
- `gemdrv.asm` was run in Mindset_Rust under MS-DOS 2.11 with GEM 1.2 for Tandy computers. On BIOS 1.07 (256 KB) and 2.10 (512 KB), all three drivers showed the desktop, menus and windows, and followed the mouse. *Quit* came back to MS-DOS, and GEM then started a second time. A test program called the drawing functions directly and its pictures were checked by eye. When the driver was made faster, those pictures stayed the same dot for dot, and so did about 2,000 random calls. The unit tests run the driver in a small imitation of the processor. No GEM program other than the desktop was tried. It was built with `yasm` only. It has **not** been run on a real Mindset.
- `unpack.py` unpacked 24 programs. Eight of them were run in Mindset_Rust before and after, and showed the same screens. For one, an unpacked version by somebody else exists: the program inside is the same.
- `bootrom.py` was tested with made-up data, not real ROMs.

Unit tests, from the repository root:

```bash
python3 -m unittest discover tools/tests
```
