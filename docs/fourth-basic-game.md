# Your Fourth BASIC Game: Reef

[← Back to README](../README.md)

Steer a little submarine through a cave under the sea, collect pearls, and keep away from rocks and jellyfish. The cave is more than six screens long and scrolls past. This tutorial builds the game in the Mindset's own BASIC. It has about 90 lines in six steps.

![Reef: the submarine in the cave, with pearls and a jellyfish](images/fourth-basic-game.png)

One line of BASIC scrolls the cave and moves everything in it. [Scrolling Levels in BASIC](basic-scrolling.md) explains that line. Here you see how a whole game is built around it.

| Step | You add | You learn |
| :---: | :--- | :--- |
| 1 | The sea and the submarine | A level that scrolls, and a sprite in front of it |
| 2 | The rocks | Touching the level, lives |
| 3 | Pearls | Things that have a place in the level, and places to start again |
| 4 | Jellyfish | Enemies that move by themselves |
| 5 | The next dive | The end of the level, and getting faster |
| 6 | The best score | A file |

Never written a BASIC game? Start with [Wallball](basic-game.md). [Swarm](third-basic-game.md) explains the table of sprites, `T`, which this game uses as well.

---

## Before You Start

You need the [BASIC Editor](https://thepublicer.github.io/mindset_computer_doc/tools/basiceditor.html), and a Mindset or the emulator with [your own disks](basic-game.md#what-you-need).

1. In the BASIC Editor, choose `Game: Reef` under `Example`. This loads the finished game **and** puts the cave with its pictures, `REEF.LVL`, on your disk. You see the file under `Disk`.
2. To build the game yourself, delete the text in the editor. The cave stays.
3. Paste the lines of a step below the others. Every step only adds lines, and every step runs.
4. Click `Try it`, and type this in BASIC:

```
RUN "REEF"
```

BASIC must look at the drive with this disk. If you see `File not found`, leave BASIC with `SYSTEM`, type `B:` and start BASIC again.

---

## Step 1: The Sea and the Submarine

```basic
10 ' REEF - the fourth game for Mindset GW-BASIC. Needs REEF.LVL
20 ' Joystick, or the up and down keys. Esc ends the game.
30 DEFINT A-Z:N=6
40 KEY OFF:SCREEN 4:CLS
50 DIM S(14522),T(5,N)
60 DEF SEG:BLOAD "REEF.LVL",VARPTR(S(0))
300 ' ----- A new game -----
320 CX=0:CY=48
340 ' ----- Start at CX,CY -----
350 T(1,0)=CX:T(0,1)=1:T(1,1)=64:T(2,1)=CY:D=0
360 V=4:U=3
370 T(3,0)=V
400 ' ----- Main loop: move and draw everything -----
410 S=VARPTR(S(0)):CALL S(T(0,1))
420 K$=INKEY$:IF K$<>"" THEN GOSUB 500
430 J=STICK(0):J=STICK(1):IF J<>OLD THEN OLD=J:D=-J
440 T(4,1)=U*D:Y=T(2,1)+U*D:IF Y<0 OR Y>112 THEN T(4,1)=0
445 T(0,1)=3-T(0,1)
490 GOTO 410
500 ' ----- A key: up, down, or straight on with any other -----
510 IF K$=CHR$(27) THEN 1100
520 D=0:IF K$=CHR$(0)+"H" THEN D=-1 ELSE IF K$=CHR$(0)+"P" THEN D=1
530 RETURN
1100 ' ----- The end -----
1320 PALETTE:SCREEN 0:END
```

The sea glides past, and you steer up and down with the arrow keys or a joystick. Any other key lets the submarine go straight on, and `Esc` ends the program. It goes right through the rocks for now.

- **Line 60** loads everything at once into the array `S`: the machine program, the cave and the pictures.
- **Line 410 does all the work.** It scrolls the cave and moves and draws the sprites. Always write both parts of it together: BASIC may move `S` in memory at any time, so we ask for its address again before each call.
- **Line 370** sets the speed. Row 0 of the table is the level, so `T(3,0)=4` moves it by 4 dots each time. `T(1,0)` tells how far it has come.
- **The submarine never moves to the right.** It stays at 64 dots from the left, and the cave comes to it. Only `T(4,1)`, its step up or down, changes.
- **Line 430** reads `STICK(0)` first, although the game needs only `STICK(1)`. Only `STICK(0)` looks at the joystick.
- **Line 445** takes picture 1 and picture 2 in turn, which makes the propeller spin.

The pictures are numbered: 1 and 2 are the submarine, 3 a pearl, 4 and 5 a jellyfish, 6 a flash and 7 bubbles.

---

## Step 2: The Rocks

```basic
310 LIVES=3
330 GOSUB 800
450 B=T(5,1):IF B THEN 600
600 ' ----- The submarine touches something -----
620 T(3,0)=0:T(4,1)=0:FOR I=2 TO N:T(3,I)=0:NEXT
630 PLAY "MB V255 O1 L16 GFEDC"
640 FOR C=1 TO 24:T(0,1)=6-(C>12)
650 S=VARPTR(S(0)):CALL S(T(0,1)):NEXT
660 LIVES=LIVES-1:GOSUB 800:IF LIVES=0 THEN 1100
670 FOR I=2 TO N:T(0,I)=0:NEXT
690 GOTO 340
800 ' ----- Show the score -----
810 LOCATE 1,1,0
820 PRINT "LIVES";LIVES;
840 RETURN
```

Now the rocks are hard. You have three lives, and start at the beginning after each crash.

- **Line 450:** `T(5,1)` tells what sprite 1 touches. It is below 0 for the level: every tile has a type, and `-1` means type 1, the rocks. Water, weeds and corals have type 0, so you can swim through them.
- **Lines 640 and 650** show the flash and then the bubbles for 12 pictures each. The level stands still, as line 620 has set its step to 0.
- **Lines 340 to 370** put the submarine back. Line 320 says where: `CX` is the place in the level and `CY` the height.

> **Only four points count.** The machine program looks at the middle of each side of the sprite's box. A corner may go into a rock without a crash. That is quick, and kind to the player.

---

## Step 3: Pearls

```basic
70 READ COUNT:DIM X(COUNT+1),Y(COUNT),P(COUNT)
80 FOR I=1 TO COUNT:READ X(I),Y(I),P(I):X(I)=16*X(I):NEXT
90 X(COUNT+1)=9999
325 CM=1:M=1
460 IF T(1,0)+320>=X(M) THEN GOSUB 740
610 IF B>0 THEN IF T(0,B)=3 THEN 700
680 M=CM
700 ' ----- It is a pearl -----
710 T(0,B)=0:SCORE=SCORE+10:GOSUB 800
720 PLAY "MB V200 O4 L64 CEG>C":GOTO 460
740 ' ----- Thing M comes into view -----
750 IF P(M)=0 THEN CX=T(1,0):CY=Y(M):CM=M:M=M+1:RETURN
760 K=K MOD 5+1:B=K+1:T(0,B)=P(M)
770 T(1,B)=X(M)-T(1,0):T(2,B)=Y(M):T(3,B)=-V:T(4,B)=0
790 M=M+1:RETURN
830 PRINT " SCORE";SCORE;
2000 ' ----- Column, line and picture. Picture 0: start again here -----
2005 DATA 22
2010 DATA 21,6,3,26,74,3,31,32,4,36,42,3,41,22,3,45,24,0
2020 DATA 46,24,4,51,6,3,56,58,3,61,24,4,66,26,3,69,32,0
2030 DATA 71,6,3,76,42,3,81,54,3,86,58,3,91,38,3,96,56,0
2040 DATA 96,58,3,101,54,3,106,90,3,111,54,3
```

The cave has pearls now, and each brings 10 points. After a crash you start again at the last place that you passed.

**A list tells where things are.** Each has three numbers in the `DATA` lines: its column in the level, its line, and its picture. A column is 16 dots wide. The first pearl is in column 21, 6 lines from the top.

**There are only five sprites for all of them.** Sprites 2 to 6 are used again and again:

1. `M` is the next thing in the list. Line 460 asks whether it has reached the right edge of the screen, which is at `T(1,0)+320`.
2. If so, line 760 takes the next sprite, and line 770 puts it there.
3. `T(3,B)=-V` moves it to the left as fast as the cave. So it seems to stand still in the water.

That is why the list must be in order from left to right, and why no more than five things may be within 21 columns. A sixth would take the sprite of one that you can still see.

**Picture 0 is a place to start again.** You never see it. When it reaches the right edge, line 750 remembers where the cave is, a safe height, and the place in the list.

**A pearl touches the submarine** when `T(5,1)` is above 0: it is then the number of the other sprite. Line 610 looks at its picture. If the submarine touches a sprite and a rock, you hear only of the sprite. The rock's turn comes in the next loop, when the pearl is gone.

---

## Step 4: Jellyfish

```basic
470 I=I MOD 5+1:IF T(0,I+1)>3 THEN GOSUB 860
780 H(B)=Y(M):IF P(M)=4 THEN T(4,B)=1
860 ' ----- Look after jellyfish B -----
870 B=I+1:T(0,B)=9-T(0,B)
880 IF T(2,B)<H(B)-12 THEN T(4,B)=1 ELSE IF T(2,B)>H(B)+12 THEN T(4,B)=-1
890 RETURN
```

Jellyfish have picture 4 in the list, and drift up and down. If you touch one, the submarine is lost. We need no new line for that: line 610 lets only pearls through.

- **Line 780** remembers the height at which a jellyfish belongs, and gives it a first step down.
- **Line 470** looks after **one sprite per loop**, as in [Swarm](third-basic-game.md#step-3-the-swarm). Looking at all five each time would make the game slower.
- **Line 870** takes the other picture. `9-4` is 5, and `9-5` is 4.
- **Line 880** sends it back when it is more than 12 lines from its place.

---

## Step 5: The Next Dive

```basic
315 DIVE=1
365 IF DIVE>1 THEN V=6:U=4:IF DIVE>2 THEN V=8:U=6
380 LINE (50,163)-(270,167),7,B:LINE (52,165)-(268,165),0
390 LINE (52,165)-(52+CX\8,165),12
480 IF I=1 THEN LINE -(52+T(1,0)\8,165),12
485 IF T(1,0)=1728 THEN 900
825 PRINT " DIVE";DIVE;
900 ' ----- Through the cave: the submarine leaves -----
910 PLAY "MB V200 O3 L16 CEG>C<G>C":T(3,1)=8:T(4,1)=0
920 FOR C=1 TO 34:T(0,1)=3-T(0,1)
930 S=VARPTR(S(0)):CALL S(T(0,1)):NEXT
940 T(3,1)=0:DIVE=DIVE+1:SCORE=SCORE+50:GOTO 320
```

At the end of the cave the submarine swims out of the picture, you get 50 points, and the next dive begins. It is faster, and the third is faster again.

- **Line 485:** the cave is 128 columns of 16 dots wide, which are 2048. The screen shows 320, so the level stops at 1728 by itself.
- **Line 365:** if the cave comes faster, the submarine must climb faster too. Otherwise some places would be too steep. That is why `U` grows with `V`.
- **The bar below the cave** shows how far you are. Line 480 draws only the new piece of it: a `LINE` that begins with `-` goes on where the last one ended. It is drawn in every fifth loop, as drawing it each time cost a tenth of the speed.

> **Text and lines go above or below the cave.** What you draw into it is gone with the next loop.

---

## Step 6: The Best Score

```basic
200 ' ----- The best score so far -----
210 ON ERROR GOTO 1400:OPEN "REEF.HI" FOR INPUT AS #1
220 INPUT #1,BEST:CLOSE #1
230 ON ERROR GOTO 0
835 PRINT " BEST";BEST;
1110 LOCATE 22,16:PRINT "GAME OVER"
1130 IF SCORE<=BEST THEN 1200
1140 BEST=SCORE:LOCATE 23,13:PRINT "NEW BEST SCORE!"
1150 ON ERROR GOTO 1410:OPEN "REEF.HI" FOR OUTPUT AS #1
1160 PRINT #1,BEST:CLOSE #1
1170 ON ERROR GOTO 0
1200 LOCATE 24,14:PRINT "AGAIN (Y/N)?";
1210 WHILE INKEY$<>"":WEND
1220 K$=INPUT$(1):IF K$="Y" OR K$="y" THEN RUN
1400 RESUME 230
1410 LOCATE 23,13:PRINT "CANNOT SAVE IT ":RESUME 1170
```

The best score stays in the file `REEF.HI`. This works as in [Dragon](second-basic-game.md#step-6-the-best-score).

In the emulator the disk changes only in memory: click `Save` at drive B to keep your score.

---

## Ideas to Try

| Idea | Change |
| :--- | :--- |
| Easier or harder | `310`: the number of lives |
| A faster start | `360 V=6:U=4` |
| Lazy jellyfish | `880`: write 4 in both places in place of 12 |
| More pearls | Add things to the `DATA` lines, and their number to line 2005 |
| Your own cave | See below |

**Your own cave.** Download [`reef-level.json`](https://raw.githubusercontent.com/thePublicer/mindset_computer_doc/main/tools/examples/reef-level.json) and [`reef.json`](https://raw.githubusercontent.com/thePublicer/mindset_computer_doc/main/tools/examples/reef.json).

1. Open `reef-level.json` in the [Level Editor](https://thepublicer.github.io/mindset_computer_doc/tools/leveleditor.html) and change the cave. Leave at least three tiles between floor and roof, and do not let a wall rise by more than one tile at a time.
2. Click `For BASIC`. With `Open sprites`, take `reef.json`.
3. Set the lines that can be seen to **128**, from line **24**, and the number of sprites to **6**.
4. Give the name `REEF`, and click `Save .LVL`. Then `Open` the file in the BASIC Editor: it takes the place of the old one.
5. Check that the things in the `DATA` lines are still in the water.

If the level gets larger, `Save .BAS` in the same window shows the right number for `DIM S`. If it gets wider, line 485 needs another number: its width in dots, less 320.

---

## When It Goes Wrong

| What you see | Likely reason |
| :--- | :--- |
| `File not found in 60` | `REEF.LVL` is not on the disk, or BASIC looks at another drive |
| It hangs or crashes at the start | `S` in line 50 is too small for the file. BASIC does not check that |
| `Out of DATA in 80` | The number in line 2005 is larger than the list |
| A pearl disappears in the middle of the screen | More than five things within 21 columns |
| A thing never comes | The list is not in order from left to right |
| The submarine crashes again and again at the same place | A place to start again (picture 0) has a height that leads into a rock |

The BASIC Editor finds some mistakes while you type. Look at the list on the right. More in the [first tutorial](basic-game.md#when-it-goes-wrong) and in [Scrolling Levels in BASIC](basic-scrolling.md#when-it-goes-wrong).

---

## What Has Been Tested

In Mindset_Rust with Mindset GW-BASIC 2.01:

- Steps 1 to 5 were run on BIOS 1.07, and the finished game on 1.07 and 2.10.
- A copy that steers itself played for a minute and a half on each. It collected pearls, was hit by jellyfish and rocks, started again at the right places, and went on to the second dive. Another copy began with the third dive, the fastest, and got through it.
- The arrow keys, the joystick up and down, `Esc`, `Y` to play again and the saved best score were tried. `Esc` and the joystick on both BIOS versions, the best score on 1.07.
- The game makes about 13 loops a second, on both. The first dive takes about half a minute.
- For all three speeds, a calculation found a way through the rocks. It did not look at the jellyfish.

**Nobody has run it on a real Mindset yet.**

---

## See Also

- [Start Here: BASIC](basic-start.md): all guides and tools for BASIC, in order
- [Scrolling Levels in BASIC](basic-scrolling.md): all the rules, and how it works
- [BASIC Cookbook](basic-cookbook.md): more sounds, big letters and a high-score table
- [Your Third Game](third-game.md): scrolling in assembly
