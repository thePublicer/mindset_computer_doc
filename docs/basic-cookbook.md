# BASIC Cookbook

[← Back to README](../README.md)

Short BASIC programs to change into your own: a menu, big letters, scrolling hills, sound effects, a high-score table. They are for the Mindset's own GW-BASIC. New to it? Start with [Your First BASIC Game](basic-game.md).

| Draw | Move and ask | Sound, time and data |
| :--- | :--- | :--- |
| [Big letters](#big-letters) | [A menu](#a-menu) | [Sound effects](#sound-effects) |
| [Moving colors](#moving-colors) | [Steer with keys or joystick](#steer-with-keys-or-joystick) | [Music](#music) |
| [Your own colors](#your-own-colors) | [Scrolling hills](#scrolling-hills) | [A countdown](#a-countdown) |
| [A level from text](#a-level-from-text) | [Ask until the answer is right](#ask-until-the-answer-is-right) | [Shuffle cards](#shuffle-cards) |
| [Save and load a screen](#save-and-load-a-screen) | | [A high-score table](#a-high-score-table) |

---

## How to Use Them

**See them run:** the [BASIC cookbook disk](../tools/guides/programming.md#the-basic-cookbook-disk) has all 14 with a menu. [Download it](https://github.com/thePublicer/mindset_computer_doc/releases/download/basic-cookbook-1.0/basicbook.img), and use it with your own BASIC disk.

Each example is a whole program. Paste it into the [BASIC Editor](https://thepublicer.github.io/mindset_computer_doc/tools/basiceditor.html) and click `Try it`, or type it in.

To use one in your own program, take the lines that you need and give them other numbers. The editor's `Renumber` does that, and changes every `GOTO` and `GOSUB` to match.

**The rules that save the most time:**

- Set the `SCREEN` before `DIM OBJECT` and `GET`. The size of a picture depends on it.
- With moving objects, use `SCREEN 1`. In `SCREEN 4` they are [slow on a Mindset II](basic-guide.md#things-to-know).
- An arrow key gives **two** letters: `CHR$(0)` and then `H` (up), `P` (down), `K` (left) or `M` (right).

---

## Big Letters

```basic
10 KEY OFF:SCREEN 4:CLS
20 T$="DRAGON":S=5:X0=40:Y0=60:C=14:GOSUB 100
30 T$="PRESS A KEY":S=2:X0=72:Y0=130:C=9:GOSUB 100
40 K$=INPUT$(1):SCREEN 0:END
100 ' ----- T$ in big letters: S times as big, at X0,Y0, color C -----
110 LOCATE 1,1,0:PRINT T$;
120 FOR Y=0 TO 7:FOR X=0 TO LEN(T$)*8-1
130 IF POINT(X,Y) THEN LINE (X0+X*S,Y0+Y*S)-(X0+X*S+S-1,Y0+Y*S+S-1),C,BF
140 NEXT:NEXT
150 LOCATE 1,1:PRINT SPACE$(LEN(T$));:RETURN
```

It prints the text small, looks at each dot with `POINT`, and draws a box for each one. `S` is the size. You see the small text for a moment, so do it before the game starts.

---

## Moving Colors

```basic
10 KEY OFF:SCREEN 4:CLS
20 FOR R=90 TO 6 STEP -6:C=8+(R/6) MOD 6
30 CIRCLE (160,100),R,C:PAINT (160,100),C,C:NEXT
40 FOR I=0 TO 5:READ P(I):NEXT:DATA 1,9,11,15,11,9
50 S=S+1:FOR I=0 TO 5:PALETTE 8+I,P((I+S) MOD 6):NEXT
60 T!=TIMER:FOR W=1 TO 60:NEXT
70 IF INKEY$="" THEN 50
80 PALETTE:SCREEN 0
```

Nothing is drawn after line 30. Only the colors change places: `PALETTE 8,1` shows everything drawn in color 8 as color 1. This is a cheap way to make water, fire or a tunnel. Line 60 sets the speed.

---

## Your Own Colors

```basic
10 KEY OFF:SCREEN 4:CLS:DEFINT A-Z
20 FOR C=0 TO 15:LINE (C*20,40)-(C*20+19,160),C,BF:NEXT
30 DIM P(15),M(8):FOR I=0 TO 8:READ M(I):NEXT
40 DATA &H1E90,&HBB07,0,&H10B9,&H3100,&HB8D2,&H0A00,&HEFCD,&HCB
60 FOR I=1 TO 15:R=I\2:G=I\4:B=7-I\2:N=1:IF I>7 THEN N=12
70 W!=N*4096!+B*64+G*8+R:IF W!>32767 THEN W!=W!-65536!
80 P(I)=W!:NEXT
90 A=0:M(2)=VARPTR(P(0)):A=VARPTR(M(0)):CALL A
100 K$=INPUT$(1):SCREEN 0
```

`PALETTE` can only choose from 16 colors. The Mindset has **512**, and the BIOS can show any 16 of them at once.

- Line 60 mixes them: `R`, `G` and `B` go from 0 to 7. `N` is one of the 16 usual colors. A digital RGB monitor shows that one instead.
- Line 70 packs the four numbers into one, as in the [BIOS Reference](bios-reference.md) under `INT EFh`, `AH`=0Ah. BASIC's whole numbers end at 32767, so bigger ones must become negative.
- Line 40 is a small machine program that calls the BIOS. Line 90 puts the address of the colors into it and starts it. `A=0` comes first because a new variable would move the arrays.

---

## Save and Load a Screen

```basic
10 KEY OFF:SCREEN 4:CLS
20 FOR I=1 TO 15:CIRCLE (I*20,100),40,I:NEXT
30 DEF SEG=&HB800:BSAVE "DRAWING.PIC",0,32000
40 CLS:POKE &H774,1:BLOAD "DRAWING.PIC",0:DEF SEG
50 K$=INPUT$(1):SCREEN 0
```

Line 30 writes the whole screen to a file, and line 40 brings it back in about three seconds. `SCREEN` 1, 2 and 3 need only 16000 or 8000 bytes: see [Pictures from a File](basic-guide.md#pictures-from-a-file).

- **Do not leave out `POKE &H774,1`.** Without it BASIC hangs. The guide [explains why](basic-guide.md#pictures-from-a-file).
- The file holds the dots, not the colors. If you changed the colors, set them again.
- To show a photo, let the [Picture Converter](https://thepublicer.github.io/mindset_computer_doc/tools/pictures.html) write the file and the program.

---

## A Level from Text

```basic
10 KEY OFF:SCREEN 4:CLS:DIM B%(200),L%(200),G%(200)
20 LINE (0,0)-(15,15),6,BF:LINE (0,7)-(15,7),8:LINE (4,0)-(4,7),8:LINE (12,8)-(12,15),8:GET (0,0)-(15,15),B%:CLS
30 LINE (3,0)-(3,15),14:LINE (12,0)-(12,15),14:FOR Y=2 TO 14 STEP 4:LINE (3,Y)-(12,Y),14:NEXT:GET (0,0)-(15,15),L%:CLS
40 CIRCLE (7,7),5,11:PAINT (7,7),11:GET (0,0)-(15,15),G%:CLS
50 FOR Y=0 TO 11:READ R$:FOR X=0 TO 19
60 C$=MID$(R$,X+1,1)
70 IF C$="#" THEN PUT (X*16,Y*16),B%,PSET
80 IF C$="H" THEN PUT (X*16,Y*16),L%,PSET
90 IF C$="*" THEN PUT (X*16,Y*16),G%,PSET
100 NEXT:NEXT
110 K$=INPUT$(1):SCREEN 0:END
200 DATA "####################"
210 DATA "#..................#"
220 DATA "#..*...........*...#"
230 DATA "#######H############"
240 DATA "#......H...........#"
250 DATA "#......H.....*.....#"
260 DATA "##############H#####"
270 DATA "#.............H....#"
280 DATA "#....*........H....#"
290 DATA "####H###############"
300 DATA "#...H............*.#"
310 DATA "####################"
```

`#` is a wall, `H` a ladder, `*` a coin. Each picture is drawn once in the corner, kept with `GET` and then copied with `PUT`. In your game, `MID$` also tells you what is at a place, so you can test for walls.

---

## A Menu

```basic
10 KEY OFF:SCREEN 1:CLS:N=4:DIM M$(4)
20 FOR I=1 TO N:READ M$(I):LOCATE 5+I*2,12,0:PRINT M$(I):NEXT
30 DATA "NEW GAME","HIGH SCORES","HELP","QUIT"
40 C=1
50 LOCATE 5+C*2,9:PRINT "->"
60 K$=INKEY$:IF K$="" THEN 60
70 IF K$=CHR$(13) THEN 120
80 LOCATE 5+C*2,9:PRINT "  "
90 IF K$=CHR$(0)+"H" THEN C=C-1:IF C=0 THEN C=N
100 IF K$=CHR$(0)+"P" THEN C=C+1:IF C>N THEN C=1
110 GOTO 50
120 LOCATE 18,9:PRINT "YOU CHOSE ";M$(C)
130 K$=INPUT$(1):SCREEN 0
```

Up and down move the arrow, and Return chooses. For your own menu, change the words in line 30, and `N` and `DIM` in line 10. `C` is the choice, so `ON C GOTO 1000,2000,3000,4000` can go on from there.

---

## Steer with Keys or Joystick

```basic
10 KEY OFF:SCREEN 1:CLS:DEFINT A-Z
20 LINE (0,0)-(15,11),2,BF:DIM OBJECT BOX(16,12):GET (0,0)-(15,11),BOX:CLS
30 LOCATE 1,1,0:PRINT "ARROWS OR JOYSTICK, ESC ENDS"
40 DEF OBJECT 1 AS BOX:OBJECT 1,1=160,2=100,3=160,4=100,10=120:ACTIVATE 1
50 S=STICK(0):T=STICK(1):IF S<>OLDS OR T<>OLDT THEN OLDS=S:OLDT=T:DX=S:DY=-T:GOSUB 200
60 K$=INKEY$:IF K$="" THEN 50
70 IF K$=CHR$(27) THEN DEACTIVATE:SCREEN 0:END
80 DX=0:DY=0:IF LEN(K$)=2 THEN K$=MID$(K$,2) ELSE K$=""
90 IF K$="K" THEN DX=-1 ELSE IF K$="M" THEN DX=1 ELSE IF K$="H" THEN DY=-1 ELSE IF K$="P" THEN DY=1
100 GOSUB 200:GOTO 50
200 ' ----- Go towards DX,DY until the edge. 0,0 stops -----
210 X=OBJECT(1,1):Y=OBJECT(1,2):R=400
220 IF DX>0 THEN R=310-X ELSE IF DX<0 THEN R=X-10
230 IF DY>0 THEN IF 190-Y<R THEN R=190-Y
240 IF DY<0 THEN IF Y-20<R THEN R=Y-20
250 IF DX=0 AND DY=0 THEN R=0
260 IF R<0 THEN R=0
270 OBJECT 1,3=X+DX*R,4=Y+DY*R:RETURN
```

The box goes on until you press another key. The Mindset moves it, and BASIC only says where to: line 270 sends it to the edge, or to where it is now. `R` is how far the edge is.

Read `STICK(0)` first, as `STICK(1)` gives what that one found.

---

## Scrolling Hills

```basic
10 KEY OFF:SCREEN 1:CLS:DEFINT A-Z
20 DIM OBJECT HILL(160,40),TREE(20,30)
30 CIRCLE (80,70),75,1:PAINT (80,30),1:LINE (0,40)-(160,140),0,BF
40 GET (0,0)-(159,39),HILL:CLS
50 LINE (8,14)-(11,29),2,BF:CIRCLE (10,9),8,3:PAINT (10,9),3
60 GET (0,0)-(19,29),TREE:CLS
70 LINE (0,160)-(319,170),2,BF
80 FOR N=1 TO 3:DEF OBJECT N AS HILL:OBJECT N,1=N*160-160,2=140,3=-80,4=140,10=20:NEXT
90 DEF OBJECT 4 AS TREE:OBJECT 4,1=340,2=145,3=-20,4=145,10=60
100 ON ARRIVAL GOSUB 200:ARRIVAL ON:ACTIVATE
110 IF INKEY$="" THEN 110
120 ARRIVAL OFF:DEACTIVATE:SCREEN 0:END
200 ARRIVAL OFF:FOR N=1 TO 3
210 IF OBJECT(N,1)<=-80 THEN OBJECT N,1=OBJECT(N,1)+480
220 NEXT:IF OBJECT(4,1)<=-20 THEN OBJECT 4,1=340
230 ARRIVAL ON:RETURN
```

Three hills and a tree are [objects](basic-guide.md#objects-sprites-that-move-by-themselves). When a hill has left on the left side, line 210 puts it back on the right. The tree is faster, so it seems nearer.

`OBJECT(N,1)+480` keeps the distance between the hills: 3 hills of 160 dots.

---

## Ask until the Answer Is Right

```basic
10 LOW=1:HIGH=8:Q$="HOW MANY PLAYERS":GOSUB 100:PRINT "OK,";N;"PLAYERS"
20 Q$="PLAY WITH MUSIC":GOSUB 200:PRINT "MUSIC: ";MID$("NO YES",1-3*YES,3)
30 END
100 ' ----- Asks Q$ until N is a whole number from LOW to HIGH -----
110 PRINT Q$;" (";MID$(STR$(LOW),2);"-";MID$(STR$(HIGH),2);")";:LINE INPUT "? ";A$
120 N=VAL(A$):IF N=INT(N) AND N>=LOW AND N<=HIGH THEN RETURN
130 PRINT "PLEASE TRY AGAIN":GOTO 110
200 ' ----- Asks Q$. YES is -1 or 0 -----
210 PRINT Q$;" (Y/N)? ";
220 K$=INKEY$:IF K$="" THEN 220
230 A=INSTR("YyNn",K$):IF A=0 THEN 220
240 YES=(A<3):PRINT MID$("YESNO ",1-3*(A>2),3):RETURN
```

`LINE INPUT` takes anything, so a wrong answer does not give BASIC's `?Redo from start`. Line 230 finds the key in `YyNn`.

---

## Sound Effects

```basic
10 PRINT "1 LASER  2 COIN  3 EXPLOSION":PRINT "4 JUMP   5 ALARM  ESC ENDS"
20 K$=INKEY$:IF K$="" THEN 20
30 IF K$=CHR$(27) THEN END
40 ON VAL(K$) GOSUB 100,200,300,400,500
50 GOTO 20
100 FOR F=2400 TO 400 STEP -200:SOUND F,.5:NEXT:RETURN
200 PLAY "MF T200 O4 L32 B L8 >E":RETURN
300 FOR V=250 TO 10 STEP -20:SOUND 60+RND*200,.6,V:NEXT:RETURN
400 FOR F=200 TO 800 STEP 60:SOUND F,.4:NEXT:RETURN
500 FOR I=1 TO 3:SOUND 900,3:SOUND 600,3:NEXT:RETURN
```

The program waits while a sound plays. During a game that is too long, and `SOUND` does not go together with music. Then use a very short `PLAY` on voice 4: `PLAY "","","","MB V200 O4 L64 CE"`.

---

## Music

You do not have to write the notes yourself. The [Sound Playground](https://thepublicer.github.io/mindset_computer_doc/tools/playground.html) turns a **MIDI file** or a song into a BASIC program. On the *Song* tab, open the file and look under *For BASIC*. [How it works](../tools/guides/sound.md#tunes-for-basic). It can also save the music of a BASIC program [as a MIDI file](../tools/guides/sound.md#music-from-a-basic-program).

To write one by hand, this repeats a tune while your program goes on:

```basic
10 T$="MB T140 O2 L8 CEGEFAGE CEGEFAGE16.P64"
20 CLS:PLAY T$:ON PLAY(1) GOSUB 100:PLAY ON
30 N=N+1:LOCATE 5,5:PRINT N:IF INKEY$="" THEN 30
40 PLAY OFF:END
100 PLAY T$:RETURN
```

The tune must end with a short rest such as `P64`, for one voice. [Why](basic-guide.md#sound).

---

## A Countdown

```basic
10 CLS:LEFT=10:ON TIMER(1) GOSUB 100:TIMER ON
20 LOCATE 5,5:PRINT "TYPE AS MANY LETTERS AS YOU CAN"
30 K$=INKEY$:IF K$<>"" THEN N=N+1:LOCATE 9,5:PRINT N
40 IF LEFT>0 THEN 30
50 TIMER OFF:LOCATE 11,5:PRINT "TIME IS UP:";N;"LETTERS":END
100 LEFT=LEFT-1:LOCATE 7,5:PRINT "SECONDS:";LEFT;" ":RETURN
```

`ON TIMER(1)` jumps to line 100 every second, whatever the program does just then. Line 40 only looks at the result.

---

## Shuffle Cards

```basic
10 RANDOMIZE TIMER:DIM C(52)
20 FOR I=1 TO 52:C(I)=I-1:NEXT
30 FOR I=52 TO 2 STEP -1:J=INT(RND*I)+1:SWAP C(I),C(J):NEXT
40 FOR I=1 TO 5
50 V=C(I) MOD 13:S=C(I)\13
60 PRINT MID$("A 2 3 4 5 6 7 8 9 10J Q K ",V*2+1,2);" OF ";MID$("SPADES  HEARTS  DIAMONDSCLUBS   ",S*8+1,8)
70 NEXT
```

Line 30 is the fair way to shuffle: it takes each card and swaps it with one that has not had its turn. No card comes twice. It also works for questions in a quiz.

---

## A High-Score Table

```basic
10 DIM S(5),N$(5):GOSUB 100
20 INPUT "YOUR SCORE (0 ENDS)";S:IF S=0 THEN END
30 GOSUB 200:GOSUB 300:GOTO 20
100 ' ----- Read the table. The first time there is none -----
110 ON ERROR GOTO 150:OPEN "SCORES.DAT" FOR INPUT AS #1
120 FOR I=1 TO 5:INPUT #1,S(I):LINE INPUT #1,N$(I):NEXT:CLOSE #1
130 ON ERROR GOTO 0:RETURN
150 RESUME 130
200 ' ----- Put S in, if it is good enough, and save -----
210 IF S<=S(5) THEN PRINT "NOT GOOD ENOUGH":RETURN
220 LINE INPUT "YOUR NAME? ";N$
230 FOR I=5 TO 2 STEP -1:IF S>S(I-1) THEN S(I)=S(I-1):N$(I)=N$(I-1):NEXT
240 S(I)=S:N$(I)=N$
250 OPEN "SCORES.DAT" FOR OUTPUT AS #1
260 FOR I=1 TO 5:PRINT #1,S(I):PRINT #1,N$(I):NEXT:CLOSE #1:RETURN
300 ' ----- Show it -----
310 FOR I=1 TO 5:PRINT I;:PRINT USING "##### ";S(I);:PRINT N$(I):NEXT:RETURN
```

The five best are in the file `SCORES.DAT`. The first time there is no file, and line 110 catches the error. In the emulator, click `Save` at the drive to keep the disk.

---

## What Has Been Tested

All 14 programs were run in Mindset_Rust with Mindset GW-BASIC 2.01, on BIOS 1.07 and 2.10. All were also started from the disk's menu, with the real arrow keys for the menu and for steering, and each came back to it. Steering was tried with a joystick, too. **Nobody has run them on a real Mindset yet**, and the colors of a real monitor may differ.

---

## See Also

- [Start Here: BASIC](basic-start.md): all guides and tools for BASIC, in order
- [Mindset BASIC Guide](basic-guide.md): all commands for objects, sound and the joystick
- [Your Second BASIC Game](second-basic-game.md): several of these ideas in one game
- [BIOS Cookbook](bios-cookbook.md) and [C Cookbook](c-cookbook.md): the same idea in assembly and C
