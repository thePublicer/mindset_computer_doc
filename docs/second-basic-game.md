# Your Second BASIC Game: Dragon

[← Back to README](../README.md)

This tutorial builds a bigger game in the Mindset's own BASIC: about 160 lines in six steps, a third of them pictures. You fly a dragon at night and spit fire at the bats. No bat may get past you. It has moving wings, three enemies, music, and a best score that stays on the disk.

![Dragon: the dragon, three bats and a ball of fire](images/second-basic-game.png)

Do [Your First BASIC Game](basic-game.md) first. It explains the editor, the emulator, and objects that move by themselves.

| Step | You add | You learn |
| :---: | :--- | :--- |
| 1 | The night and the dragon | Pictures from `DATA`, animation |
| 2 | Steering | A main loop that stays fast |
| 3 | Three bats | One routine for many objects |
| 4 | Fire | Aiming instead of testing for hits |
| 5 | Lives and music | Music that never stops |
| 6 | The best score | Files, and what to do about errors |

The finished game is [`dragon.txt`](../tools/examples/dragon.txt). In the BASIC Editor, choose `Game: Dragon` under `Example`.

---

## Before You Start

You need the same as for the first game: the [BASIC Editor](https://thepublicer.github.io/mindset_computer_doc/tools/basiceditor.html), and a Mindset or the emulator with [your own disks](basic-game.md#what-you-need).

1. Clear the editor and type `DRAGON` as the name.
2. Paste the lines of a step below the others. Every step only adds lines, and every step runs.
3. Click `Try it`, and type this in BASIC:

```
RUN "B:DRAGON"
```

**The start takes about ten seconds.** You can watch BASIC draw the pictures, dot by dot.

---

## Step 1: The Night and the Dragon

```basic
10 ' DRAGON - the second game for Mindset GW-BASIC
20 ' Joystick, or arrow keys and space bar. Esc ends the game.
30 DEFINT A-Z
40 KEY OFF:SCREEN 1:CLS:RANDOMIZE TIMER
50 PALETTE 1,10:PALETTE 2,13:PALETTE 3,14
100 ' ----- The pictures -----
110 DIM OBJECT FLY1(22,14),FLY2(22,14)
120 W=22:H=14:GOSUB 800:GET (0,0)-(21,13),FLY1
130 GOSUB 800:GET (0,0)-(21,13),FLY2
200 ' ----- The night -----
210 CLS
220 FOR I=1 TO 40:PSET (INT(RND*320),INT(RND*150)+16),3:NEXT
230 CIRCLE (270,45),16,3:PAINT (270,45),3
240 LINE (0,190)-(319,199),2,BF
300 ' ----- Object 2 is the dragon -----
310 DEF OBJECT 2 AS FLY1,FLY2
320 OBJECT 2,1=40,2=100,3=40,4=100,5=.2,10=120
330 ACTIVATE 2
400 ' ----- Main loop: keep it short -----
410 K$=INKEY$:IF K$=CHR$(27) THEN 1000
450 GOTO 410
800 ' ----- Draw one picture from DATA -----
810 CLS
820 FOR Y=0 TO H-1:READ R$
830 FOR X=1 TO W:C=VAL(MID$(R$,X,1)):IF C THEN PSET (X-1,Y),C
840 NEXT X,Y
850 RETURN
1000 ' ----- The end -----
1010 ARRIVAL OFF:STOP OBJECT
1030 DEACTIVATE
1180 SCREEN 0:END
2000 ' ----- Pictures: a digit is a color, a dot is empty -----
2010 DATA "....11................"
2020 DATA "....1111.............."
2030 DATA ".....11111............"
2040 DATA "......111111......1..."
2050 DATA ".......11111.....111.."
2060 DATA "1.......11111...113111"
2070 DATA "11.......1111111111111"
2080 DATA ".11..1111111111111...."
2090 DATA "..1111111111111111...."
2100 DATA "....111111111111......"
2110 DATA "......1111111........."
2120 DATA ".......1...1.........."
2130 DATA "......11..11.........."
2140 DATA "......................"
2150 DATA "......................"
2160 DATA "......................"
2170 DATA "......................"
2180 DATA "..................1..."
2190 DATA ".................111.."
2200 DATA "1...............113111"
2210 DATA "11.......1111111111111"
2220 DATA ".11..1111111111111...."
2230 DATA "..1111111111111111...."
2240 DATA "....1111111111111....."
2250 DATA "......11111111........"
2260 DATA ".....111111..........."
2270 DATA "....11111............."
2280 DATA "....11................"
```

The dragon hangs in the air and flaps its wings. `Esc` ends the program.

**Pictures from text.** Each `DATA` line from 2010 on is one row of a picture. A digit is a color, and a dot is empty. So you can draw with the keyboard, and see the dragon in the program. Lines 800 to 850 turn the text into dots on the screen:

- `READ R$` fetches the next row.
- `MID$(R$,X,1)` is its letter number X. `VAL` makes a number of it, and 0 of a dot.
- `PSET` draws the dot.

Line 120 says how wide and high the picture is, calls this routine and keeps the result with `GET`, as in the first game.

**Two pictures make an animation.** Line 310 gives object 2 both, and `5=.2` in line 320 changes them every 0.2 seconds. The Mindset does that by itself.

---

## Step 2: Steering

```basic
420 IF K$<>"" THEN GOSUB 500
430 S=STICK(0):S=STICK(1):IF S<>OLD THEN OLD=S:D=S:GOSUB 540
500 ' ----- A key: up, down, or stop with any other -----
520 D=0:IF K$=CHR$(0)+"H" THEN D=1 ELSE IF K$=CHR$(0)+"P" THEN D=-1
540 ' ----- Steer: D is 1 for up, -1 for down, 0 for stop -----
550 IF D>0 THEN OBJECT 2,4=24 ELSE IF D<0 THEN OBJECT 2,4=180 ELSE OBJECT 2,4=OBJECT(2,2)
560 RETURN
```

Tap the up or down arrow key. Any other key stops the dragon. A joystick works too.

- As in the first game, we only say **where the dragon should go**: to the top (24), to the bottom (180), or to where it is now.
- **The main loop is short on purpose.** Everything rare is in a `GOSUB`: line 500 runs only after a key, and 540 only when the joystick changes.

> **Why this matters.** BASIC is slow, and moving objects make it slower. Changing an object takes about 35 ms and reading one of its numbers about 10 ms, with four objects in motion. If the loop did that every time, the dragon would react late.

---

## Step 3: Three Bats

```basic
140 DIM OBJECT BAT1(15,8),BAT2(15,8)
150 W=15:H=8:GOSUB 800:GET (0,0)-(14,7),BAT1
160 GOSUB 800:GET (0,0)-(14,7),BAT2
340 ' ----- Objects 3 to 5 are the bats -----
350 FOR N=3 TO 5:DEF OBJECT N AS BAT1,BAT2:GOSUB 600:ACTIVATE N:NEXT
360 ON ARRIVAL(3) GOSUB 910:ON ARRIVAL(4) GOSUB 920:ON ARRIVAL(5) GOSUB 930:ARRIVAL ON
600 ' ----- Bat N comes from the right -----
610 Y=INT(RND*140)+30:H(N)=Y:V=30+SCORE/8
620 OBJECT N,1=330+INT(RND*100),2=Y,3=-10,4=Y,5=.15,10=V
630 FALLS(N)=0:RETURN
900 ' ----- Events. No other one may come in between -----
910 ARRIVAL OFF:N=3:GOSUB 600:ARRIVAL ON:RETURN
920 ARRIVAL OFF:N=4:GOSUB 600:ARRIVAL ON:RETURN
930 ARRIVAL OFF:N=5:GOSUB 600:ARRIVAL ON:RETURN
2310 DATA "2.............2"
2320 DATA "22....2.2....22"
2330 DATA "222..22222..222"
2340 DATA "222222323222222"
2350 DATA ".2222222222222."
2360 DATA "..2.2.222.2.2.."
2370 DATA "......222......"
2380 DATA ".......2......."
2390 DATA "......2.2......"
2400 DATA ".....22222....."
2410 DATA "..22223232222.."
2420 DATA ".2222222222222."
2430 DATA "2222.22222.2222"
2440 DATA "22.....2.....22"
2450 DATA "2......2......2"
2460 DATA "..............."
```

Three bats fly in from the right, each at its own height. They come back when they have left the screen.

- **One routine for all.** Lines 600 to 630 start bat number `N`. So line 350 can set up all three in a loop.
- `H(N)` remembers the height of the bat. Asking the array is much faster than asking the object.
- `V` is the speed. It grows with the score, which step 4 adds.
- `FALLS(N)` will be 1 while a bat that was hit falls down.

**Lines 910 to 930 begin with `ARRIVAL OFF`.** Without it, a second bat could arrive while the first is being handled. The program would jump into 920 in the middle of 910 and change `N`.

> **An object that has arrived reports it again and again**, until it gets a new place to go. Our first version only took a note of the arrival and left the work to the main loop. That loop then ran **four times in 15 seconds**, because the reports took all the time. So do the work in the event itself.

---

## Step 4: Fire

```basic
170 DIM OBJECT FIRE(8,5)
180 W=8:H=5:GOSUB 800:GET (0,0)-(7,4),FIRE
370 DEF OBJECT 1 AS FIRE:OBJECT 1,3=60:ON ARRIVAL(1) GOSUB 940:GOSUB 860
440 IF STRIG(1) OR STRIG(3) THEN IF F=0 THEN GOSUB 640
510 IF K$=" " THEN IF F=0 THEN 640 ELSE RETURN
640 ' ----- Fire. Which bat will it hit, and where? -----
650 F=1:T=0:AIM=330:HEIGHT=OBJECT(2,2)
660 FOR J=3 TO 5:IF FALLS(J) OR ABS(H(J)-HEIGHT)>8 THEN 680
670 X=OBJECT(J,1):IF X>70 AND X<AIM THEN T=J:AIM=X
680 NEXT:IF T THEN AIM=60+(AIM-60)*350!/(350+V)
690 OBJECT 1,1=60,2=HEIGHT,3=AIM,4=HEIGHT,10=350:ACTIVATE 1
695 PLAY "","","","MB V200 O4 L64 CE":RETURN
700 ' ----- The fire has arrived -----
710 DEACTIVATE 1:OBJECT 1,1=60,10=0:F=0
720 IF T=0 THEN RETURN
730 FALLS(T)=1:OBJECT T,3=OBJECT(T,1),4=195,5=0,10=150
740 SCORE=SCORE+10
750 PLAY "","","","MB V200 O2 L32 GC":GOTO 860
860 ' ----- Show the score -----
870 LOCATE 1,1,0:PRINT "SCORE";SCORE;
895 RETURN
940 IF OBJECT(1,1)<>OBJECT(1,3) THEN RETURN
950 ARRIVAL OFF:GOSUB 700:ARRIVAL ON:RETURN
2510 DATA "..3333.."
2520 DATA ".333333."
2530 DATA "33333333"
2540 DATA ".333333."
2550 DATA "..3333.."
```

The space bar or a joystick button spits fire. A bat that is hit folds its wings, falls down and comes back later.

**There is no `ON COLLISION` here.** BASIC would have to look at the screen all the time, which halved the speed of our main loop. But we don't need it: the fire flies straight, and the bats do too. So we know at the moment of firing what will happen.

| Line | What it does |
| :--- | :--- |
| 650 | Nothing is hit yet: `T` is 0, and the fire goes to the right edge (330) |
| 660, 670 | Looks for the nearest bat that is at most 8 dots higher or lower |
| 680 | The bat comes closer while the fire flies. This is where they meet |
| 690 | Sends the fire there |
| 940 | When the fire arrives, bat `T` is hit. If `T` is 0, the fire just goes out |

**The formula in line 680:** the fire flies 350 dots per second and the bat `V`. Together they close the gap at 350 + `V`. The fire's part of the way is 350 ÷ (350 + `V`) of it. The `!` makes BASIC count with fractions, as whole numbers end at 32767.

Line 370 gives the fire a target (`3=60`) before the first shot. Otherwise it would already be at its target, and report that without end.

---

## Step 5: Lives and Music

```basic
190 READ TUNE$
390 LIVES=5:GOSUB 860:GOSUB 980:ON PLAY(1) GOSUB 980:PLAY ON
445 IF LIVES=0 THEN 1000
605 IF LIVES>0 AND FALLS(N)=0 THEN GOSUB 770
770 ' ----- Bat N got past the dragon -----
780 LIVES=LIVES-1:PLAY "","","","MB V255 O1 L8 C":GOTO 860
880 PRINT " LIVES";LIVES;
980 ' ----- The tune, again and again -----
985 PLAY TUNE$:RETURN
1020 PLAY OFF
1040 LOCATE 10,16:PRINT "GAME OVER"
1050 FOR I=1 TO 2000:NEXT
2600 ' ----- The tune -----
2610 DATA "MB V90 T130 O3 L8 ACEAGEDC DFAFEDC<B >CEAECEAG FEDCDC<BG16.P64"
```

Now every bat that gets past you costs a life. Line 605 knows about it: a bat only starts again when it was hit or when it got through.

**The music plays by itself.** `MB` in line 2610 means "in the background". `ON PLAY(1)` jumps to line 980 when the last note of the tune begins, and that line adds the whole tune again.

**The last note is a rest, `P64`, and that is on purpose.** When BASIC adds notes, it drops the one that is playing. So we give it a tiny rest to drop. Without it, the tune would lose a note each time.

Two rules for sound with music:

- **Use `PLAY` for the noises too, and give them their own voice.** In lines 695, 750 and 780 the three empty texts skip the first three voices, and the noise uses the fourth. A noise also makes the tune skip a note. In a game you hardly notice.
- **Do not use `SOUND` while music plays.** It waits until the music has ended, or for ever.

A tune for two voices works too, but not with `ON PLAY`: then our main loop ran at less than half the speed.

---

## Step 6: The Best Score

```basic
250 ' ----- The best score so far -----
260 ON ERROR GOTO 1200:OPEN "DRAGON.HI" FOR INPUT AS #1
270 INPUT #1,BEST:LINE INPUT #1,WHO$:CLOSE #1
280 ON ERROR GOTO 0
890 PRINT " BEST";BEST;
1060 IF SCORE<=BEST THEN 1130
1070 WHILE INKEY$<>"":WEND
1080 LOCATE 13,5:PRINT "NEW BEST SCORE! YOUR NAME?"
1090 LOCATE 15,5:LINE INPUT WHO$:BEST=SCORE
1100 ON ERROR GOTO 1210:OPEN "DRAGON.HI" FOR OUTPUT AS #1
1110 PRINT #1,BEST:PRINT #1,WHO$:CLOSE #1
1120 ON ERROR GOTO 0
1130 LOCATE 17,5:PRINT "BEST:";BEST;WHO$
1140 LOCATE 19,5:PRINT "AGAIN (Y/N)?"
1150 K$=INPUT$(1):IF K$="Y" OR K$="y" THEN RUN
1200 RESUME 280
1210 LOCATE 21,5:PRINT "CANNOT SAVE IT":RESUME 1120
```

After a new best score, the game asks for your name. It keeps both in the file `DRAGON.HI`.

- `OPEN ... FOR OUTPUT` makes the file, and `PRINT #1` writes a line to it. `OPEN ... FOR INPUT` and `INPUT #1` read it.
- `LINE INPUT` takes the whole line, so that a name may have a comma.
- **The first time, there is no file yet**, and BASIC would stop with `File not found`. `ON ERROR GOTO 1200` jumps there instead, and `RESUME 280` goes on as if nothing had happened.
- Line 1210 does the same if the file cannot be written, for example on a write-protected disk.
- Line 1070 throws away the keys that you were still pressing during the game.

The file goes to the drive where you started BASIC, normally B. In the emulator the disk changes only in memory: **click `Save` at drive B** if you want to keep your score.

---

## Ideas to Try

| Idea | Change |
| :--- | :--- |
| Easier or harder | `390`: the number of lives. `610`: `V=60+SCORE/8` for faster bats |
| Other colors | `50 PALETTE 1,12:PALETTE 2,11:PALETTE 3,15` gives a red dragon, light blue bats and a white moon |
| Your own animals | Change the digits in the `DATA` lines. Keep the size of the picture |
| Another tune | `2610 DATA "MB V90 T160 O2 L8 CEGEFAGE CEGEFAGE16.P64"` |

To draw with the mouse instead, use the [Sprite Editor](https://thepublicer.github.io/mindset_computer_doc/tools/spriteeditor.html). It saves a BASIC program with your pictures in it.

---

## When It Goes Wrong

| What you see | Likely reason |
| :--- | :--- |
| `Out of DATA in 820` | A `DATA` line is missing, or a picture has too few rows |
| `Type mismatch` or a strange picture | A `DATA` line has the wrong number. BASIC reads them in the order of the numbers |
| The game gets slow | Something was added to the main loop, or an event does not give its object a new target |
| The program stops at a noise | There is a `SOUND` in it. Use `PLAY` as above |
| `CANNOT SAVE IT` | The disk is write-protected, full or not in the drive |

More in the [first tutorial](basic-game.md#when-it-goes-wrong).

---

## What Has Been Tested

Every step, the finished game and the ideas were run in Mindset_Rust with Mindset GW-BASIC 2.01: the game on BIOS 1.07 and 2.10, the ideas on 1.07. A copy that steers itself played for two and a half minutes on each without a problem. Best score, play again and the error when saving were tried on 1.07. The finished game was also played with the keys in the browser emulator. All speeds here were measured in Mindset_Rust. The tune was recorded in the emulator and compared note by note. **Nobody has run it on a real Mindset yet**, and the joystick was not tried in this game.

---

## See Also

- [Start Here: BASIC](basic-start.md): all guides and tools for BASIC, in order
- **[Your Third BASIC Game: Swarm](third-basic-game.md)**: ten fast sprites with a small machine program
- **[BASIC Cookbook](basic-cookbook.md)**: short programs for menus, effects, scrolling and more
- [Mindset BASIC Guide](basic-guide.md): all commands for objects and sound
- [Your First Game: Star Catcher](first-game.md): the next step, in assembly
- [C Starter Kit](c-starter-kit.md)
