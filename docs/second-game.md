# Your Second Game: Gem Cave

[← Back to README](../README.md)

This tutorial builds a small platform game. You run and jump through three rooms, collect ten gems, stay away from spikes and slimes, and leave through a door that opens when you have every gem.

![The second room of Gem Cave](images/second-game.png)

It continues from [Your First Game](first-game.md), which explains the screen, the 60 frames a second, sprites, the joystick and sound. New here are a level drawn in the level editor, scenery behind moving things, gravity, walls and enemies.

To play the finished game first, [download it](https://github.com/thePublicer/mindset_computer_doc/releases/tag/games-1.0): `gemcave.bin` is the cartridge.

| Step | You add | Finished source |
| :---: | :--- | :--- |
| 1 | Rooms from a level file | [`step1.asm`](../examples/second-game/step1.asm) |
| 2 | A hero who walks in front of the scenery | [`step2.asm`](../examples/second-game/step2.asm) |
| 3 | Gravity, jumping, walls, and going from room to room | [`step3.asm`](../examples/second-game/step3.asm) |
| 4 | Gems, spikes, slimes and the door | [`step4.asm`](../examples/second-game/step4.asm) |
| 5 | Music, a title and a cartridge | [`gemcave.asm`](../examples/second-game/gemcave.asm) |

Each source file is complete and runs by itself. The text explains the interesting parts, so keep the file open next to it.

---

## What You Need

The same as for the [first game](first-game.md#what-you-need): Yasm or NASM, Python 3 and an emulator.

The pictures and the map are in one file, [`level.json`](../examples/second-game/level.json). First turn it into data for the assembler. Do this again whenever you change the level:

```bash
tools/makelevel.py examples/second-game/level.json -o examples/second-game/level.asm
```

Then build and run a step like this, from the repository's main folder:

```bash
yasm -f bin -I examples/second-game/ examples/second-game/step1.asm -o step1.com
tools/makecart.py build step1.com -o step1.bin
mindset --bios boot.rom --cart1 step1.bin
```

---

## Step 1: The Level

Open `tools/leveleditor.html` in a web browser and load `level.json`. Everything you will see in the game is there, even the hero and the slimes. The map is 60 tiles wide and 12 high. A tile is 16×16 pixels, so that is three rooms of 20×12 tiles side by side, with 8 lines left over for the score.

Each tile also has a **type**, a number that tells the game what the tile does:

| Type | Meaning | Tiles |
| :---: | :--- | :--- |
| 0 | Nothing; walk past it | Empty, stones, the shut door |
| 1 | Wall or floor | Rock, grass, ledge |
| 2 | Hurts | Spikes |
| 3 | Gem | Gem |
| 4 | The way out | Open door |
| 5 | A slime starts here | Slime |
| 6 | The hero starts here | Hero |

The program only looks at types, so you can draw new kinds of walls or spikes without touching the code.

`level.asm` holds the tile pictures one after the other. Each takes 16 lines of 8 bytes, 128 in all, so finding a picture is a short calculation:

```asm
; ax = address of the picture for the map's tile at si, which moves on.
picture:
        lodsb
        mov     ah,al           ; 128 bytes for each: times 256,
        mov     al,0
        shr     ax,1            ; divided by 2
        add     ax,level_tiles
        ret
```

`draw_room` draws the room a row at a time. It fills in a list of 20 blocks and has the graphics chip copy them all with one call. The blocks have the same form as the sprites of the first game:

```asm
cells:
%rep ACROSS
        dw      0, 0, 8, 0, 0, 0, 0, 16, 16, 0FFFFh
%endrep
```

Two numbers in that call save work. `DI` is added to every y, which moves the whole room down below the text:

```asm
copy:   jcxz    .none
        xor     dx,dx           ; no special directions
        xor     si,si           ; measured from the left edge
        mov     di,TOP          ; and from below the text
        mov     ax,0800h        ; BLT Copy
        int     0EFh
```

In this step, any key shows the next room and Esc quits.

---

## Step 2: A Hero in Front of the Scenery

### Taking the hero out of the map

The hero's tile only marks where he starts. `new_map` copies the map, leaves out the hero and the slimes, and notes the hero's place. The game uses the copy from now on. It can change the copy as it likes, and start again from the original.

The copy needs memory but has no contents yet, so it should not make the program file bigger. That is what the `.bss` section is for. It is the memory after the end of the program:

```asm
        section .bss
        alignb  2
```

Nothing clears this memory for you, so fill it before you read it.

### Positions finer than a pixel

Whole pixels are too coarse for smooth movement. One pixel per frame is slow, and two are fast. So positions here count **sixteenths of a pixel**, and the hero walks 24 of them, one and a half pixels, per frame.

This has a pleasant side effect. A tile is 16 pixels wide, which is 16 × 16 = 256 steps. So the **high byte of a position is the tile**, and the low byte is the place inside it. The game uses that all the time:

```asm
; al = the room that the hero's middle is in.
which_room:
        mov     ax,[hero_x]
        add     ax,8*16
        mov     al,ah           ; the tile column
        mov     ah,0
        mov     bl,ACROSS
        div     bl
        ret
```

`hero_x` counts from the left edge of the whole level, not of the room.

### Putting the scenery back

The first game painted sky over the old place of a sprite. Here there may be a ledge behind the hero. But the map knows which tiles belong there. A 16×16 sprite touches at most four of them, so `plan` puts those four in the `cells` list, and `draw` copies them before it draws the sprites:

```asm
; Put back the scenery where the sprites were, then draw them where they are now.
draw:   call    draw_cells
        mov     bx,0100h        ; Set Transfer Mode: color 0 is transparent, plain copy
        mov     ah,02h
        int     0EFh
        mov     bx,sprites
        mov     cx,[slime_count]
        inc     cx              ; and the hero
        jmp     copy
```

All the thinking happens in `plan`, after the frame's movement. When the next frame starts, both lists are ready, and `draw` only hands them to the graphics chip. So the drawing is done early, before the picture reaches the hero, and nothing flickers.

### Looking left

The hero has four pictures: standing, two for walking, and jumping. All of them look right. The graphics chip cannot flip a picture, so the program makes the other four when it starts. It writes each line backwards. A byte holds two pixels, and `rol al,4` swaps them:

```asm
.line:  add     di,8            ; write each line backwards
        mov     cx,8
.byte:  lodsb
        rol     al,4            ; swap the two pixels in a byte
        dec     di
        mov     [di],al
        loop    .byte
```

Which walking picture to show depends on the hero's position, not on time. It changes every 8 pixels, so his feet always match his speed:

```asm
        mov     al,[hero_x]     ; walking: another picture every 8 pixels
        and     ax,128
        add     ax,128
```

In this step he walks through everything, and only the screen's edges stop him.

---

## Step 3: Gravity and Walls

### What is at this point?

One small routine answers every question about the level. Give it a position, and it returns the type of the tile there:

```asm
; al = type of the tile at ax, dx, and si = its place in the map.
look:   mov     bl,ah           ; the high byte of a position counts whole tiles
        mov     al,dh
        mul     byte [level_width]
        mov     bh,0
        add     ax,bx
        add     ax,map
        mov     si,ax
        mov     bl,[si]
        mov     al,[level_types+bx]
        ret
```

### Sideways

The hero moves first, and then the game looks whether his front is inside a wall. It checks two points, beside his head and beside his feet. If one of them is in a wall, he is put right next to it. The tile's left edge is the position with its low byte cleared:

```asm
.wall:  mov     ax,di           ; stand right next to the wall
        and     ax,0FF00h       ; its left edge
        sub     ax,RIGHT+1
        cmp     word [heading],0
        jg      .put
        add     ax,RIGHT+1+256-LEFT     ; or its right edge
.put:   mov     [hero_x],ax
```

Two points are enough because he is not taller than a tile. And he never moves a whole tile in one frame, so he cannot jump over a wall without touching it.

`LEFT` and `RIGHT` make his body three pixels narrower on each side than his picture. Without that, he would seem to stand on air at the end of a ledge.

### Up and down

Gravity is a single addition. Every frame his speed grows by the same small amount, and his height changes by his speed. A jump is nothing but a speed that starts out upward:

```asm
.fall:  cmp     byte [jump],0
        je      .gravity
        cmp     byte [standing],0
        je      .gravity
        mov     word [falling],-JUMP
```

```asm
        mov     ax,[falling]
        add     ax,GRAVITY
        cmp     ax,FASTEST
        jle     .speed
        mov     ax,FASTEST
.speed: mov     [falling],ax
```

With the numbers in the source, he jumps 43 pixels high and 57 wide. That is two tiles up, or three across, which is what the level was made for. `FASTEST` keeps him from falling so fast that he would pass through a floor.

After moving, the game looks at two points below his feet, or at his head when he is going up. In a floor, he stands on it, and may jump again.

> **Move and check one direction at a time.** If you do both at once, a hero who walks into a wall while falling can end up standing on its side.

### The next room

When the hero's middle is in another room, `enter_room` draws that one. Nothing else has to change, because his position counts from the start of the level.

---

## Step 4: A Game

### Gems, spikes and the door

`touch` looks at the tile behind the hero's middle. For a gem, `look` has left its place in the map in `si`, so taking it is one instruction:

```asm
        mov     byte [si],0     ; take it out of the map; the next draw rubs it out
        dec     byte [gems]
```

Nothing needs to be drawn. The hero is in front of the gem, and the tiles behind him are put back from the map anyway.

The shut door is a tile of type 0, and the open door is one of type 4. When the last gem is gone, the program changes one into the other:

```asm
.find:  cmp     byte [di],SHUT
        jne     .next
        mov     byte [di],OPEN
        call    draw_tile
```

### Slimes

When a room is entered, the program looks for tiles of type 5 in the original map and makes a slime for each, up to four. A slime needs only three numbers: x, y and speed. It walks until there is something in its way, no ground ahead, or the room ends. Then it turns around:

```asm
.turn:  neg     word [di+4]
```

It touches the hero when they are less than 10 pixels apart in both directions. This uses the trick from the first game: add 160, and one unsigned comparison checks both sides.

```asm
.hit:   mov     ax,[di]         ; closer than 10 pixels both ways?
        sub     ax,[hero_x]
        add     ax,160
        cmp     ax,320
        ja      .next
```

### Losing a life

`hurt` puts the hero back where he entered the room. For the next 90 frames nothing can hurt him, and he blinks so that you can see it. Without this pause, a slime waiting at the entrance could take all three lives at once. To hide him, his height is set to 0, and the graphics chip then draws nothing:

```asm
        mov     word [sprites+16],16    ; its height
        test    word [safe],4   ; blink while nothing can hurt him
        jz      .slimes
        mov     word [sprites+16],0
```

In this step the program ends when you win or run out of lives.

---

## Step 5: Music and Finish

The sound chip plays four voices at once. Voice 1 has the effects, as in the first game, and voice 2 the music. So a jump never interrupts the tune.

The tune is a list of pitches and lengths. `music_tick` is called once per frame, counts down, and goes on to the next note in time:

```asm
.next:  mov     si,[note]
        cmp     si,tune_end
        jb      .note
        mov     si,tune
.note:  lodsw
        mov     [sound_regs+4],ax
        lodsw
        mov     [note_left],ax
        mov     [note],si
        mov     byte [sound_regs+11],70
        jmp     set_sound
```

Two frames before the end of each note, the volume goes to 0. Otherwise two equal notes in a row would sound like one long one.

The title and "game over" work as in the first game. Then make the cartridge:

```bash
yasm -f bin -I examples/second-game/ examples/second-game/gemcave.asm -o gemcave.com
tools/makecart.py build gemcave.com -o gemcave.bin
mindset --bios boot.rom --cart1 gemcave.bin
```

**Controls:** a joystick with either button to jump. On the keyboard, the left and right arrows start walking, the space bar jumps, any other key stops, and Esc quits.

---

## Make Your Own Level

Change `level.json` in the level editor, save the project, run `makelevel.py` and build again. The code expects a few things:

- The map is 12 tiles high and a multiple of 20 wide, up to 120 (six rooms).
- There is rock along the top, the bottom and both ends of the level. The program does not check whether the hero leaves the map.
- There is one hero, at least one gem, and a shut door.
- Keep the order of the tiles: the program uses number 0 for empty space and 6 to 13 for the doors, slimes and hero. Add your own tiles at the end.
- Ledges are at most two tiles above each other, and gaps at most three tiles wide.

## When It Goes Wrong

| What you see | Likely reason |
| :--- | :--- |
| The assembler cannot find `level.asm` | Run `makelevel.py` first, and check the `-I` folder |
| `undefined symbol level_map` | The file must be named `level.asm`, because the names in it come from its file name |
| Pieces of the hero stay behind | The tiles were put back for the new position instead of the one on the screen |
| The hero falls through the floor | He falls a tile or more per frame, or the floor's type is not 1 |
| The hero gets stuck in walls | Sideways and downward movement were checked together |
| Garbage where the level should be | The map in `.bss` was read before `new_map` filled it |

## Ideas to Try

- Let the hero jump on slimes: if he is falling when they touch, remove the slime and set `falling` to `-JUMP`.
- Make a short press a small jump: when the button is let go while he is rising, halve his speed.
- Add ice, a new tile type on which he keeps sliding.
- Add moving platforms. They are like slimes that carry the hero along.
- Add a bass line on voice 3.
- Save the best time in a high score.

## What Has Been Tested

All five programs were assembled with Yasm 1.3 and run from a cartridge in Mindset_Rust with BIOS 1.07 and 2.10.

For the finished game, a copy of its rules in Python worked out two ways to win. Their moves were then played in the emulator, along with 8,849 frames of random moves. The hero's position, gems and lives were the same in every frame. One winning run was also played from DOS and with 32 KB of memory. In the two winning runs, the hero was drawn completely in every frame but one. The joystick and keyboard were tried separately.

The programs have **not** been run on a real Mindset or assembled with NASM.

---

## See Also

- [Your First Game](first-game.md)
- [Your Third Game: Reef Run](third-game.md), a scrolling game
- [Levels](../tools/guides/graphics.md#levels) and the other [tools](../tools/README.md)
- [Graphics Speed Guide](graphics-speed.md): how much you can draw in one frame
- [ROM BIOS Reference](bios-reference.md)
- [Graphics Subsystem (VDP & GCP)](graphics-vdp-gcp.md)
- [Sound Subsystem](sound-processor.md)
