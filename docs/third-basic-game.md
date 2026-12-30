# Your Third BASIC Game: Swarm

[← Back to README](../README.md)

A swarm of green bugs flies down on your ship, and you shoot back. This tutorial builds a fast game in the Mindset's own BASIC: ten sprites move at once, more than 25 times a second. It has about 80 lines in six steps.

![Swarm: one of the bugs explodes above the ship](images/third-basic-game.png)

The secret is a small machine program that BASIC calls. It moves and draws [many sprites at once](basic-guide.md#many-sprites-at-once), so BASIC only has to decide things.

| Step | You add | You learn |
| :---: | :--- | :--- |
| 1 | The stars and the ship | One table for all sprites |
| 2 | Shots | Sprites that come and go |
| 3 | The swarm | Look after one sprite per turn |
| 4 | Hits | Touching, and why the order of the sprites matters |
| 5 | Lives | A pause without stopping the picture |
| 6 | The best score | A file |

Never written a BASIC game? Start with [Wallball](basic-game.md). [Dragon](second-basic-game.md) shows the other way, with objects that move by themselves.

---

## Before You Start

You need the [BASIC Editor](https://thepublicer.github.io/mindset_computer_doc/tools/basiceditor.html), and a Mindset or the emulator with [your own disks](basic-game.md#what-you-need).

1. In the BASIC Editor, choose `Game: Swarm` under `Example`. This loads the finished game **and** puts its pictures, `SWARM.SPR`, on your disk. You see the file under `Disk`.
2. To build the game yourself, delete the text in the editor. The pictures stay.
3. Paste the lines of a step below the others. Every step only adds lines, and every step runs.
4. Click `Try it`, and type this in BASIC:

```
RUN "SWARM"
```

BASIC must look at the drive with this disk. If you see `File not found`, leave BASIC with `SYSTEM`, type `B:` and start BASIC again.

---

## Step 1: The Stars and the Ship

```basic
10 ' SWARM - the third game for Mindset GW-BASIC. Needs SWARM.SPR
20 ' Joystick, or arrow keys and space bar. Esc ends the game.
30 DEFINT A-Z:N=10
40 KEY OFF:SCREEN 4:CLS:RANDOMIZE TIMER
50 DIM S(3982),T(5,N)
60 DEF SEG:BLOAD "SWARM.SPR",VARPTR(S(0))
200 ' ----- The stars -----
210 FOR I=1 TO 60:PSET (RND*319,10+RND*189),7+8*(I MOD 2):NEXT
300 ' ----- Sprite 10 is the ship -----
310 T(0,10)=1:T(1,10)=152:T(2,10)=180
400 ' ----- Main loop: move and draw all sprites -----
410 S=VARPTR(S(0)):CALL S(T(0,1))
420 K$=INKEY$:IF K$<>"" THEN GOSUB 500
430 J=STICK(0):IF J<>OLD THEN OLD=J:D=J
440 T(3,10)=4*D:X=T(1,10)+4*D:IF X<0 OR X>304 THEN T(3,10)=0
490 GOTO 410
500 ' ----- A key: left, right, or stop with any other -----
510 IF K$=CHR$(27) THEN 1100
530 D=0:IF K$=CHR$(0)+"K" THEN D=-1 ELSE IF K$=CHR$(0)+"M" THEN D=1
540 RETURN
1100 ' ----- The end -----
1320 PALETTE:SCREEN 0:END
```

Steer with the left and right arrow keys, or a joystick. Any other key stops the ship, and `Esc` ends the program.

**All sprites are in one table, `T`.** Each sprite has a column with six numbers:

| | What it is |
| :--- | :--- |
| `T(0,I)` | The picture of sprite `I`. 0 hides it |
| `T(1,I)`, `T(2,I)` | Where it is, x and y |
| `T(3,I)`, `T(4,I)` | How far it moves each time, across and down |
| `T(5,I)` | The machine program puts the number of a sprite that touches it here |

- **Line 60** loads the machine program and the pictures into the array `S`.
- **Line 310** makes sprite 10 the ship: picture 1, at 152,180.
- **Line 410 does all the work.** It moves and draws every sprite. Always write both parts of it together: BASIC may move `S` in memory at any time, so we ask for its address again before each call.
- **Line 440** sets the ship's step: 4 dots to the left or to the right, or none at the edge.

The pictures are numbered: 1 is the ship, 2 a shot, 3 and 4 a bug with its wings up and down, 5 and 6 an explosion.

---

## Step 2: Shots

```basic
450 IF T(0,8) THEN IF T(2,8)<16 THEN T(0,8)=0
455 IF T(0,9) THEN IF T(2,9)<16 THEN T(0,9)=0
460 IF STRIG(1) OR STRIG(3) THEN GOSUB 600
520 IF K$=" " THEN 600
600 ' ----- Fire: shots are sprites 8 and 9 -----
610 A=8:IF T(0,8) THEN A=9:IF T(0,9) THEN RETURN
620 IF T(0,17-A) THEN IF T(2,17-A)>110 THEN RETURN
630 T(0,A)=2:T(1,A)=T(1,10):T(2,A)=164:T(4,A)=-8
640 PLAY "MB V160 O5 L64 C<GC":RETURN
```

The space bar or a joystick button fires. Sprites 8 and 9 are the shots, so two can fly at once.

- **Line 610** looks for a shot that is not in use, that is, one with picture 0. If both are flying, you have to wait.
- **Line 620** wants some distance between two shots. `17-A` is the other one: 9 if `A` is 8, and 8 if `A` is 9.
- **Line 630** puts the shot above the ship and lets it fly up, 8 dots at a time.
- **Lines 450 and 455** take a shot away when it reaches the top. The score will be there later.

> **You do not need to move the shot.** After line 630 it flies by itself, as each `CALL` adds `T(4,A)` to its place.

---

## Step 3: The Swarm

```basic
320 GOSUB 700
470 I=I MOD 7+1:P=T(0,I):IF P=3 OR P=4 THEN GOSUB 800
700 ' ----- A new swarm: bugs are sprites 1 to 7 -----
710 WAVE=WAVE+1:BUGS=7:V=2+WAVE\2
720 FOR I=1 TO 7:T(0,I)=3+I MOD 2:T(1,I)=I*40-16:T(2,I)=40+20*(I MOD 2)
730 T(3,I)=V:T(4,I)=1-(I<4):NEXT:RETURN
800 ' ----- Look after bug I -----
810 T(0,I)=7-P:IF RND<.2 THEN T(3,I)=-T(3,I)
820 IF T(1,I)<20 THEN T(3,I)=V ELSE IF T(1,I)>284 THEN T(3,I)=-V
830 IF T(2,I)>184 THEN T(2,I)=10+I*8
840 RETURN
```

Seven bugs flutter down, zigzag, and start again at the top.

**Line 470 is the trick of this game.** It would take BASIC too long to look after seven bugs in every turn. So it takes **one bug per turn**: first bug 1, then bug 2, and after bug 7 it starts again. Every bug gets its turn about four times a second. That is enough to flap its wings, to turn around, and to notice the edge. In between, all of them move on by themselves.

| Line | What it does for bug `I` |
| :--- | :--- |
| 810 | `7-P` makes picture 4 of 3, and 3 of 4. Now and then the bug turns around |
| 820 | Sends it back at the left and right edges |
| 830 | Below the ship, it starts again at the top. Each bug has its own height there |

Line 730 lets the first three bugs fall twice as fast. Expressions such as `I<4` are -1 if they are true and 0 if not, so `1-(I<4)` is 2 or 1.

> **Why spread them out?** The Mindset sends the screen to the monitor from the top down, 60 times a second. A sprite must be drawn before its lines are sent. With many sprites next to each other near the top, there is too little time to draw them directly. The machine program then prepares them in memory, which takes longer. So a swarm that is spread out is faster. [More about this](basic-guide.md#how-fast).

---

## Step 4: Hits

```basic
330 GOSUB 950
452 IF T(5,8) THEN A=8:GOSUB 900
457 IF T(5,9) THEN A=9:GOSUB 900
480 IF P>4 THEN GOSUB 860
860 ' ----- Bug I explodes: picture 5, picture 6, gone -----
870 IF P=5 THEN T(0,I)=6:RETURN
880 T(0,I)=0:BUGS=BUGS-1:IF BUGS=0 THEN 700 ELSE RETURN
900 ' ----- Shot A touches sprite B -----
910 B=T(5,A):IF B>7 THEN RETURN
920 IF T(0,B)>4 THEN RETURN
930 T(0,A)=0:T(0,B)=5:T(3,B)=0:T(4,B)=0:SCORE=SCORE+10
940 PLAY "MB V255 O2 L64 GECGEC"
950 ' ----- Show the score -----
960 LOCATE 1,1,0:PRINT "SCORE";SCORE;
990 RETURN
```

Now the shots hit. A bug that is hit explodes, and after the last one comes a new and faster swarm.

**The machine program tells us what touches.** After each `CALL`, `T(5,8)` is the number of a sprite that touches shot 8, or 0. Lines 452 and 457 ask only that. If something is there, line 900 finds out what it is.

**That is why the bugs have the numbers 1 to 7.** If a shot touches two sprites, you get the lower number. A shot also touches the other shot or the ship at times. With low numbers for the bugs, these can never hide a bug.

**An explosion is only another picture.** Line 930 gives the bug picture 5 and stops it. When it is this bug's turn again, line 870 shows picture 6, and the next time line 880 takes it away. The loop never waits for it.

---

## Step 5: Lives

```basic
305 LIVES=3
465 IF T(5,10) THEN GOSUB 1000:IF LIVES=0 THEN 1100
970 PRINT " LIVES";LIVES;
1000 ' ----- Sprite B touches the ship -----
1010 B=T(5,10):IF B>7 THEN RETURN ELSE IF T(0,B)>4 THEN RETURN
1020 LIVES=LIVES-1:T(3,10)=0:D=0:PLAY "MB V255 O1 L16 GFEDC"
1030 FOR B=1 TO 7:T(2,B)=10+B*12:NEXT
1040 FOR C=1 TO 20:T(0,10)=5-(C>10)
1050 S=VARPTR(S(0)):CALL S(T(0,1)):NEXT
1060 T(0,10)=1:T(1,10)=152:GOTO 950
```

A bug that touches your ship costs a life. You have three.

- **Line 1010:** a bug that is already exploding does no harm.
- **Line 1030** sends the bugs back up. Otherwise the next one would hit you at once.
- **Lines 1040 and 1050** show the explosion for 20 pictures. They call the machine program themselves, so the bugs go on flying. An empty `FOR` loop would freeze everything.

Touching means the **boxes** of 16 by 16 dots, not the dots you see. So draw your pictures as large as the box allows.

---

## Step 6: The Best Score

```basic
220 ' ----- The best score so far -----
230 ON ERROR GOTO 1400:OPEN "SWARM.HI" FOR INPUT AS #1
240 INPUT #1,BEST:CLOSE #1
250 ON ERROR GOTO 0
980 PRINT " BEST";BEST;
1110 FOR I=1 TO N:T(0,I)=0:NEXT:S=VARPTR(S(0)):CALL S(T(0,1))
1120 LOCATE 10,16:PRINT "GAME OVER"
1130 IF SCORE<=BEST THEN 1200
1140 BEST=SCORE:LOCATE 12,13:PRINT "NEW BEST SCORE!"
1150 ON ERROR GOTO 1410:OPEN "SWARM.HI" FOR OUTPUT AS #1
1160 PRINT #1,BEST:CLOSE #1
1170 ON ERROR GOTO 0
1200 LOCATE 15,14:PRINT "AGAIN (Y/N)?"
1210 WHILE INKEY$<>"":WEND
1220 K$=INPUT$(1):IF K$="Y" OR K$="y" THEN RUN
1400 RESUME 250
1410 LOCATE 13,13:PRINT "CANNOT SAVE IT":RESUME 1170
```

The best score stays in the file `SWARM.HI`. This works as in [Dragon](second-basic-game.md#step-6-the-best-score).

**Line 1110 hides all sprites before the text appears.** Sprites put the background back when they move. If you print where one is, it wipes out your text later.

In the emulator the disk changes only in memory: click `Save` at drive B to keep your score.

---

## Ideas to Try

| Idea | Change |
| :--- | :--- |
| Easier or harder | `305`: the number of lives. `710`: `V=3+WAVE` for faster bugs |
| Straight down | `810 T(0,I)=7-P`: the bugs no longer turn around by chance |
| A faster ship | `440`: write 6 in both places, and 302 for 304 |
| Your own pictures | See below |

**Your own pictures.** Download [`swarm.json`](https://raw.githubusercontent.com/thePublicer/mindset_computer_doc/main/tools/examples/swarm.json) and open it in the [Sprite Editor](https://thepublicer.github.io/mindset_computer_doc/tools/spriteeditor.html). Change the pictures, but keep their order. Click `For BASIC`, set `Sprites` to **10**, and click `Save .SPR`. Give the name `SWARM`. Then `Open` the file in the BASIC Editor: it takes the place of the old one.

If you add pictures or sprites, the file gets larger. `Save .BAS` in the same dialog shows the right number for `DIM S`.

---

## When It Goes Wrong

| What you see | Likely reason |
| :--- | :--- |
| `File not found in 60` | `SWARM.SPR` is not on the disk, or BASIC looks at another drive |
| Stars on black, and then nothing | `S` in line 50 is too small for the file. BASIC does not check that |
| It crashes in line 410 | `S=VARPTR(S(0))` is not right before the `CALL` |
| No sprites, but no error | Another `SCREEN` than 4, or picture 0 |
| Bits of a sprite stay on the screen | Something was drawn or printed where a sprite was |

The BASIC Editor finds some of these mistakes while you type. Look at the list on the right. More in the [first tutorial](basic-game.md#when-it-goes-wrong).

---

## What Has Been Tested

Every step and the finished game were run in Mindset_Rust with Mindset GW-BASIC 2.01, the game on BIOS 1.07 and 2.10. A copy that steers itself played for more than two minutes on each, over several games. The loop ran 28 times a second on 1.07 and 26 times on 2.10, with all ten sprites in use or ready. In 240 pictures in a row while the swarm came down, no sprite was incomplete, on both. Best score, `Y` to play again, joystick and keys were tried. **Nobody has run it on a real Mindset yet.**

---

## See Also

- [Start Here: BASIC](basic-start.md): all guides and tools for BASIC, in order
- **[Your Fourth BASIC Game: Reef](fourth-basic-game.md)**: the same sprites in front of a level that scrolls
- [Many Sprites at Once](basic-guide.md#many-sprites-at-once): all the rules
- [BASIC Cookbook](basic-cookbook.md): more sounds, big letters and a high-score table
- [Music Guide](music-guide.md)
- [Your First Game: Star Catcher](first-game.md): the next step, in assembly
