# Your First BASIC Game: Wallball

[← Back to README](../README.md)

This tutorial builds a small game in the Mindset's own BASIC, about 60 short lines in five steps. A ball flies back from a wall, you hit it with a paddle, and it gets faster as you score. You write it in your web browser, and every step already runs.

![Wallball: the ball on its way to the paddle](images/basic-game.png)

You need no experience with the Mindset or with BASIC. The Mindset moves the ball and the paddle by itself, so the game needs little code.

| Step | You add |
| :---: | :--- |
| 1 | The court, and pictures of the ball and the paddle |
| 2 | A ball that flies |
| 3 | A paddle that you steer |
| 4 | Hits, a score and more speed |
| 5 | Lives and "game over" |

The finished game is [`wallball.txt`](../tools/examples/wallball.txt). In the BASIC Editor, choose `Game: Wallball` under `Example`.

---

## What You Need

- **The [BASIC Editor](https://thepublicer.github.io/mindset_computer_doc/tools/basiceditor.html)** in your web browser.
- **A Mindset**, or the [emulator in your browser](emulator-guide.md#in-the-browser) with your own `boot.rom`.
- **Your own disks** with MS-DOS and with Mindset GW-BASIC 2.01. The image of the BASIC disk must be an `.IMD` with all 41 tracks ([why](basic-guide.md#starting)).

**Start BASIC once.** Put MS-DOS in drive A and the BASIC disk in drive B, switch on, and type `B:` and `BASIC`. When it says `Ok`, leave it like that.

**Write the game.** Clear the editor and type `WALLBALL` as the name. Every step below has some lines to add. **Copy them and paste them below the others.** BASIC goes by the numbers in front, so the order in the editor does not matter.

**Try each step.** Click `Try it`, which puts your program into drive B of the emulator. Then type this in BASIC:

```
RUN "B:WALLBALL"
```

`Esc` ends the program. On a real Mindset, save the disk and write it to a floppy instead.

---

## Step 1: The Court

```basic
10 ' WALLBALL - a small game for Mindset GW-BASIC
20 ' Joystick, or up and down arrow keys. Esc ends the game.
30 DEFINT A-Z
40 KEY OFF:SCREEN 1:CLS:RANDOMIZE TIMER
50 PALETTE 1,14:PALETTE 2,9:PALETTE 3,15
100 ' ----- Draw the pictures and keep them in arrays -----
110 DIM OBJECT BALL(13,13),PADDLE(7,33)
120 CIRCLE (6,6),5,1:PAINT (6,6),1
130 GET (0,0)-(12,12),BALL:CLS
140 LINE (0,0)-(6,32),3,BF
150 GET (0,0)-(6,32),PADDLE:CLS
200 ' ----- The court -----
210 LINE (0,12)-(319,15),2,BF
220 LINE (0,196)-(319,199),2,BF
230 LINE (312,12)-(319,199),2,BF
400 ' ----- Main loop: move the paddle -----
410 K$=INKEY$:IF K$=CHR$(27) THEN 900
490 GOTO 410
900 ' ----- The end -----
940 DEACTIVATE:SCREEN 0
```

You see a blue court, open on the left. `Esc` ends it.

| Line | What it does |
| :--- | :--- |
| 10, 20 | Everything after `'` is a note for people. BASIC skips it |
| 30 | All variables hold whole numbers, which is faster |
| 40 | Hides the list of keys at the bottom, chooses 320×200 dots in 4 colors, and clears the screen. `RANDOMIZE TIMER` makes every game different |
| 50 | Color 1 becomes yellow (14), 2 blue (9) and 3 white (15) |
| 110 | Makes room for two pictures: 13×13 and 7×33 dots |
| 120, 130 | Draws a filled circle in the corner, keeps it in `BALL`, and clears the screen |
| 140, 150 | The same for the paddle. `BF` means a filled box |
| 210–230 | The three walls |
| 410, 490 | Waits for a key, again and again. `CHR$(27)` is `Esc` |
| 940 | Goes back to text |

The numbers leave gaps, so that later steps fit in between.

> **Why only 4 colors?** `SCREEN 4` has 16, but there a Mindset II moves objects [very slowly](basic-guide.md#things-to-know). With `SCREEN 1` the game is equally good on both.

---

## Step 2: A Ball That Flies

```basic
300 ' ----- Object 1 is the ball, 2 is the paddle -----
310 DEF OBJECT 1 AS BALL
320 OBJECT 1,1=160,2=104,3=304,4=60,10=120
330 ON ARRIVAL(1) GOSUB 500:ARRIVAL ON
390 ACTIVATE
500 ' ----- The ball has arrived -----
510 IF OBJECT(1,1)<>OBJECT(1,3) THEN RETURN
530 OBJECT 1,3=308-OBJECT(1,3),4=INT(RND*150)+30
540 RETURN
910 COLLISION OFF:ARRIVAL OFF:STOP OBJECT
```

The ball now flies from side to side, without end. Line 320 has the important numbers:

| Number of the object | Value | Meaning |
| :---: | :---: | :--- |
| 1, 2 | 160, 104 | Where it is: X and Y of its middle |
| 3, 4 | 304, 60 | Where it goes |
| 10 | 120 | Its speed, in dots per second |

`ACTIVATE` shows it and lets it go. From then on BASIC moves it, while your program does other things.

When the ball gets there, BASIC jumps to line 500. That is what `ON ARRIVAL` says. Line 530 gives the ball a new place to go: 308 − 304 = 4 is the left side, and 308 − 4 = 304 the right one. The height is chosen by chance, from 30 to 179.

**Line 510 looks strange, but is needed.** BASIC can report an arrival once more when the ball is already on its way back. So we check that it really is where it should be.

---

## Step 3: The Paddle

```basic
340 DEF OBJECT 2 AS PADDLE
350 OBJECT 2,1=24,2=104,3=24,4=104,10=150
420 IF K$=CHR$(0)+"H" THEN K=1 ELSE IF K$=CHR$(0)+"P" THEN K=-1 ELSE IF K$<>"" THEN K=0
430 D=STICK(0):D=STICK(1):IF D=0 THEN D=K ELSE K=0
440 IF D=OLD THEN 490
450 OLD=D:Y=OBJECT(2,2)
460 IF D>0 THEN Y=33 ELSE IF D<0 THEN Y=178
470 OBJECT 2,4=Y
```

Steer it with a joystick, or tap the up or down arrow key. Any other key stops it. The ball still flies through.

- The arrow keys give two characters: `CHR$(0)` and then `H` for up or `P` for down.
- `STICK(1)` is 1 for up, −1 for down and 0 in the middle. Always read `STICK(0)` first: that call looks at the joystick.
- Line 440 does nothing as long as you keep the direction. That leaves more time for the ball.
- **You do not move the paddle. You tell it where to go:** to the top (33), to the bottom (178), or to where it is now, which stops it.

---

## Step 4: Hits and a Score

```basic
360 ON COLLISION(1,2) GOSUB 600:COLLISION ON
370 LIVES=3:GOSUB 800
600 ' ----- The ball has hit the paddle -----
610 IF OBJECT(1,3)>160 THEN RETURN
620 OBJECT 1,3=304,4=INT(RND*150)+30
630 SCORE=SCORE+10:SOUND 880,1
640 OBJECT 1,10=120+SCORE/2
650 GOTO 800
800 ' ----- Show the score -----
810 LOCATE 1,1,0:PRINT "SCORE";SCORE;" LIVES";LIVES;
820 RETURN
```

Now the paddle sends the ball back. Each hit gives 10 points and makes the ball a little faster.

- `ON COLLISION(1,2)` jumps to line 600 when objects 1 and 2 touch.
- They touch for a moment, not just once. Line 610 ignores the ball when it is already flying to the right.
- `SOUND 880,1` is a short, high beep.
- `GOTO 800` shows the score. The `RETURN` in line 820 then goes back to the main loop, for the hit too. The 0 in `LOCATE 1,1,0` hides the cursor.

> **The ball has color 1 for a reason.** BASIC only notices a hit if the object with the **lower** number has an odd color, such as 1 or 3. With color 2 the ball would fly through the paddle.

---

## Step 5: Lives and the End

```basic
415 IF LIVES=0 THEN 900
520 IF OBJECT(1,1)<160 THEN 700
700 ' ----- Missed -----
710 LIVES=LIVES-1:SOUND 110,4
720 OBJECT 1,1=160,2=104,3=304,4=INT(RND*150)+30
730 GOTO 800
920 LOCATE 12,16:PRINT "GAME OVER"
930 FOR I=1 TO 3000:NEXT
```

If the ball arrives on the left, the paddle has missed it. Line 520 then goes to 700, which takes a life, gives a low tone and puts the ball back in the middle. After three misses line 415 ends the game. It fits into the gap between 410 and 420.

Line 910 has been there since step 2. It turns the events off before the end, or they would still jump into your program.

**That is the whole game.** The best way to learn more is to change it. After that, build [a bigger one](second-basic-game.md).

---

## Ideas to Try

| Idea | Change |
| :--- | :--- |
| A slower start | In line 320, change `10=120` to `10=80`, and in line 640 change `120` to `80` |
| A smaller paddle | In line 110 `PADDLE(7,21)`, and in lines 140 and 150 `(6,20)` |
| A tune at the start | `380 PLAY "MB T180 O3 L8 CEG>C"` |
| Play again | `950 PRINT "AGAIN (Y/N)?":K$=INPUT$(1):IF K$="Y" OR K$="y" THEN RUN` |
| Aim with the edge of the paddle | See below |

To aim, replace line 620 with these. The ball flies up if it hits the upper half, and down if it hits the lower one:

```basic
620 Y=OBJECT(1,2)+(OBJECT(1,2)-OBJECT(2,2))*6
622 IF Y<30 THEN Y=30 ELSE IF Y>179 THEN Y=179
624 OBJECT 1,3=304,4=Y
```

---

## When It Goes Wrong

| What you see | Likely reason |
| :--- | :--- |
| `Syntax error in 460` | A typing mistake in that line. BASIC shows the line, and you can correct it in the editor |
| `File not found` | The disk in drive B is still the BASIC disk, or the name is another one. `FILES "B:*.BAS"` lists what is there |
| `Undefined line number in 370` | Lines are missing. The editor lists jumps to lines that do not exist |
| The ball flies through the paddle | It has an even color, or line 360 is missing |
| The screen stays in a strange mode | Type `SCREEN 0` |
| The keys do nothing in the emulator | Click its screen first |

---

## What Has Been Tested

Every step, the finished game and all the ideas above were run in Mindset_Rust with Mindset GW-BASIC 2.01, on BIOS 1.07 and 2.10. A copy that steers itself played for two and a half minutes on each. The finished game was also played with the arrow keys in the browser emulator. Nobody has run it on a **real Mindset** yet, and the joystick was not tried in this game.

---

## See Also

- [Start Here: BASIC](basic-start.md): all guides and tools for BASIC, in order
- **[Your Second BASIC Game: Dragon](second-basic-game.md)**: animation, several enemies, music, and a best score on the disk
- [BASIC Cookbook](basic-cookbook.md): short programs to copy into your own
- [Mindset BASIC Guide](basic-guide.md): all commands for objects, sound and the joystick
- [BASIC Editor](../tools/guides/programming.md#basic-editor-in-the-browser)
- [Your First Game: Star Catcher](first-game.md): in assembly
