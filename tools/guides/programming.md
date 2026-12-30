# Programming Helpers

[← All tools](../README.md)

Finding mistakes and slow places, BASIC programs as text, and reading machine code. Run the commands in the `tools` folder.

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

How long the graphics calls take is in the [Graphics Speed Guide](../../docs/graphics-speed.md).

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

Cable, speed, second module and Windows are as for [`transfer.py`](disks-and-cable.md#serial-file-transfer): `REMOTE 19200 2` there, `--baud 19200` here. The Mindset's half is [`examples/remote.asm`](../examples/remote.asm). For the whole path from source to cartridge, see [Developer Workflow](../../docs/developer-workflow.md).

## BASIC editor in the browser

Open `basiceditor.html` in a web browser, or choose it on the start page, `start.html`. You write a program for Mindset GW-BASIC and get it on a floppy image. It works offline, and your files stay on your computer.

| Part | What it does |
| :--- | :--- |
| Editor | Colors the program as you type. The Mindset's own words, such as `OBJECT`, are pink. `Return` at the end of a line writes the next number; `Return` on an empty line stops that |
| `Example` | Five short programs from the [Mindset BASIC Guide](../../docs/basic-guide.md), and five games: Catch, Wallball from [Your First BASIC Game](../../docs/basic-game.md), Dragon from [the second](../../docs/second-basic-game.md), Swarm from [the third](../../docs/third-basic-game.md), and Reef from [the fourth](../../docs/fourth-basic-game.md) |
| `Renumber` | Gives the lines the numbers 10, 20, 30 … and changes every `GOTO`, `GOSUB` and `THEN` to match |
| List on the right | Mistakes, while you type: see [below](#mistakes-it-finds). Click one to go there |
| `Open` | A `.BAS` program, a text, or a disk image. An image shows its `.BAS` files, and your program is then added to a copy of that disk. Pictures and levels (`.SPR`, `.PIC`, `.LVL`) go on the disk next to your program |
| `Save disk`, `Save .BAS`, `Save text` | A 360 KB image with the program on it, the program alone, or plain text |
| `Try it` | Puts the disk into drive B of the [browser emulator](../../docs/emulator-guide.md#in-the-browser) |

**To run a program you need your own BASIC disk.** Mindset BASIC is not free, so it is not here. Start MS-DOS from drive A with the BASIC disk in drive B, and type `B:` and `BASIC`. Then click `Try it` and type `RUN "B:BALL"`, with the name of your program. BASIC stays in memory, so after a change you only need `Try it` and `RUN` again.

- A disk image of BASIC must be an `.IMD` with all 41 tracks. [Why](../../docs/basic-guide.md#starting).
- An `.IMD` with copy protection can be read, but not changed. Your program then goes on a new disk.

### Mistakes it finds

The BASIC editor and `basic.py` look for the same mistakes. Some of them are fine on a PC, but not on a Mindset.

| | Examples |
| :--- | :--- |
| Lines | A line without a number, a double number, more than 255 characters, a jump to a line that does not exist |
| Words | `PRNT`, `FORI=1 TO 9` without a space, `COLOR=1`, `PCOPY` and other words that Mindset BASIC lacks |
| Pairs | A missing bracket, `FOR` without `NEXT`, `WHILE` without `WEND` |
| Numbers | `SCREEN 8`, a color that the `SCREEN` does not have, object 17 |
| Sound | `PLAY "E+"`, five voices, `SOUND` together with music that never ends |
| Joystick | `STICK(0)>100`: the Mindset gives -1, 0 or 1. `STICK(1)` without `STICK(0)`, which is the one that looks at the joystick. Port `201h` |
| Events | `ON ARRIVAL(1) GOSUB` without `ARRIVAL ON`, also for `COLLISION`, `CLIP`, `PLAY` and `TIMER` |
| Crashes | `BLOAD` to the screen [without its `POKE`](../../docs/basic-guide.md#pictures-from-a-file), and `CALL` with an [old address](../../docs/basic-guide.md#rules) |

These are hints. You can save and run the program all the same.

- **No hint does not mean no mistake.** It cannot see what a variable will contain, whether the `DATA` is enough, or whether the commas are right.
- It reads the lines in the order of their numbers, not in the order in which they run. So a hint about `CALL` or `BLOAD` can be wrong if your program jumps around a lot.

## BASIC programs

GW-BASIC saves programs in a packed form. `basic.py` turns them into text that you can edit, and back:

```bash
./basic.py saturn.bas                    # show a program
./basic.py saturn.bas -o saturn.txt      # save it as text
./basic.py game.txt                      # only look for mistakes
./basic.py game.txt -o game.bas          # a program for LOAD and RUN
```

- It knows the words that only Mindset BASIC has, such as `OBJECT` and `COLLISION`. Programs of other GW-BASICs work too, if they use no words that the Mindset lacks.
- Every line starts with its number. It reports [the same mistakes](#mistakes-it-finds) as the editor.
- Text files are UTF-8. Letters and signs that the Mindset does not have are an error.
- Programs saved with `,P` (protected) are refused.

[`examples/catch.txt`](../examples/catch.txt) is a small game. The [Mindset BASIC Guide](../../docs/basic-guide.md) explains the language.

### The BASIC cookbook disk

**[Download `basicbook.img`](https://github.com/thePublicer/mindset_computer_doc/releases/download/basic-cookbook-1.0/basicbook.img)**, or build it yourself:

```bash
./cookdisk.py --basic basicbook.img
```

This floppy has the 14 programs of the [BASIC Cookbook](../../docs/basic-cookbook.md) and a menu. You need your own BASIC disk, because [BASIC runs only from its original](../../docs/basic-guide.md#starting):

1. Start BASIC as usual.
2. Take the BASIC disk out and put this one in the same drive. BASIC stays in memory.
3. Type `RUN "MENU"`.

| Key | What it does |
| :--- | :--- |
| `Up`, `Down`, `Return`, or a letter | Run an example. A key brings you back, or what the screen says |
| `1` | Load it, so that you can read it with `LIST` and change it |
| `Esc` | Leave |

The programs are those of the cookbook page, with one difference: where they would end, they jump to line 9999, which goes back to the menu. Do not write-protect the disk, because two of them save a file.

### The BASIC games disk

**[Download `basicgames.img`](https://github.com/thePublicer/mindset_computer_doc/releases/download/basic-games-1.1/basicgames.img)**, or build it yourself:

```bash
./cookdisk.py --games basicgames.img
```

This floppy has the five BASIC games and the same menu. Start it like the cookbook disk above: BASIC first, then this disk in the same drive, then `RUN "MENU"`.

| Game | What to do | How it is made |
| :--- | :--- | :--- |
| **Catch** | Catch the apples in a basket | [Source](../examples/catch.txt) |
| **Wallball** | A ball flies back from a wall. Hit it with your paddle | [First tutorial](../../docs/basic-game.md) |
| **Dragon** | Spit fire at the bats | [Second tutorial](../../docs/second-basic-game.md) |
| **Swarm** | Shoot a swarm of bugs | [Third tutorial](../../docs/third-basic-game.md) |
| **Reef** | Steer a submarine through a cave and collect pearls | [Fourth tutorial](../../docs/fourth-basic-game.md) |

Play with a joystick or the arrow keys. The space bar fires, and `Esc` ends a game. Dragon, Swarm and Reef save the best score, so do not write-protect the disk. In the browser emulator, click `Save` at the drive to keep it.

## Disassembler

```bash
./disasm.py game.com -o game.lst
./disasm.py boot.rom --at F800:14D0 --lines 40      # part of the BIOS
./disasm.py boot.rom --refs F800:1450               # what calls this routine
./disasm.py cart.bin --base 8000:0 --entry 8000:0010
```

It reads `.com` and `.exe` files, both BIOS versions, and raw memory with `--base`. It follows the code from its starting point, including most jump tables, and lists the rest as data. Code that is only reached in other ways needs `--entry`.

[`bios_notes/`](https://github.com/thePublicer/mindset_computer_doc/tree/main/tools/bios_notes) holds names and comments for BIOS 1.07 and 2.10, but no ROM contents. Use `--notes` for a file of your own in the same format.
