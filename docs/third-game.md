# Your Third Game: Reef Run

[← Back to README](../README.md)

This tutorial builds a scrolling game. You steer a fish over a coral reef that drifts by, collect pearls, and stay clear of urchins, jellyfish and sharks until you are home.

![Reef Run: a gap between urchins](images/third-game.png)

It continues from [Your Second Game](second-game.md). New here are scrolling, two kinds of letters of your own, a tune and sound effects at the same time, and how to find out whether every picture is finished in time. All pictures, letters and sounds come from the [browser tools](https://thepublicer.github.io/mindset_computer_doc/tools/start.html).

To play the finished game first, [download it](https://github.com/thePublicer/mindset_computer_doc/releases/tag/games-1.0): `reefrun.bin` is the cartridge.

| Step | You add | Finished source |
| :---: | :--- | :--- |
| 1 | A sea floor that scrolls smoothly | [`step1.asm`](../examples/third-game/step1.asm) |
| 2 | A fish with four pictures | [`step2.asm`](../examples/third-game/step2.asm) |
| 3 | Pearls and animals that come in from the level | [`step3.asm`](../examples/third-game/step3.asm) |
| 4 | Collecting, lives and a score in your own letters | [`step4.asm`](../examples/third-game/step4.asm) |
| 5 | A tune, effects, a title and a cartridge | [`reefrun.asm`](../examples/third-game/reefrun.asm) |

Each source file is complete and runs by itself. The text explains the interesting parts, so keep the file open next to it.

---

## What You Need

The same as for the [first game](first-game.md#what-you-need): Yasm or NASM, Python 3 and an emulator. Build and run a step like this, from the repository's main folder:

```bash
yasm -f bin -I examples/third-game/ examples/third-game/step1.asm -o step1.com
tools/makecart.py build step1.com -o step1.bin
mindset --bios boot.rom --cart1 step1.bin
```

You can also do the last part in the browser: the Cartridge Builder turns the `.com` file into a cartridge, and the Disk Builder puts it on a floppy image.

### The parts

The data is already in the folder, so you can build at once. To change something, open its project in the tool, change it, and save it again as `.ASM` under the same name.

| Project | Open it in | Gives |
| :--- | :--- | :--- |
| [`reef.json`](../examples/third-game/reef.json) | Level Editor | `reef.asm`: colors, tiles and the map |
| [`fish.json`](../examples/third-game/fish.json) | Sprite Editor | `fish.asm`: four pictures of the fish |
| [`letters.json`](../examples/third-game/letters.json) | Font Editor | `letters.asm`: the letters for the score |
| [`big.json`](../examples/third-game/big.json) | Font Editor | `big.asm`: larger letters for the title |
| [`tune.txt`](../examples/third-game/tune.txt) | Sound Playground (copy the text into *Song*) | `tune.asm` |
| The effects *coin*, *hit* and *powerup* | Sound Playground | `coin.asm`, `hit.asm`, `powerup.asm` |

**Draw the level first.** The screen has one set of 16 colors for everything. When the level's colors are right, click *Colors from a project* in the Sprite Editor and choose `reef.json`. The fish then uses the same 16.

---

## Step 1: A Reef That Moves

### Why not move the whole picture?

Some computers can scroll the picture in hardware. The Mindset cannot: to move something, you must draw it again. In 16 colors a whole screen takes longer than a frame, even with the graphics chip ([Graphics Speed Guide](graphics-speed.md)).

So the game is designed around this. **Plain areas look the same wherever they are**, and need no drawing at all. The water is plain. So is the lowest strip of sand. Only one strip of 16 lines has a pattern, and only that one moves. The eye still sees a whole reef drifting by.

### The belt

The moving strip is kept in memory, as a picture that is one tile wider than the screen. Think of a conveyor belt that runs in a circle. When a tile has left on the left, its place on the belt is free, and the next tile of the level goes there. It then comes in on the right.

```
the belt:      | 21 | 22 |  2 |  3 |  4 | ... | 20 |
                           ^ the screen's left edge
on the screen: |  2 |  3 |  4 | ... | 20 | 21 | 22 |
```

`belt_x` is the place on the belt that is at the screen's left edge. The strip on the screen is made of two pieces: from there to the end of the belt, and then from its beginning. The list for the graphics chip has one block for each, and one call copies both:

```asm
draw_belt:
        mov     ax,[belt_x]
        mov     [belt_blocks+6],ax
        neg     ax
        add     ax,WIDE*16      ; so much is left of the belt
        mov     cx,1
        cmp     ax,320
        jae     .one
        mov     [belt_blocks+14],ax
        mov     [belt_blocks+30],ax     ; the second piece goes to its right
        neg     ax
        add     ax,320
        mov     [belt_blocks+34],ax
        inc     cx
        jmp     .copy
.one:   mov     word [belt_blocks+14],320
.copy:  call    solid
```

The third number of a block says where in the picture to start. It can be any pixel, so the reef can move by 2 pixels per frame. That is 120 pixels a second.

Every 8 frames, a whole tile has gone by, and `scroll_reef` fetches the next column of the level:

```asm
        test    ax,15           ; has a whole tile left the screen?
        jnz     .done
        shr     ax,4
        add     ax,WIDE-1       ; then the next column of the level comes in
        cmp     ax,[reef_width]
```

The belt is ordinary memory, so the processor writes the new tile there itself:

```asm
.line:  mov     cx,4
        rep     movsw
        add     di,BELT-8
        dec     dx
        jnz     .line
```

A line of a tile has 8 bytes, which is 4 words. Then `DI` skips to the next line of the belt.

---

## Step 2: The Fish

The Sprite Editor's file has the pictures one after the other, and constants for their number and size. Finding the right one is a multiplication:

```asm
        mov     ax,[frames]     ; another picture every 8 frames
        shr     ax,3
        and     ax,fish_frames-1
        imul    ax,fish_frame_bytes
        add     ax,fish_pixels
        mov     [sprites],ax
```

The `and` works because there are 4 pictures. For a number that is not a power of two, count up and start again at 0.

Everything is drawn in two rounds. First the old places are filled with water, then the new pictures go on top. `plan` prepares both lists after the movement, so that `draw` can start the moment the last line has been shown:

```asm
draw:   call    solid           ; or color 0 would rub out nothing
        mov     bx,rubs
```

That first line matters. Color 0 is water, but it is also the color that a *transparent* copy leaves out. In transparent mode, boxes of water rub out nothing at all, and crumbs of every sprite stay behind. The transfer mode stays as the last call left it, so **set it before you draw**, and do not trust that it is still right.

The arrow keys start the fish in a direction, and any other key stops it. The joystick works at the same time.

---

## Step 3: The Level Brings the Animals

In the Level Editor, `reef.json` shows the whole journey: 240 tiles from left to right, half a minute of game. Rows 0 to 9 are water with pearls and animals. Row 10 is the moving strip. Row 11 is only there to look right in the editor.

As in the second game, the program looks at the tiles' types:

| Type | Meaning | What it does |
| :---: | :--- | :--- |
| 0 | Water or floor | Nothing |
| 1 | Pearl | Drifts by |
| 2 | Urchin | Drifts by |
| 3 | Jellyfish | Swims up and down |
| 4 | Shark | Comes twice as fast |

When a new column comes in, every tile in it with a type becomes a **thing**: an entry in a list with its type, place, age and first picture. So you decide in the editor what comes when, and the program never has to change.

```asm
.free:  mov     [di],ax         ; what it is
        mov     word [di+2],320 ; x
        mov     [di+4],dx       ; y
        mov     word [di+6],0   ; its age
        mov     [di+8],bx       ; its first picture
```

A type of 0 marks a free entry. A thing that has left on the left gets it, and its place can be used again. The list has room for 12. If it is full, the program leaves the new thing out, so do not put more than that into any 22 columns.

The animals have two pictures each, which are neighbors in the tile list.

### The topmost first

With seven or fewer things, this works. With more, some of them flicker, or are missing from single pictures.

The reason is time. The screen is sent from top to bottom, again and again. After the last line there is a break of about 4 ms, and drawing starts there. Ten sprites take longer. If the last one in the list is near the top of the screen, that line has already been sent, *after* the old picture was rubbed out and *before* the new one was drawn.

The cure costs almost nothing: draw the things in the order in which the screen shows them. The upper ones are finished in the break, and the lower ones still have time while the upper lines are being sent.

Sorting sounds slow, but the order hardly changes from one picture to the next. One pass over the list is enough, and it swaps only neighbors:

```asm
.sort:  mov     bx,[si]
        mov     di,[si+2]
        mov     ax,[di+4]
        cmp     ax,[bx+4]       ; is the second one higher up?
        jae     .fine
        mov     [si],di         ; then swap them
        mov     [si+2],bx
.fine:  sub     si,2
        loop    .sort
```

It goes from the end to the start, so a new thing that belongs at the top gets there in a single pass.

---

## Step 4: A Game

### Touching

`meet` compares the middles of the fish and a thing. One unsigned comparison checks both sides, as in the first game:

```asm
meet:   mov     ax,[si+2]       ; how far apart are the middles?
        sub     ax,[fish_x]
        sub     ax,4            ; the fish is 8 pixels wider
        mov     dx,[si+4]
        sub     dx,[fish_y]
        add     ax,14           ; less than 15 sideways,
        cmp     ax,28
        ja      .done
```

A pearl gives up its entry. Anything else takes a life, and the fish blinks for a second and a half, in which nothing can hurt it.

### Your own letters

`BLT String` writes with any font. It needs the address of the data that the Font Editor saved, and the segment of the program filled in once at the start:

```asm
strings:
        push    bx
        push    cx
        mov     bx,[font]       ; Set Font Pointer
        mov     ah,1Fh
        int     0EFh
        mov     bx,0100h        ; Set Transfer Mode: transparent
        mov     ah,02h
        int     0EFh
        pop     cx
        pop     bx
        mov     dh,0            ; from left to right
        xor     si,si
        xor     di,di
        mov     ax,2100h        ; BLT String
        int     0EFh
        mov     ah,18h          ; wait for the graphics chip
        int     0EFh
        ret
```

A string is a block of five words: x, y, length, address and segment. Several blocks can go in one call. The color is in `DL`, twice, because a byte holds two pixels.

The letters have different widths. To put a text in the middle, `text` adds up the widths that are stored in the font.

### Write only what changes

Each letter takes about a quarter of a millisecond. The whole line with `PEARLS 00 LIVES 3` would take several milliseconds, and the frame in which you catch a pearl would come too late. So the words are written once, when a game starts. After that only the digits are rubbed out and written again, and only when they have changed.

---

## Step 5: Music, Title and Cartridge

### A tune and effects together

The sound chip has several modes, and all voices share the same one. The effects of the Sound Playground use **mode 2**, because only that has noise. Songs normally use mode 1. If a game wants both, write the song for mode 2. It has three voices. The effects use voice 1, so give the tune voices 2 and 3:

```
; The tune of Reef Run. Mode 2 leaves voice 1 free for the sound effects.
mode 2
tempo 140
volume 150

2: G4 C5 E5 C5 | D5 B4 G4/2 | A4 C5 F5 E5 | D5/3 R
2: G4 C5 E5 G5 | F5 D5 B4/2 | C5 E5 D5 B4 | C5/3 R
3: C3/2 G3/2   | G2/2 D3/2  | F2/2 C3/2   | G2/2 G3/2
3: C3/2 E3/2   | G2/2 G3/2  | G2/2 G3/2   | C3/2 C3 R
```

Both kinds of file have the same form. It is a list of events, each with a frame number, a mask, and all 26 registers of the chip. The mask says which of the registers to change. That makes it easy to play two lists at once: each player keeps only the bits that belong to it.

```asm
TUNE_BITS   equ 0000000110011000b
EFFECT_BITS equ 1111111001100111b
```

```asm
        mov     bx,[si+2]       ; the registers it wants to change,
        and     bx,[di+6]       ; as far as they belong to this player
        add     si,4
        mov     [di],si
        add     word [di],26
        jmp     set_sound
```

The same routine plays both. At the end, the tune starts again and an effect falls silent.

The first event of the tune is written once with all bits, before anything else. It sets the registers that nobody changes later.

### The title

Large letters take a lot of memory: 128 bytes for one of 16×16 pixels. `big.json` was made from the small font with *Twice the size*, and has only the 16 characters that `REEF RUN`, `GAME OVER` and `HOME AT LAST!` need. The shadow is the same text in dark blue, written first and two lines lower.

### The cartridge

```bash
yasm -f bin -I examples/third-game/ examples/third-game/reefrun.asm -o reefrun.com
tools/makecart.py build reefrun.com -o reefrun.bin
mindset --bios boot.rom --cart1 reefrun.bin
```

The program has about 14 KB, so it fits into two 8 KB EPROMs.

**Controls:** a joystick, or the arrow keys, with any other key to stop. The space bar or a button starts the game, and Esc quits.

---

## Is Every Picture Finished in Time?

You cannot see a late frame in a screenshot, and on a fast emulator window you hardly notice one. So let the program count. While it waits for the next frame, it has nothing to do, and can count how often it goes round:

```
.wait:  inc     word [spins]
        cmp     ax,[frames]
        je      .wait
```

Write `spins` and `frames` into a table in every frame, and look at the table afterwards. If `frames` went up by 2, a frame was late. If `spins` is close to 0, one soon will be.

This is how two faults in this game were found. In the first version the moving strip had 32 lines and the whole score line was written again for every pearl. Then about 3 of 100 frames came too late. With 16 lines and only the digits, more than a quarter of the time is left over in an average frame.

---

## Make Your Own Reef

Change the projects in the browser tools, save them as `.ASM`, and build again. The code expects a few things:

- The map is 12 tiles high, with tiles of 16×16 pixels. It can be up to 256 wide.
- Row 10 has only floor tiles, and rows 0 to 9 have only water, pearls and animals.
- Color 0 is the water. Color 5 is the plain sand; the constant `SAND` draws it.
- The second picture of a pearl or an animal is the tile right after the first.
- The fish has 24×16 pixels and 2, 4 or 8 pictures.
- There are never more than 12 things in 22 columns.

## When It Goes Wrong

| What you see | Likely reason |
| :--- | :--- |
| Colors of the fish are wrong | It was drawn with other colors. Use *Colors from a project* |
| Crumbs stay behind in the water | The boxes were drawn in transparent mode |
| Things flicker near the top of the screen | They are drawn too late. Draw the topmost first, or fewer |
| The reef stutters now and then | A frame was late. [Count](#is-every-picture-finished-in-time) |
| An effect stops the music, or the other way round | The masks for the registers are missing |
| The tune is out of tune or silent | It was written for mode 1, but the chip is in mode 2 |
| The program hangs in a jump | Yasm made a [386 instruction](developer-workflow.md#mistakes-that-cost-time) of a conditional jump that was too far. [`hangfind.py`](../tools/guides/pc-programs.md#hang-finder) shows where |

## Ideas to Try

- Let the light play on the water: change two or three colors with `Set Palette` every few frames. It costs almost nothing.
- Add a second belt for a strip of weed further back, which moves at half the speed.
- Let the reef go faster after each round. `SPEED` must divide 16.
- Add an oyster that must be opened with the button.
- Give the shark a taste for fish: let it move up or down towards you.

## What Has Been Tested

All five programs were assembled with Yasm 1.3 and run from a cartridge in Mindset_Rust with BIOS 1.07 and 2.10.

For the finished game, a copy of its rules in Python worked out a way to win with 48 of the 51 pearls and all three lives. These moves and three sets of random ones were played in the emulator from MS-DOS. In all 7,036 frames, the place of the fish and of every thing, the pearls and the lives were the same. Three frames came late, in the most crowded places of the random runs, while a test routine was also writing a record of every frame. Seventeen pictures were compared with a drawing made in Python, below the line of text, and every dot was right.

A joystick run from the cartridge reached the end. The arrow keys were tried by putting their codes into the keyboard buffer. The notes of the tune were checked in a recording of the sound.

The programs have **not** been run on a real Mindset or assembled with NASM.

---

## See Also

- [Your First Game](first-game.md) and [Your Second Game](second-game.md)
- [Graphics](../tools/guides/graphics.md) and [sound](../tools/guides/sound.md) tools
- [Sprites and the Mouse Pointer](sprites-and-pointer.md): more about flicker
- [Graphics Speed Guide](graphics-speed.md)
- [Sound Subsystem](sound-processor.md)
