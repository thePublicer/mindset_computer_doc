# PC Compatibility Guide

[← Back to README](../README.md)

Which IBM PC programs run on a Mindset, why others fail, and how to write one program that works on both. Sources are the *Software Developer's Guide*, the BIOS code of versions **1.07** (M1001) and **2.10** (Mindset II), and small test programs in the [Mindset_Rust](https://github.com/thePublicer/Mindset_Rust) emulator ([what was tested](#what-has-been-tested)).

---

## The Short Version

A Mindset runs MS-DOS, has the PC's BIOS calls and even answers many of the PC's hardware ports. It is not a PC inside, though: other chips do the work, and the BIOS imitates the PC's.

| A program that uses… | Works? | Watch out for |
| :--- | :---: | :--- |
| MS-DOS calls (`INT 21h`) | Yes | |
| PC BIOS calls (`INT 10h`, `13h`, `16h`, `1Ah`…) | Yes | Fewer text pages; functions newer than 1984 do nothing |
| Text written straight to `B800:0000` | Yes | Two colors only |
| CGA graphics, 320×200×4 and 640×200×2 | Yes | |
| CGA colors and modes set through ports | Yes | |
| The keyboard interrupt and port `60h` | Yes | Joystick and mouse data arrive there too |
| The timer interrupt at a faster rate | Mostly | The first tick can be up to a second late |
| The speaker | Yes | About 1.5% flat |
| Waiting for the screen's retrace on port `3DAh` | **Misleading** | Returns at once, so games may run too fast |
| Its own handlers on interrupts `0Ah`–`0Fh` | **No** | The Mindset needs these itself, `0Fh` for the keyboard ([example](#why-flight-simulator-does-not-run)) |
| The PC joystick port `201h` | **No** | Always reads the same |
| Reading the timer (`40h`), interrupt mask (`21h`) | **No** | Reads 0; the mask does nothing |
| Monochrome (MDA, Hercules), EGA, VGA | **No** | Needs the CGA version of a program |
| Copy protection | It depends | Not tested |

Period sources put it at about 80% of PC programs of the time ([Mindset II](mindset-ii.md)). The [list of tested programs](tested-programs.md) shows what about 100 of them did, and what [owners reported in 1985](software-catalog.md#what-owners-reported).

## If a PC Program Will Not Run

[`pccheck.py`](../tools/guides/pc-programs.md#pc-program-checker) looks through a program or a disk for the problems on this page before you try it. The [PC Program Checker](https://thepublicer.github.io/mindset_computer_doc/tools/pcchecker.html) does the same in your web browser. [Running PC Software](running-pc-software.md) leads through all of this step by step, with a start-up disk that does the first points for you. If the program does not run, try these in order:

1. **"I need an 80x25 display"**, or text in the wrong place: both BIOS versions always report a 40-column screen in the equipment word (`INT 11h`), even in 80 columns. Mindset's `UTILS` disk has a small program for it, `SETEQUIP`. Its notes name *PFS: Proof* as a program that needs it. Type `MODE 80` first, then `SETEQUIP`.
2. **Garbage or a blank screen after a Mindset program**: go back to a PC text mode with `MODE 80`, or `IBM80` from the same disk.
3. **It offers a choice of display**: pick *Color/Graphics Adapter*, never monochrome or EGA. If colored text is hard to read, look for a black-and-white option.
4. **Keys go wrong when you touch the mouse or joystick**: unplug them, or use a BIOS with the [`joystick` patch](../tools/guides/bios-and-testing.md#bios).
5. **It wants a joystick**: use the keyboard. The PC joystick port is not imitated.
6. **It wants a mouse driver**: our [`MOUSE.COM`](../tools/guides/pc-programs.md#mouse-driver-for-pc-programs) answers `INT 33h` with the Mindset's own mouse. `MNDKBMSE.SYS`, `MSMOUSE` and `VPMOUSE` are on some utility disks. The last two of these turn mouse movement into cursor keys.
7. **A game that starts from its own disk ignores the keyboard or hangs**: try the [PC game loader](../tools/guides/pc-programs.md#pc-game-loader). For one that runs under MS-DOS, there is [`PCGAME`](../tools/guides/pc-programs.md#games-that-run-under-ms-dos). The [`ports` patch](../tools/guides/bios-and-testing.md#bios) for the BIOS helps other programs that hang when they use PC ports.
8. **"Incorrect DOS version", or a DOS command that hangs**: it belongs to another version of DOS. Use the one from your Mindset's DOS disk. [`GUARD`](../tools/guides/pc-programs.md#guard-for-empty-interrupts) turns such a hang into the message.
9. **It does nothing in an emulator**: PC port reads need the NMI that Mindset_Rust has had since December 2026 ([details](bios-reference.md#emulated-ibm-pc-ports)).

A Mindset without the Expansion Unit does not imitate PC ports at all: the BIOS turns that on only if it finds a floppy drive.

## What Is Different

### Text

| | IBM CGA | Mindset |
| :--- | :--- | :--- |
| Colors | 16 and 8 | 2 |
| Pages in 80 / 40 columns | 4 / 8 | 2 / 4 |
| Cursor | A block of any height | Any shape (`INT EEh`, `AH=05h`) |

Text goes to `B800:0000` as pairs of character and attribute, as on a PC. The BIOS draws it into pixels during each vertical blank, so there is no "snow".

The attribute gives only three looks:

| Attribute | Looks like |
| :--- | :--- |
| Black on a colored background (`10h`, `70h`…) | Black on white |
| Everything else (`07h`, `1Eh`, `4Eh`…) | White on black |
| Bit 7 set | Blinks |

So bright, underlined and colored text all look the same. **Black on black (`00h`) is visible**, which gives away hidden text such as passwords. `INT EFh`, `AH=0Ah` can replace the black and the white with other colors for the whole screen.

There is only 16 KB of text memory and no monochrome card. Setting mode 7 (or an EGA mode such as `0Dh`) leaves you in the mode you were in.

### Graphics

Modes 4, 5 and 6 have the CGA's layout: even lines at `B800:0000`, odd lines at `B800:2000`. Port `3D9h` sets the palette, bright colors, background and border. Port `3D8h` changes the mode, and `INT 10h`, `AH=0Bh` works too.

As on a CGA, a program that enters 640×200 through port `3D8h` alone sees nothing until it also writes a color to `3D9h`.

Not imitated: other CRT controller registers than the cursor shape (`0Ah`, `0Bh`) and the cursor position (`0Eh`, `0Fh`). Tricks such as 160×100 in 16 colors or hardware scrolling need those, so they will not work.

### Ports

Any access to a port below `8000h` is caught and the BIOS answers for the missing chip ([full list](bios-reference.md#emulated-ibm-pc-ports)). Three things follow:

- **It is slow.** One read takes about a quarter of a millisecond, some hundred times longer than on a PC. A program that checks port `3DAh` before every character, to avoid snow, crawls.
- **Unknown ports read as 0**, and writes to them do nothing. That goes for `20h`, `21h`, `40h`, `42h`, `62h`, the monochrome card's `3B4h` and `3BAh`, and the EGA's `3C0h`. Reads must be bytes: `in ax,dx` gave 0 even on ports that work.
- **`3DAh` only pretends.** Every second read returns `09h` ("retrace now") and the others `00h`. No program hangs waiting for the retrace, but none is slowed down by it either.

### Timer

The clock interrupt `INT 08h` and the program hook `INT 1Ch` come 18.2 times a second, and the count at `0040:006C` is right. Writing to ports `43h` and `40h` changes the rate as on a PC. Requests for 72.8 and 1000 a second gave those rates.

One difference: after changing to a **shorter** time the first tick can be up to a second late. The 80186's timer counts up and only stops at an exact match. If it is already past the new limit, it has to go all the way round first. From then on the rate is right.

### Keyboard

`INT 16h` and the scan codes are the PC's. A program can also take over `INT 09h`, read port `60h` and finish with `out 20h,20h`: key presses and releases arrive as on a PC.

- Joystick and mouse movement arrives there as well, as a `6xh` byte with four more behind it. See [the BIOS reference](bios-reference.md#key-ibm-pc-compatibility-differences).
- There is no `Num Lock`. `Ctrl+Pause` replaces `Ctrl+Num Lock`, and `Alt+Reset` does what `Ctrl+Alt+Del` does.
- `Start` and `Pause` are extra keys with the extended codes 133 and 134.
- `Shift` does not turn small letters on while `Caps Lock` is set.

### Sound

A tone made with timer 2 (ports `43h`, `42h`, `61h`) plays on the sound chip as a square wave. A request for 440 Hz gave 433 Hz. Switching the speaker by hand with bit 1 of port `61h` also makes a sound, but each switch costs a slow port write. Digitized speech will probably play too slowly.

### Processor and Memory

The 80186 at 6 MHz runs PC code without changes and faster than the PC's 8088. Norton's `SI` says 5.1 times as fast, but that figure is mostly about multiplication and division. Expect real programs to gain less, and expect loops that count time to run short. The [Processor Speed Guide](processor-speed.md) has the clocks for each kind of instruction.

- `shl ax,cl` uses only the lowest 5 bits of `CL`: a shift by 33 is a shift by 1. The 8088 does all 33.
- `INT 05h` is Print Screen, but a failing `BOUND` instruction calls it as well.
- `INT 0Ah` to `0Fh` belong to the Mindset's own hardware: `0Ah` refreshes the memory, `0Ch` answers PC ports, `0Dh` and `0Eh` come from the screen, and `0Fh` brings the keyboard. A PC program that takes over one of them, for a serial port or just to be tidy, disturbs the machine.
- The PC's DMA controller, interrupt controller mask and real timer chip do not exist.
- The byte at `FFFF:000E` that tells PC models apart is `FFh`, "original PC", in BIOS 1.07. In 2.10 it is `08h`, which no PC used.
- The 8×8 font is at `F000:FA6E`, as on a PC.
- **Memory:** after MS-DOS 2.11 has started, 223 KB are free with 256 KB and 479 KB with 512 KB. AutoCAD 2.62 says "Program too big to fit in memory" on the first and starts on the second.
- **No instructions of the 286 or 386**, no protected mode, and no math coprocessor.
- **GEM needs help.** GEM 1.2 hangs without the right picture driver and without a mouse driver. With [our screen driver](gem-guide.md), which also reads the mouse, it works. It also uses `INT EFh` for its own calls, which is where the Mindset has its graphics.
- **The number of columns** at `0040:004A` takes two bytes on a PC. BIOS 1.07 keeps the Mindset screen mode in the second one, so a program that reads both counts far too many: `LIST` 5 draws garbled text. BIOS 2.10 puts a 0 there, and the [`columns` patch](../tools/guides/bios-and-testing.md#bios) does the same for 1.07.
- **Interrupts without an owner:** MS-DOS 2.11 leaves `INT 29h`, `2Ah`, `2Fh` and `33h` (mouse) empty. A program that calls one without looking first hangs. [`GUARD`](../tools/guides/pc-programs.md#guard-for-empty-interrupts) answers them, and for the mouse there is [a driver](../tools/guides/pc-programs.md#mouse-driver-for-pc-programs).

## Why Flight Simulator Does Not Run

*Microsoft Flight Simulator* was a well-known test for PC clones in the 1980s, and the Mindset failed it: [Wikipedia](https://en.wikipedia.org/wiki/Mindset_(computer)) names it among the roughly 20% of PC software that was shut out. We ran version 2.1 (1984) in the Mindset_Rust emulator to see why.

**It takes the keyboard away from the Mindset.** The game starts from its own disk, without MS-DOS, and sets up the machine for itself. Among other things it puts an empty handler on interrupt `0Fh`:

| Interrupt `0Fh` | IBM PC | Mindset |
| :--- | :--- | :--- |
| What it is for | The printer line, almost never used | The System MCU, which delivers every key |
| After the game replaces it | Nothing changes | No key arrives any more |

On a PC this is harmless tidying up. On a Mindset the title screen appears, with the cockpit below it, and asks `WHAT DISPLAY ARE YOU USING?` Then it waits forever for an answer. The first key press even stops the clock, because the empty handler never tells the interrupt controller that it is finished.

To make sure, we ran the game again and put back only that one vector. Now the keys worked, the menus went by, and on BIOS 1.07 the game drew the runway and Chicago's skyline.

**Then it loses the timer.** The next problem comes while the game loads its scenery:

1. The Mindset imitates PC ports with the help of a DMA channel, and the floppy drive uses the same channel. During a disk read, the BIOS lends it to the drive.
2. The game has its own timer interrupt handler, which ends by writing to port `20h`, as on a PC: "I am finished".
3. If the timer ticks in the middle of a disk read, nobody sees that write. The machine believes the handler is still busy and never lets the timer interrupt again.

On BIOS 1.07 the view and the compass go on moving, but the game's clock and everything else that follows the timer stand still.

**With a working timer, it hangs.** Two flaws of the BIOS then show up:

- **One port at a time.** While the BIOS imitates a port it lets other interrupts in. If the game's timer or keyboard handler uses a port just then, the BIOS looks for the second request in the wrong place, does not find it and never clears it. The same interrupt then comes back forever. Both BIOS versions do this.
- **Changing the screen mode through port `3D8h` on BIOS 2.10.** The BIOS waits for a screen interrupt while it is still busy with the interrupt for ports, which holds the screen's back. That is why version 2.1 stops there with a black screen.

An earlier version of this page blamed that black screen on the timer. That was wrong.

The later version 2.12 (1985, for Tandy computers) has the same trouble with the keyboard, the timer and the ports.

What was *not* the problem:

- **Graphics.** It writes CGA pictures straight to memory, and they came out right.
- **The unusual disk.** After the first track it uses 1024-byte sectors numbered from 101, which MS-DOS cannot read. But it loads them through `INT 13h` with its own disk table, and the Mindset's BIOS uses that table as a PC does. Both BIOS versions read the disk.

Other games fail for the same kind of reason. Those that start from their own disk are the most likely to, because they treat the whole machine as theirs. A program that leaves interrupts `0Ah` to `0Fh` alone and goes easy on the ports has a much better chance.

### Making It Work

[`gameloader.py`](../tools/guides/pc-programs.md#pc-game-loader) puts a small loader in front of the game. The [PC Game Loader](https://thepublicer.github.io/mindset_computer_doc/tools/gameloader.html) does the same in your web browser. The loader stays at the top of memory and does four things:

- puts the Mindset's own interrupt vectors back, once a frame and before every disk operation;
- finishes the timer interrupt itself after the game's handler;
- makes the timer, the keyboard and other port writes wait while the BIOS imitates a port, but lets the screen's interrupts through;
- makes keys wait during a disk operation.

With it, Flight Simulator 2.1 and 2.12 reach the runway on both BIOS versions with the clock running, and version 2.1 took off and flew past Chicago. Some dots can stay in the bottom lines of the instrument panel, which also happened without the loader.

### Games That Run Under MS-DOS

Two DOS games hang for similar reasons, and [`PCGAME`](../tools/guides/pc-programs.md#games-that-run-under-ms-dos) helps both:

- **Planet X3** has its own timer handler. In our test the timer stopped while the game was loading, and it waited for the next tick forever. That is probably the same fault as in Flight Simulator.
- **Prince of Persia** uses a PC port while the BIOS is still busy with another one, and the BIOS never returns. It also puts two timer handlers on top of each other: one counts the waiting time, the other plays the sound and passes some of its ticks on. A helper has to keep that chain, or the game waits forever.

The `ports` patch for the BIOS alone was not enough for Prince of Persia: it stopped while it drew the title.

## Writing for Both

- Use DOS and BIOS calls for everything that does not have to be fast, and write only to screen memory directly.
- Stay with CGA modes, and check every screen in black and white.
- Keep time with `INT 1Ch` or the count at `0040:006C`. Do not use `3DAh` or a counted loop.
- Offer the keyboard as an alternative to the joystick.
- Set a mode with `INT 10h` rather than by port.
- Leave interrupts `0Ah` to `0Fh` alone.

To use the Mindset's own graphics when they are there, look for its BIOS first. `INT EFh` and `INT EEh` point into the ROM on a Mindset, at `F800h` or `F000h`, and nowhere useful on a PC:

```asm
; Returns with the carry flag clear on a Mindset, set on anything else.
is_mindset:
        push    es
        push    ax
        xor     ax,ax
        mov     es,ax
        mov     ax,[es:0EFh*4+2]        ; segment of INT EFh
        cmp     ax,0F800h               ; BIOS 1.07
        je      .same
        cmp     ax,0F000h               ; BIOS 2.10
        jne     .no
.same:  cmp     ax,[es:0EEh*4+2]        ; INT EEh must be in the same ROM
        jne     .no
        cmp     word [es:0EFh*4],0      ; and not an empty vector
        je      .no
        clc
        jmp     .done
.no:    stc
.done:  pop     ax
        pop     es
        ret
```

A program that has hooked one of these two interrupts hides the Mindset from this test. On a PC it has not been tried.

For the native graphics after that, see [Your First Game](first-game.md) and the [Programming Guide](programming-guide.md).

## What Has Been Tested

In Mindset_Rust, with both BIOS versions unless noted:

- **PC programs under MS-DOS 2.11**: about 100, listed with their results in [Tested PC Programs](tested-programs.md). They were not chosen at random, so they say nothing about the 80% figure.
- **Flight Simulator 2.1 and 2.12**: loaded from their disk images in Mindset_Rust, on both BIOS versions, up to the first question. This needs a Mindset_Rust that supports 1024-byte sectors. What happens with the keyboard vector put back was tried with a small test program around the emulator. 2.12 was tried only in its Tandy version.
- **The same two with the game loader**, on both BIOS versions: from a changed copy of the disk, from the start-up disk and from the cartridge. Random keys during loading and flight did not hang them. The take-off was flown with 2.1 only.
- **Planet X3 and Prince of Persia with `PCGAME`**, on both BIOS versions. What was played is in the [list](tested-programs.md#games-and-pictures).
- **Test programs of our own**: the text attributes, CGA pictures written straight to memory, palettes and modes set by port, the ports named above, the timer rates, a keyboard handler that never calls the BIOS, the speaker, the shift by 33, and `is_mindset`.
- The time for a port read was measured on 1.07; on 2.10 it was about a third longer. It is only as good as the emulator's timing.

From reading the BIOS code or the manual, not tested: the missing CRT controller registers, the BIOS leaving the ports alone without a floppy drive, `INT 0Bh`/`0Ch` conflicts, `Num Lock` and the other keyboard differences, the mouse drivers, and serial and printer ports. **Nothing here was tried on a real Mindset or a real PC.** Statements about the PC come from its published documentation.

---

## See Also

- [Running PC Software](running-pc-software.md)
- [Troubleshooting](troubleshooting.md)
- [Tested PC Programs](tested-programs.md)
- [ROM BIOS Reference](bios-reference.md): the PC and Mindset calls, and the list of imitated ports
- [Hardware Architecture](hardware-architecture.md): the I/O trap itself
- [Programming Guide](programming-guide.md)
- [Tools](../tools/README.md): `biospatch.py` for the `joystick`, `ports` and `columns` patches, `makedisk.py` to put PC files on a disk image
