# Mindset BASIC Guide

[← Back to README](../README.md)

The Mindset had its own GW-BASIC, with commands that no other GW-BASIC has: it moves sprites by itself, notices when they touch, and plays four voices. This guide shows those parts with short programs to type in. You do not need C or assembly. If you would rather build a game step by step, start with [Your First BASIC Game](basic-game.md).

It covers what is special about the Mindset. For the rest of the language, see the [manual](#see-also) or any GW-BASIC book.

---

## Starting

BASIC came on its own disk, "GW-BASIC 2.01, Version V1.01". Start MS-DOS, put the BASIC disk in a drive and type `BASIC`. It answers `Ok`.

- **"Please insert GW BASIC master diskette"**: BASIC looks for a special sector on track 40 of its original disk. Copies and disk images without that track do not start. An `.IMD` image that was made with all 41 tracks does.
- **Another GW-BASIC**, such as 3.23, also runs on a Mindset, but it is made for the IBM PC: no `OBJECT` commands, no 16-color mode, and `STICK` always gives 0.

| Type | To |
| :--- | :--- |
| `RUN` | Start the program in memory |
| `LIST` | Show it |
| `SAVE "BALL"`, `LOAD "BALL"` | Save and load it as `BALL.BAS` |
| `NEW` | Clear the memory for the next program |
| `FILES` | List the files on the disk |
| `SYSTEM` | Go back to MS-DOS |

`Ctrl`+`Break` stops a running program. If the screen is left in a strange mode, type `SCREEN 0`.

You can also write programs [on a modern computer](#writing-on-a-modern-computer), in your web browser.

---

## Screens and Colors

```basic
10 KEY OFF:SCREEN 4:CLS
20 FOR C=0 TO 15
30 LINE (C*20,20)-(C*20+15,120),C,BF
40 NEXT
50 CIRCLE (160,160),30,14:PAINT (160,160),12,14
60 LOCATE 1,1:PRINT "PRESS A KEY"
70 A$=INPUT$(1):SCREEN 0
```

The numbers are **not** those of the BIOS, and modes 3 to 6 differ from other GW-BASICs:

| `SCREEN` | Size | Colors | BIOS mode | |
| :---: | :---: | :---: | :---: | :--- |
| 0 | Text | | | |
| 1 | 320×200 | 4 | 1 | |
| 2 | 640×200 | 2 | 3 | |
| 3 | 320×200 | 2 | 0 | |
| **4** | **320×200** | **16** | **2** | Best for games on the first Mindset |
| 5 | 640×200 | 4 | 4 | |
| 6 | 320×400 | 4 | 5 | Interlaced, flickers |
| 7 | 640×400 | 2 | 6 | Interlaced, flickers |

A color number that is too high for the mode gives `Illegal function call`.

`PALETTE 1,14` shows everything drawn in color 1 as color 14. `PALETTE` alone puts all colors back.

---

## Pictures from a File

`BLOAD` brings a picture from the disk straight to the screen. The [Picture Converter](https://thepublicer.github.io/mindset_computer_doc/tools/pictures.html) makes one from any photo: `Save .PIC` writes the picture and `Save .BAS` a program that shows it, with the right colors. [How it works](../tools/guides/graphics.md#pictures-for-basic).

In your own program, these are the lines that count:

```basic
10 SCREEN 4:CLS
20 DEF SEG=&HB800:POKE &H774,1:BLOAD "PHOTO.PIC",0:DEF SEG
```

`BSAVE "PHOTO.PIC",0,32000` in place of the `POKE` and `BLOAD` saves the screen. The size depends on the mode:

| `SCREEN` | Bytes |
| :---: | :---: |
| 1, 2 | 16000 |
| 3 | 8000 |
| 4 to 7 | 32000 |

> **Without the `POKE`, BASIC hangs.** Before `BLOAD` reads, BASIC checks a byte of its own memory, but it has already switched to the memory you want to fill. So it looks at byte `774h` of the screen instead. If that is 0, as after `CLS`, it takes this for a disk error and crashes. The `POKE` puts another number there, and the picture then covers it. Clear the screen first, because byte `1D8h` must not be above `80h` either. This holds for every segment that you choose with `DEF SEG`, not only for the screen.

**A small picture** goes into an array, as `GET` would fill it, and `PUT` draws it. BASIC's own memory needs no `POKE`:

```basic
30 DEF SEG:BLOAD "SHIP.PIC",VARPTR(A%(0))
40 PUT (100,50),A%,PSET
```

The array starts with the width in bits and the height. Then come the rows, each a whole number of words.

> **`BLOAD` also hangs with some file lengths.** The length is stored in two bytes. If one of them is `1Ah` (26), BASIC takes it for the end of the file. So 26, 282 or 2842 bytes do not load. Our tools add a few bytes to such a file. If you write files with `BSAVE`, avoid these lengths: those whose remainder after division by 256 is 26, and 6656 to 6911.

---

## Objects: Sprites That Move by Themselves

You draw a picture, keep it in an array, and tell BASIC where it should go. It then moves while your program does something else, and the background stays intact.

```basic
10 KEY OFF:SCREEN 4:CLS
20 CIRCLE (10,10),9,13:PAINT (10,10),13
30 DIM OBJECT BALL%(21,21)
40 GET (0,0)-(20,20),BALL%:CLS
50 LINE (140,40)-(180,160),1,BF
60 DEF OBJECT 1 AS BALL%
70 OBJECT 1,1=20,2=100,3=300,4=100,10=100
80 ON ARRIVAL(1) GOSUB 200:ARRIVAL ON
90 ACTIVATE 1
100 IF INKEY$="" THEN 100
110 ARRIVAL OFF:DEACTIVATE:SCREEN 0:END
200 OBJECT 1,3=320-OBJECT(1,3)
210 RETURN
```

| Line | What it does |
| :--- | :--- |
| 20–40 | Draws a ball and keeps it in `BALL%`. `DIM OBJECT` takes the size in pixels. Set the `SCREEN` first: the array depends on it |
| 60 | Object 1 will look like `BALL%`. There are objects 1 to 16; higher ones are drawn on top |
| 70 | Starts at 20,100, goes to 300,100, at 100 pixels per second |
| 80, 200 | When it arrives, line 200 sends it to the other side |
| 90 | Shows it and lets it go |

You can also draw the pictures in a web browser: the [sprite editor](../tools/guides/graphics.md#sprites) saves a BASIC program like this one, with your own colors.

### The ten numbers of an object

`OBJECT 1,3=300` sets number 3 of object 1, and `OBJECT(1,3)` reads it.

| Number | Meaning | At the start |
| :---: | :--- | :---: |
| 1, 2 | Where it is now: X and Y of its center | 0, 0 |
| 3, 4 | Where it is going | 0, 0 |
| 5 | Seconds between two pictures, for [animation](#more-than-one-picture). 0 = never change | 0 |
| 6, 7 | Moves the point that counts as its center | 0, 0 |
| 8 | Which picture is shown, from 1 | 1 |
| 9 | 0 = color 0 is see-through, 1 = it is not | 0 |
| 10 | Speed, in pixels per second. 0 = stand still | 0 |

### Commands

| Command | What it does |
| :--- | :--- |
| `ACTIVATE 1,2` | Show objects and let them move. Without numbers: all |
| `DEACTIVATE 1` | Take them off the screen |
| `STOP OBJECT 1`, `START OBJECT 1` | Freeze them where they are, and go on |
| `DEF OBJECT 1` | Forget the object. You must do this before defining it again |
| `ON ARRIVAL(1) GOSUB 200` | Go to line 200 when object 1 gets there |
| `ON CLIP(1) GOSUB 200` | The same when it touches the edge of the screen |
| `ON COLLISION(1,2) GOSUB 200` | The same when objects 1 and 2 touch |

The last three also need `ARRIVAL ON`, `CLIP ON` or `COLLISION ON`. Without the numbers in brackets they react to every object.

`RUN`, `NEW` and `CLEAR` forget all objects.

### More than one picture

Give an object up to eight pictures, and set number 5:

```basic
10 KEY OFF:SCREEN 4:CLS
20 DIM OBJECT A%(21,21),B%(21,21)
30 CIRCLE (10,10),9,14:PAINT (10,10),14
40 GET (0,0)-(20,20),A%
50 LINE (10,10)-(20,4),0:LINE -(20,16),0:LINE -(10,10),0:PAINT (17,10),0,0
60 GET (0,0)-(20,20),B%:CLS
70 DEF OBJECT 1 AS A%,B%
80 OBJECT 1,1=20,2=100,3=300,4=100,5=.15,10=60
90 ACTIVATE 1
100 IF INKEY$="" THEN 100
110 DEACTIVATE:SCREEN 0
```

### Collisions

```basic
10 KEY OFF:SCREEN 4:CLS
20 DIM OBJECT A%(21,21)
30 LINE (0,0)-(20,20),9,BF
40 GET (0,0)-(20,20),A%:CLS
50 DEF OBJECT 1 AS A%:DEF OBJECT 2 AS A%
60 OBJECT 1,1=50,2=100,3=270,4=100,10=60
70 OBJECT 2,1=160,2=105
80 ON COLLISION(1,2) GOSUB 200:COLLISION ON
90 ACTIVATE
100 IF INKEY$="" THEN 100
110 COLLISION OFF:DEACTIVATE:SCREEN 0:END
200 SOUND 880,2:LOCATE 20,1:PRINT "HIT AT";OBJECT(1,1)
210 RETURN
```

> **Use odd colors.** BASIC only notices a collision where the object with the **lower number** has an odd color: 1, 3, 5, 7, 9, 11, 13 or 15. Two green (2) or red (12) objects pass through each other. We found no word about this in the parts of the manual we read. BASIC asks the graphics chip to look for pixels whose lowest bit is 1.

### Things to know

- **Handle one event at a time.** An object that has arrived keeps reporting it until it gets a new place to go, and one more report can come in just after that. In the handler, check first: `IF OBJECT(2,2)<150 THEN RETURN`.
- **Turn the events off** (`ARRIVAL OFF`) before you end the game, or they still go to your handler.
- **Do not draw or print where an object is.** BASIC keeps what is behind an object and puts it back, over your drawing.
- **To steer an object, change where it is going** (3 and 4), not where it is. To stop it, send it to where it is now.
- **Moving objects take time from your program.** Loops per second, with `STICK(0)` read in each:

| Moving objects | `SCREEN 4`, BIOS 1.07 | `SCREEN 4`, BIOS 2.10 (Mindset II) | `SCREEN 1`, both |
| :---: | :---: | :---: | :---: |
| 0 | 162 | 161 | 162 |
| 1 | 150 | **44** | 81 |
| 2 | 139 | **6.5** | 49 |
| 4 | 127 | **6.5** | 39 |

On a Mindset II, use `SCREEN 1` for games with objects. We measured this in the emulator; a real Mindset II may differ.

- **`COLLISION ON` costs time too**, even if nothing touches. It halved the speed of the main loop in [Dragon](second-basic-game.md#step-4-fire).
- **Setting an object takes about 35 ms, reading one of its numbers about 10 ms**, with four objects in motion in `SCREEN 1`. Keep in variables what you need often.

---

## Many Sprites at Once

Objects move by themselves, but two or more make a program slow on a Mindset II, and you cannot place them freely. `PUT` is slow too, and it flickers. For a game with many moving things there is a third way: a small machine program that BASIC calls. One line moves and draws up to 32 sprites.

1. Draw your pictures in the [sprite editor](https://thepublicer.github.io/mindset_computer_doc/tools/spriteeditor.html).
2. Click **For BASIC**. Under *Many sprites at once*, choose how many sprites you need.
3. Save both files, and put them on one disk with the [Disk Builder](https://thepublicer.github.io/mindset_computer_doc/tools/diskbuilder.html). Or `Open` both in the [BASIC Editor](https://thepublicer.github.io/mindset_computer_doc/tools/basiceditor.html), which puts them on its disk. The `.SPR` file holds the machine program and your pictures. The `.BAS` file is an example that moves them all.
4. In BASIC, type `RUN "FISH"`.

These lines of the example do the work:

```basic
40 DIM S(2500),T(5,N)
50 DEF SEG:BLOAD "FISH.SPR",VARPTR(S(0))
100 S=VARPTR(S(0)):CALL S(T(0,1))
```

The size of `S` depends on your pictures. Take the number from the `.BAS` file that you saved. All variables here are whole numbers (`DEFINT A-Z`).

The table `T` has six numbers for each sprite, here number `I`:

| | Meaning |
| :--- | :--- |
| `T(0,I)` | Which picture, from 1. 0 hides the sprite |
| `T(1,I)`, `T(2,I)` | Place of its upper left corner, x and y. It may be partly or completely outside the screen |
| `T(3,I)`, `T(4,I)` | How far it moves with each `CALL`, across and down. 0 leaves it to you |
| `T(5,I)` | Comes back with the number of another sprite that touches it, or 0 |

For example, a player with a joystick, and what happens when something hits it:

```basic
100 S=VARPTR(S(0)):CALL S(T(0,1))
110 T(3,1)=2*STICK(0)
120 IF T(5,1)>0 THEN PLAY "O2L32CEG":T(0,T(5,1))=0
130 GOTO 100
```

### Rules

- **Take `VARPTR` again right before each `CALL`**, as in line 100. BASIC moves its arrays when a new variable appears, and an old address crashes the Mindset.
- **`N` must be the number you chose** in the editor. `T` must be `T(5,N)`.
- **Do not draw where a sprite is.** The sprite puts the old background back later. To change the background, set `T(0,I)=0` for the sprites there and call once. Then draw, and show them again.
- **After `CLS` or a new picture**, set `T(0,I)=-1` for all sprites and call once. That forgets the old background without putting it back.
- **Touching means the boxes**, not the dots. Leave little empty space around your pictures.
- **Use the `SCREEN` that the pictures were made for.** With another one the call does nothing. The first call also sets the pictures' colors.

### How fast?

Main loops per second in the emulator, in `SCREEN 4` with sprites of 16x16 dots. The loop also reads the joystick and the clock:

| Sprites | This way | `PUT` with `XOR` |
| :---: | :---: | :---: |
| 1 | 55 | 45 |
| 4 | 29 | 19 |
| 8 | 27 | 11 |
| 16 | 14 | 6 |

The two are not equal: `PUT` drew in one color and spoiled the background. BIOS 2.10 was about as fast (53, 26 and 14 with 1, 8 and 16 sprites).

The call waits for the end of a picture and then draws from the top down, ahead of the lines that go to the monitor. It works out before which sprites would be late. Those it puts together in memory, so that only the finished piece has to be copied. That takes longer, but nothing flickers:

- Rows of 4 to 16 sprites of 16x16 dots, at different heights from the top of the screen down to line 150, were complete in all of 40 pictures in a row. So were 12 that overlapped.
- Sprites that touch are drawn together. **A long chain of them does not fit in the memory for this, and flickers**: 16 sprites in a slanting line across the whole screen were incomplete in 6 of 40 pictures.
- Crowds near the top cost speed. Let your sprites start at different heights if you need every bit of it.

These are numbers from the emulator. A real Mindset may be a little faster or slower.

How it works is explained in its source, [`basicsprite.asm`](../tools/examples/basicsprite.asm).

---

## Sound

```basic
10 PLAY "T140 O3 L4 CEG>C","O2 L2 CG","O1 L1 C"
20 SOUND 440,18,255,0:SOUND 660,18,128,1
30 PLAY "MB O3 L8 CDEFGAB>C"
40 PRINT "BASIC goes on while the music plays"
```

- **`PLAY`** takes up to **four** texts, one for each voice, which play together. The highest note is D#8 (`O6 D#`): higher ones come out at that pitch. `E+`, `B+`, `C-` and `F-` are errors, so write `F`, `C`, `B` and `E`. Notes, `O`, `L`, `T`, `P`, `<`, `>`, `MF`, `MB` work as in other GW-BASICs. New are `V0` to `V255` for the volume and `QS0` to `QS7` for [how a note fades](music-guide.md#how-a-note-fades). Each voice has its own `T`, `O`, `L` and `V`.
- **`SOUND` hz, length, volume, voice.** 18.2 is one second. The volume goes from 0 to 255 and the voice from 0 to 3. The last two can be left out. For a pause, use volume 0: `SOUND 32767` is silent on a PC, but the Mindset plays a very high note.
- **A `PLAY` right after a `SOUND` cuts it off.** BASIC goes on while the last `SOUND` plays. Add a second one with volume 0, such as `SOUND 440,1,0`: it waits for the first.
- **`ON PLAY(1) GOSUB 200`** and `PLAY ON` go to line 200 when the last note begins. Play the tune again there, and the music never stops. Use a tune for one voice: with two or more, notes were cut short, and our program ran at less than half the speed.
- **Adding notes drops the one that is playing.** So end a tune that repeats with a short rest, `P64`: then only that gets lost. The queue holds 34 notes. If a text has more, BASIC waits.
- **Do not use `SOUND` while `PLAY` runs in the background.** It waits for the music, or hangs. For a noise, use a free voice: `PLAY "","","","MB O4 L64 CE"`. The tune then skips a note.

The [Music Guide](music-guide.md) explains all letters of `PLAY` and has a tune for three voices. The [Sound Playground](../tools/guides/sound.md#tunes-for-basic) writes `PLAY` programs for you, from a MIDI file or a song. It also goes the other way, and [turns the music of a BASIC program into MIDI](../tools/guides/sound.md#music-from-a-basic-program).

---

## Joystick and Mouse

```basic
10 KEY OFF:SCREEN 4:CLS
20 LOCATE 1,1:PRINT "X";STICK(0);" Y";STICK(1);" BUTTONS";STRIG(1);STRIG(3);" "
30 IF INKEY$="" THEN 20
40 SCREEN 0
```

| Call | First joystick | Second |
| :--- | :---: | :---: |
| Left −1, right 1 | `STICK(0)` | `STICK(2)` |
| Down −1, **up 1** | `STICK(1)` | `STICK(3)` |
| Right button: −1 while pressed | `STRIG(1)` | `STRIG(5)` |
| Left button | `STRIG(3)` | `STRIG(7)` |
| Mouse instead of the joystick: movement since the last call, X and Y (down is positive) | `STICK(4)`, `STICK(5)` | `STICK(6)`, `STICK(7)` |

Read `STICK(0)` first. It reads the joystick and the mouse, and the others give what it found. This differs from an IBM PC, where `STICK` gives numbers up to about 200.

---

## A Complete Game

[`catch.txt`](../tools/examples/catch.txt) is a small game in about 70 lines: catch falling apples with a basket. It uses everything above. Turn it into a program with:

```bash
tools/basic.py tools/examples/catch.txt -o catch.bas
```

Copy it to a disk, and start it in BASIC with `RUN "CATCH"`. It is made for the first Mindset. On a Mindset II the basket reacts slowly, for the reason above.

[Your First BASIC Game](basic-game.md) builds another one, Wallball, and [Your Second BASIC Game](second-basic-game.md) a bigger one, Dragon. [Your Third BASIC Game](third-basic-game.md), Swarm, uses the fast sprites, and [Your Fourth BASIC Game](fourth-basic-game.md), Reef, scrolls through a cave. All four are equally good on both machines.

BASIC's own disk has two more examples from Mindset: `AT.BAS` and `SATURN.BAS`.

---

## Writing on a Modern Computer

The [BASIC Editor](https://thepublicer.github.io/mindset_computer_doc/tools/basiceditor.html) runs in your web browser. It has the programs of this page as examples, and saves yours on a floppy image. [How it works](../tools/guides/programming.md#basic-editor-in-the-browser).

**On the command line:** BASIC saves programs in a packed form that a text editor cannot read. [`basic.py`](../tools/guides/programming.md#basic-programs) turns them into text and back:

```bash
tools/basic.py saturn.bas -o saturn.txt
tools/basic.py mygame.txt -o mygame.bas
tools/makedisk.py create mygame.img mygame.bas
```

Or send them over a [serial cable](../tools/guides/disks-and-cable.md#serial-file-transfer).

BASIC can also load plain text, and saves it with `SAVE "NAME",A`. Lines must then end the MS-DOS way, with CR and LF. A file from a Mac or Linux without the CR gives `Line buffer overflow`.

---

## Calling the BIOS

What BASIC cannot do, a few bytes of machine code can. This follows an example from Mindset, `GENLOCK.BAS`, and switches the display to interlaced (`INT EEh`, `AH`=06h):

```basic
10 SCREEN 2:CLS:PRINT "INTERLACED"
20 DIM CODE%(3)
30 CODE%(0)=&H4B8:CODE%(1)=&HCD06:CODE%(2)=&HCBEE
40 ADR%=VARPTR(CODE%(0)):CALL ADR%
50 A$=INPUT$(1):SCREEN 0
```

The numbers are the bytes `B8 04 06 CD EE CB`: `mov ax,0604h`, `int 0EEh`, `retf`. The cookbook has another example: [any of the 512 colors](basic-cookbook.md#your-own-colors). Ask for `VARPTR` right before `CALL`, since new variables can move the array. The [BIOS Reference](bios-reference.md) lists all calls.

---

## What Has Been Tested

- All programs on this page were run in Mindset_Rust with Mindset GW-BASIC 2.01, on BIOS 1.07 and 2.10. The game was also tried by a copy that plays by itself.
- We also checked in the emulator, on BIOS 1.07: all `SCREEN` modes, 16 objects, eight pictures, stopping and starting, arrivals, edges and collisions, four voices, both joysticks, and the mouse.
- `BLOAD` was tried in all seven modes. Why it hangs without the `POKE` comes from a trace of BASIC 2.01 in the emulator and from its code. The bad lengths were found by trying files of about 20 lengths.
- *Many Sprites at Once*: tried in all seven modes on BIOS 1.07, and in `SCREEN 4` and `7` on 2.10, with 1 to 16 sprites. We checked all edges, touching, the background, and drawing with BASIC afterwards. In all seven modes, 60 random moves with jumps and overlaps left exactly the same picture as an older, simpler version of the machine program. The joystick example moved a sprite left and right, and what it touched disappeared.
- **Nothing was run on a real Mindset.** The rule about odd colors fits BASIC's own code and the chip's description, but we only saw it in the emulator.

---

## See Also

- [Printing Guide](printing-guide.md#basic): `LPRINT`, and a picture on paper
- [Start Here: BASIC](basic-start.md): all guides and tools for BASIC, in order
- The *Mindset GW-BASIC Reference Manual* (1984), `100213-001`, on [Bitsavers](resources-and-preservation.md) and in the [Internet Archive](https://archive.org/details/bitsavers_mindset100nceManual1984_12461824)
- [Your First BASIC Game](basic-game.md): Wallball, built step by step
- [Your Second BASIC Game](second-basic-game.md): Dragon, with music and a best score
- [Your Third BASIC Game](third-basic-game.md): Swarm, with ten fast sprites
- [Scrolling Levels in BASIC](basic-scrolling.md): a level larger than the screen, with fast sprites on top
- [Your Fourth BASIC Game](fourth-basic-game.md): Reef, with a level that scrolls
- [The BASIC games disk](../tools/guides/programming.md#the-basic-games-disk): all five games with a menu
- [BASIC Cookbook](basic-cookbook.md): short programs to copy into your own
- [Your First Game](first-game.md): the next step, in assembly
- [C Starter Kit](c-starter-kit.md)
