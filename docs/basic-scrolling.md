# Scrolling Levels in BASIC

[← Back to README](../README.md)

This page shows how a program in the Mindset's own BASIC scrolls through a level that is much larger than the screen, with sprites on top. One line of BASIC does it, sideways, up and down. You draw the level in your web browser.

New to BASIC on the Mindset? See [Start Here: BASIC](basic-start.md) first.

![A level that scrolls in Mindset BASIC](images/basic-scrolling.png)

---

## Make a Level

1. Open the [Level Editor](https://thepublicer.github.io/mindset_computer_doc/tools/leveleditor.html). It starts with a sample level. Draw your own, or change this one ([how](../tools/guides/graphics.md#levels)).
2. Click `For BASIC`.
3. Choose how many lines of the level can be seen, and at which line of the screen they begin. 128 and 24 are a good start.
4. If you want sprites, click `Open sprites` and pick a project that you saved in the [Sprite Editor](https://thepublicer.github.io/mindset_computer_doc/tools/spriteeditor.html). It must be for 320x200 in 16 colors.
5. Give the level a name, for example `HILLS`. Click `Save .LVL` and `Save .BAS`.

Then open both files in the [BASIC Editor](https://thepublicer.github.io/mindset_computer_doc/tools/basiceditor.html), first the `.BAS` and then the `.LVL`. `Save disk` puts them on a disk. The program scrolls with the arrow keys or the joystick. The space bar stops, and `Esc` leaves.

> **Colors:** the screen has one set of 16 colors, and the level's set counts. If the sprites have other colors, each gets the nearest one of the level. To avoid that, click *Colors from a project* in the Sprite Editor and choose your level before you draw.

---

## How a Program Scrolls

```basic
40 DIM S(19999),T(5,N)
50 DEF SEG:BLOAD "HILLS.LVL",VARPTR(S(0))
190 S=VARPTR(S(0)):CALL S(T(0,1))
```

This is what lines 40, 50 and 190 of the saved program look like. The size of `S` depends on your level. Take the number from the `.BAS` file that you saved. If you know the [fast sprites](basic-guide.md#many-sprites-at-once), you know most of it already: the table `T` works in the same way. New is its row 0, which is the level:

| | Meaning |
| :--- | :--- |
| `T(1,0)`, `T(2,0)` | The place in the level that is at the upper left corner, in dots. It stops at the level's edges by itself |
| `T(3,0)`, `T(4,0)` | How far the level moves with each `CALL`, across and down |
| `T(0,I)` | Which picture sprite `I` has, from 1. 0 hides it |
| `T(1,I)`, `T(2,I)` | Its place **on the screen**, counted from the corner of the part that scrolls |
| `T(3,I)`, `T(4,I)` | How far it moves with each `CALL` |
| `T(5,I)` | Comes back with what it touches |

`T(5,I)` tells you two things:

- **Above 0**: the number of another sprite whose box touches it.
- **Below 0**: no other sprite, but the level. `-1` is a tile of type 1, `-2` one of type 2, and so on. You choose each tile's type in the Level Editor. The program looks at the middle of all four sides of the sprite and takes the highest type.

### Fly through the level

This program needs a level with one sprite. The level moves by itself, and the joystick steers up and down. It ends at the far end, or at a tile of type 1, which are the bricks in the sample level:

```basic
10 DEFINT A-Z:N=1:KEY OFF:SCREEN 4:CLS
20 DIM S(19999),T(5,N)
30 DEF SEG:BLOAD "HILLS.LVL",VARPTR(S(0))
40 T(0,1)=1:T(1,1)=40:T(2,1)=50:T(3,0)=4
50 S=VARPTR(S(0)):CALL S(T(0,1))
60 J=STICK(0):T(4,1)=-3*STICK(1)
70 IF T(5,1)<>-1 AND T(1,0)<640 THEN 50
80 LOCATE 23,1:IF T(5,1)=-1 THEN PRINT "CRASH" ELSE PRINT "YOU MADE IT"
90 K$=INPUT$(1):PALETTE:SCREEN 0:END
```

`STICK(0)` in line 60 looks at the joystick. `STICK(1)` then gives what it found, 1 for up and -1 for down.

The sample level is 60 tiles of 16 dots wide, which are 960. The screen shows 320, so its left edge can go up to 640.

### Things that stand in the level

A sprite keeps its place on the screen while the level moves below it. That is right for the player. An enemy or a coin that belongs to a place in the level must move the other way. Remember where the level was before the `CALL`, and take the difference:

```basic
180 X=T(1,0):Y=T(2,0)
190 S=VARPTR(S(0)):CALL S(T(0,1))
200 FOR I=2 TO N:T(1,I)=T(1,I)+X-T(1,0):T(2,I)=T(2,I)+Y-T(2,0):NEXT
```

---

## Rules

- **Take `VARPTR` again right before each `CALL`.** An old address crashes the Mindset.
- **Sideways, the level moves in steps of 4 dots.** Other numbers for `T(3,0)` work, but the picture moves only when 4 dots are full. Up and down, every single line counts.
- **Do not draw in the part that scrolls.** The next `CALL` covers it. The lines above and below are yours, for the score and other text.
- **`N` must be the number of sprites that you chose**, and `T` must be `T(5,N)`.
- **Only in `SCREEN 4`.** In another one the call does nothing.
- **The level cannot change** while the program runs. Use sprites for things that come and go.

---

## How Fast?

Main loops per second in the emulator on BIOS 1.07, with sprites of 16x16 dots. The loop also reads the joystick and the clock:

| Lines that can be seen | No sprites | 8 sprites |
| :---: | :---: | :---: |
| 64 | 28 | 18 |
| 96 | 27 | 18 |
| 128 | 26 | 18 |
| 160 | 18 | 13 |

BIOS 2.10 was a little faster. With 128 lines and steps of 8 dots, 18 loops move the level by 144 dots in a second, almost half a screen. Real games do more in each loop, so expect less. If yours is too slow:

- Use fewer sprites. Each one costs time.
- Do not show more than 128 lines. Fewer than that hardly help.
- Move the level by 8 dots instead of 4. That costs hardly more, and is twice as fast.
- Look after one enemy in each loop, and not after all of them. [The third game](third-basic-game.md) shows how.
- Draw and print outside the level only when something changes.

A level that is higher than the part you see needs a full redraw now and then when it moves up or down. That takes about one or two pictures longer.

---

## How It Works

The Mindset cannot scroll by itself, and drawing a whole screen takes longer than one picture. The machine program in the `.LVL` file uses three tricks:

1. **A ribbon in memory.** The visible part of the level is kept in memory, all lines one after the other. Starting one word further on shows everything 4 dots further to the right. Only one narrow column is new.
2. **Sprites on the ribbon.** They are drawn in memory and never on the screen, so they cannot flicker.
3. **Behind the beam.** The monitor draws its picture from the top down. The BIOS calls the program when the first line of the level has been shown. Then the ribbon is copied to the screen, always behind the beam. It is finished before the next picture gets there, so nothing tears. That works for up to 160 lines, and that is why you cannot choose more.

The source explains every step: [`basicscroll.asm`](../tools/examples/basicscroll.asm).

---

## When It Goes Wrong

| What you see | Likely reason |
| :--- | :--- |
| `File not found` | The `.LVL` file is not on the disk, or BASIC looks at another drive |
| It hangs or behaves strangely after loading | `S` is too small for the file. BASIC does not check that |
| `Out of memory` | The program and its arrays are too large together. Show fewer lines, or use fewer tiles |
| Nothing scrolls | `T(3,0)` is 0, or the level is at its edge |
| The sprites have strange colors | They were drawn with other colors than the level |
| Text disappears | It was printed in the part that scrolls |

The Level Editor refuses levels that are too large, and says what to change.

---

## What Has Been Tested

In Mindset_Rust with Mindset GW-BASIC 2.01, on BIOS 1.07 and 2.10:

- Levels with tiles of 8x8 and 16x16 dots were scrolled at random in all directions, with six sprites that went over all edges. After each of 24 rounds, the screen and what the sprites touched were compared with a separate calculation. There was no wrong dot.
- 40 pictures in a row were checked for torn ones while the level moved sideways, up and down, or both, with 64 to 160 lines. There were none.
- The largest array that the Level Editor allows, 40,000 bytes with 32 sprites, left 17 KB for the program.
- The example that the Level Editor saves and the game on this page were run. The game's joystick was tried on 1.07.
- [Reef](fourth-basic-game.md), a whole game with a level of 2048 dots, was played on both.

**Nobody has run it on a real Mindset yet.** The copying behind the beam depends on how fast a real one is. If the lowest lines tear, please [tell us](https://github.com/thePublicer/mindset_computer_doc/issues).

---

## See Also

- [Start Here: BASIC](basic-start.md): all guides and tools for BASIC, in order
- [Mindset BASIC Guide](basic-guide.md#many-sprites-at-once): the fast sprites without a level
- **[Your Fourth BASIC Game: Reef](fourth-basic-game.md)**: a whole game with a level that scrolls
- [Your Third Game](third-game.md): scrolling in assembly
