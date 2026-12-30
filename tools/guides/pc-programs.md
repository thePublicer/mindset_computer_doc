# PC Programs

[← All tools](../README.md)

Checking PC programs, finding out why they hang, and drivers that help them. Run the commands in the `tools` folder.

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
| needs help: try it with PCGAME | Everything serious that was found is something that [`PCGAME`](#games-that-run-under-ms-dos) can help with. It probably does not run alone |
| probably does not run | A serious problem in the program's code |
| starts from its own disk and needs help | A self-starting PC disk. It says whether the [game loader](#pc-game-loader) could help |
| cannot tell, it is packed | Most of the program is hidden, and nothing bad was seen in the rest |
| made for the Mindset, or knows it | It calls the Mindset's own BIOS |

Below that come the reasons, with addresses that [`disasm.py`](programming.md#disassembler) understands. The [PC Compatibility Guide](../../docs/pc-compatibility.md) explains them.

It looks for:

- hardware that the Mindset does not have or uses differently
- instructions of a 286 or 386, protected mode, Windows programs
- programs that want a newer DOS
- **memory**: how much an `.EXE` file needs just to start. MS-DOS 2.11 left 223 KB free with 256 KB of memory and 479 KB with 512 KB
- what the program itself says it needs, such as "requires DOS 3.0"

**Packed programs** hide their code. The checker undoes EXEPACK and LZEXE first. Others, such as PKLITE, it only recognizes.

### Checker in the browser

Open `pcchecker.html` in a web browser, or choose it on the start page, `start.html`. It needs no Python, gives the same answers as `pccheck.py`, and your files stay on your computer.

| Part | What it does |
| :--- | :--- |
| `Open files`, `Open folder` | `.COM`, `.EXE`, `.IMG` and `.IMD` files. You can also drop files and folders on the page. Unpack a `.ZIP` first |
| The list | One line for each program. Click it for the reasons, with links to the [PC Compatibility Guide](../../docs/pc-compatibility.md) |
| `Try it` | Puts the program on a floppy in the [browser emulator](../../docs/emulator-guide.md#in-the-browser). If it needs more files, put them on one disk with the [disk builder](disks-and-cable.md#disk-builder-in-the-browser) |
| `Copy report` | The text that `pccheck.py` would print, for an e-mail or a forum |

### How far to trust it

**Take the answer as a hint.** A program may contain code for hardware that it never uses on your machine, or work out an address in a way the checker cannot follow. It does not check for copy protection. A program may need more memory once it runs.

## Hang finder

```bash
./hangfind.py GAME.EXE --bios boot.rom --dos dos.imd
./hangfind.py LIST.COM --args notes.txt --with notes.txt --bios boot.rom --dos dos.imd
./hangfind.py GEMVDI --disk gem.img --bios boot.rom --dos dos.imd --screenshot gem.png
```

It runs the program in [Mindset_Rust](../README.md#trying-programs-in-an-emulator) without a window, and explains how it ended. You need the emulator, your own `boot.rom` and a disk that starts MS-DOS. The program and the files after `--with` go on a new disk in drive B; `--disk` uses a copy of a disk you have. For example, `MEM` of MS-DOS 4:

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

**No mouse:** a program that hangs at `INT 33h` wants a mouse driver. Give it the [one below](#mouse-driver-for-pc-programs). If you have no mouse, the guard answers that there is none. [`examples/nomouse.asm`](../examples/nomouse.asm) does only that, in 16 bytes.

### Hang finder in the browser

The [browser emulator](../../docs/emulator-guide.md#in-the-browser) has a button **Why did it stop?**. Start your program there as usual. When it no longer answers, click the button. You need no command and no second try, because the emulator always remembers the way the program took.

The answers are nearly the same as above, and `Copy` puts the text on the clipboard. These are different:

| Answer | Meaning |
| :--- | :--- |
| It hangs: the processor does not know this instruction | The program needs a 286 or 386, or your assembler made a [386 jump](../../docs/developer-workflow.md#mistakes-that-cost-time) |
| The processor has stopped | A `HLT` with interrupts switched off |
| No program is running | MS-DOS waits for a command, so the program has ended |

- It finds the program in memory by the list that MS-DOS keeps. For a cartridge or a disk that starts by itself there is no such list. Then everything outside the BIOS counts as the program.
- The last steps are the last *different* places. A step that ran a thousand times is listed once.
- **BASIC** is a program too. If your own BASIC program is in an endless loop, you see BASIC's steps, not your line. Press `Ctrl`+`Break` instead.
- After a jump into data the processor can come back to real code by chance. Then the answer is about the place where it is now.

## Guard for empty interrupts

```bash
yasm -f bin examples/guard.asm -o guard.com          # nasm works too
./makedisk.py create guard.img guard.com
```

PC programs call some interrupts that MS-DOS 2.11 leaves empty. The processor then runs off into nowhere and the Mindset hangs. [`examples/guard.asm`](../examples/guard.asm) gives them an answer. Type `GUARD` once, before the program. It stays in memory until you restart and takes about 300 bytes.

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

[`examples/mouse.asm`](../examples/mouse.asm) lets PC programs under MS-DOS 2.11 use the Mindset's own mouse. Type `MOUSE` once, before the program. It stays in memory until you restart and takes 2.4 KB. With it, [GEM 1.2](../../docs/gem-guide.md) can be used.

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
- **It stops working** while a program has the timer interrupt for itself, or takes over the keyboard interrupt `INT 09h` without calling the BIOS. The [`joystick` patch](bios-and-testing.md#bios) should help with the second.
- **Not there:** the blinking cursor as a pointer (function `0Ah` with `BX=1` gives the usual block), a light pen, and functions above `0Fh`. They change nothing.
- It cannot tell whether a mouse is plugged in, and always says yes.
- **Keys can get lost** if you type while the mouse moves without a rest. That is [the keyboard's own fault](../../docs/peripherals-and-storage.md#mouse--joystick-interfaces), and it happens without the driver too.

## Screen driver for GEM

```bash
yasm -f bin -D LINES=200 examples/gemdrv.asm -o MINDC200.SYS
yasm -f bin -D LINES=400 examples/gemdrv.asm -o MINDM400.SYS
yasm -f bin -D WIDTH=320 examples/gemdrv.asm -o MINDC320.SYS
yasm -f bin -D LINES=400 -D DEEP=2 examples/gemdrv.asm -o MINDC400.SYS
```

[`examples/gemdrv.asm`](../examples/gemdrv.asm) is a driver that lets [GEM 1.2](../../docs/gem-guide.md) use the Mindset's own graphics and mouse. One source makes four drivers:

| Driver | Screen | Size |
| :--- | :--- | :--- |
| `MINDC200.SYS` | 640×200, 4 colors: white, black, red and green | 30 KB |
| `MINDM400.SYS` | 640×400, black and white, interlaced | 32 KB |
| `MINDC320.SYS` | 320×200, 16 colors | 32 KB |
| `MINDC400.SYS` | 640×400, 4 colors, interlaced. **Mindset II only** | 33 KB |

GEM reads the driver's name from `ASSIGN.SYS`. The [guide](../../docs/gem-guide.md) shows how.

- **The mouse is built in.** The driver reads it 60 times a second, in either socket. You do not need `MOUSE.COM`. If it is loaded all the same, the driver asks it instead, because two programs cannot share the mouse.
- **What it draws:** lines, wide lines and markers, filled shapes, circles and arcs, 24 patterns and 12 hatches, a program's own patterns, also in several colors, two sizes of letters, all of GEM's text effects, text turned by 90 degrees, and copies of pictures. GEM can load more fonts.
- **Programs can change the colors** with GEM's own call.
- **Your own version of the letters:** the big ones come from the BIOS. The small ones are in the source, one line of numbers for each pair.

**Limits**

- Text that comes out taller than 45 lines is cut off after part of the screen's width, because the driver keeps its buffers small.
- With 320×200, GEM's dialogs are wider than the screen and lose their edges. They were made for 640 dots.
- With 2 colors, a program that draws in red or green gets black.
- `MINDC400` needs BIOS 2.10. On an older Mindset it says so and returns to MS-DOS.
- `MINDC400` in the emulator needs Mindset_Rust 0.1.7 or later. Older versions do not know the [port that this mode uses](../../docs/graphics-vdp-gcp.md#640400-with-4-colors-on-the-mindset-ii). They show every second line twice and leave out the others.
- It leaves out two of GEM's drawing calls, *contour fill* and *cell array*. GEM Paint uses neither: it fills shapes itself.
- A program can change a picture between GEM's form and the screen's form in place, up to 128 KB. With 16 colors, a whole page of GEM Paint takes several seconds.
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

`MINDC400` has the most dots to draw. On BIOS 2.10 the whole screen in a pattern took 71 ms, 20 big letters 8 to 11 ms, the circle 62 ms, the slanted line 3.1 ms, and the 200×100 dots 15 ms. The other drivers were about as fast there as in the table.

The graphics chip moves larger parts of the screen, such as a window that you drag. The processor draws everything else. Bold, slanted, outlined, turned or double-size letters, the small letters and loaded fonts take longer than the plain big ones.

## Unpacking PC programs

```bash
./unpack.py GAME.EXE -o GAME2.EXE
```

Useful before [disassembling](programming.md#disassembler) an old program: packed with EXEPACK or LZEXE, it would show only the part that unpacks the rest. The new file runs like the old one but is bigger. A program that checks its own file may refuse to run.

## PC game loader

```bash
./gameloader.py patch FS2.IMD -o fs2-mindset.imd   # a copy of the game disk that starts by itself
./gameloader.py boot loader.img                    # a start-up disk, used with the game's own disk
./gameloader.py boot loader.bin                    # the same as a cartridge
./gameloader.py dos PCGAME.COM                     # for games that run under MS-DOS
```

For PC games that ignore the keyboard or hang. The first three are for games that start from their own disk, and the last is for [games that run under MS-DOS](#games-that-run-under-ms-dos). [Why Flight Simulator Does Not Run](../../docs/pc-compatibility.md#why-flight-simulator-does-not-run) explains what goes wrong and what the loader does about it.

- **`patch`** never changes the file you give it. The copy has one extra sector on the first track, so it has to be an `.imd` file.
- **`boot`** is for an unchanged game disk. Start the Mindset from it, change disks when it asks, and press a key.
- The loader knows no particular game. Of those that start from their own disk, only Flight Simulator 2.1 and the Tandy version of 2.12 were tried. **An IBM PC version of 2.12 was not tested**, for lack of a disk.
- In Flight Simulator, `F2` and `F4` open the throttle.
- It takes 1 KB at the top of memory. A game that uses all the memory without asking would overwrite it.
- It does not help with a joystick, EGA graphics or copy protection.
- No game is included. The loader is [`examples/pcload.asm`](../examples/pcload.asm).

### Games that run under MS-DOS

Put `PCGAME.COM` on the game's disk and type it before the game's name:

```
PCGAME PX3
PCGAME PRINCE CGA
```

It starts the game, keeps the same faults away while it runs, and puts everything back when it ends. It also does the work of [`GUARD`](#guard-for-empty-interrupts), so you do not need both.

| Game | Without `PCGAME` | With it |
| :--- | :--- | :--- |
| Planet X3, 360 KB version | Hangs before the title | Can be played. Choose *CGA 320x200 / 4-color* and *PC Speaker* |
| Prince of Persia | Hangs on a black screen | Can be played with 512 KB of memory |
| Donkey Kong (1983) | Can be played | The same |

- Try a game without it first. Many do not need it.
- It needs about 2 KB of memory. A game that asks for a sound card or VGA graphics still does not get them.
- [`pccheck.py`](#pc-program-checker) says "needs help: try it with PCGAME" when it sees that a game takes over the Mindset's interrupts. It cannot look into a packed game such as Planet X3. If one of those hangs, try `PCGAME` as well.
- The source is [`examples/pcgame.asm`](../examples/pcgame.asm).

#### Prince of Persia on one floppy

The whole game is too big for a 360 KB floppy. With CGA graphics and the PC speaker it does not need everything. Leave out the files whose names begin with `DIGISND`, `MIDISND`, `VDUNGEON`, `VPALACE` or `INSTALL`:

```bash
./gameloader.py dos PCGAME.COM
./makedisk.py create prince.img PCGAME.COM PRINCE.EXE PRINCE.DAT KID.DAT LEVELS.DAT TITLE.DAT PV.DAT FAT.DAT \
    SKEL.DAT SHADOW.DAT VIZIER.DAT GUARD.DAT GUARD1.DAT GUARD2.DAT CDUNGEON.DAT CPALACE.DAT EDUNGEON.DAT \
    EPALACE.DAT IBM_SND1.DAT IBM_SND2.DAT
```

In MS-DOS, go to the game's drive before you type `PCGAME PRINCE CGA`: it looks for its files there. We played only in the first level, so a later one may ask for a file that is missing.

### Game loader in the browser

Open `gameloader.html` in a web browser, or choose it on the start page, `start.html`. It makes the same files as `gameloader.py`, and your game stays on your computer.

1. Click `Open game disk` and choose the image, or drop it on the page.
2. Read the notes, such as that the disk is too big for a Mindset.
3. `Save disk` saves the changed copy as an `.imd` file. `Try it` starts it in the [browser emulator](../../docs/emulator-guide.md#in-the-browser).

`Save start-up disk` and `Save cartridge` are for a game disk that you do not want to change. `Save PCGAME.COM` is for [games that run under MS-DOS](#games-that-run-under-ms-dos).
