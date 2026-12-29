# Your First Game: Star Catcher

[← Back to README](../README.md)

This tutorial goes from an empty file to a small game that starts from its own cartridge. Stars fall, you catch them in a basket, and it gets faster as you score. It shows the pieces nearly every Mindset game needs: the graphics chip, a steady 60 frames a second, the joystick, and sound.

You need no Mindset experience, but should have seen a little 8086 assembly: registers, `mov`, `call`, `jmp`. For C, see the [Programming Guide](programming-guide.md); the BIOS calls are the same.

To play the finished game first, [download it](https://github.com/thePublicer/mindset_computer_doc/releases/tag/games-1.0): `catch.bin` is the cartridge.

| Step | You add | Finished source |
| :---: | :--- | :--- |
| 1 | A picture and some text | [`step1.asm`](../examples/first-game/step1.asm) |
| 2 | A basket that follows the joystick or arrow keys | [`step2.asm`](../examples/first-game/step2.asm) |
| 3 | Falling stars, score and lives | [`step3.asm`](../examples/first-game/step3.asm) |
| 4 | Sound, a title and "game over" | [`catch.asm`](../examples/first-game/catch.asm) |
| 5 | A cartridge | — |

Each source file is complete and runs by itself. The text below explains the interesting parts, so keep the file open next to it.

---

## What You Need

- **An assembler**: [Yasm](https://yasm.tortall.net/), or NASM, which uses the same syntax. On a Mac with Homebrew: `brew install yasm`.
- **Python 3**, for this repository's [tools](../tools/README.md).
- **An emulator**: [Mindset_Rust](https://github.com/thePublicer/Mindset_Rust), with your own `boot.rom`. An MS-DOS disk is only needed to run the game from a disk.

Build and run a step like this, from the repository's main folder:

```bash
yasm -f bin examples/first-game/step1.asm -o step1.com
tools/makecart.py build step1.com -o step1.bin
mindset --bios boot.rom --cart1 step1.bin
```

That uses a cartridge from the start, because it is quicker than booting DOS each time. To use a disk instead, run `tools/makedisk.py create game.img step1.com`, start the emulator with `--floppy-a dos.imd --floppy-b game.img`, and type `B:STEP1`.

---

## Step 1: A Picture

A `.COM` program is the simplest kind DOS has: the file is copied to address `100h` of one 64 KB segment and started there. That is what `org 100h` says. Code and data share that segment.

You draw by asking the BIOS. Put a function number in `AH`, other values in the registers it wants, and call `INT EFh` for graphics or `INT EEh` for everything else. The [BIOS reference](bios-reference.md) lists them all.

```asm
start:  cld
        mov     ax,0002h        ; Set Screen Mode 2: 320x200, 16 colors
        int     0EFh
        mov     bx,palette
        mov     cx,16           ; 16 colors,
        xor     dx,dx           ; starting with color 0
        mov     ax,0A00h        ; Set Palette, border in color 0
        int     0EFh
```

Mode 2 is 320×200 with 16 colors, where each pixel takes 4 bits. A palette entry holds **two** colors, one for an RGB monitor and one for a TV, and both should look right:

```asm
; Each color works twice: bits 15-12 for an RGB monitor, bits 8-0 (blue, green, red) for a TV.
palette dw      0000h, 10C0h, 1080h, 30D8h, 4003h, 50C3h, 601Bh, 70DBh
        dw      8049h, 91C0h, 0A038h, 0B1F8h, 0C007h, 0D1C7h, 0E03Fh, 0F1FFh
```

Next, the sky. A 16-bit word holds four pixels, so `2222h` is four pixels of color 2:

```asm
        mov     bx,2222h        ; fill the screen with color 2 (four pixels per word)
        mov     ah,1Eh          ; Fill Dest Buffer
        int     0EFh
        mov     bx,scenery
        mov     cx,2
        call    fill
```

The floor and the black strip for the score are plain rectangles. The **graphics chip** (GCP) draws those by itself, much faster than the CPU could. You hand it a list, and one call draws them all:

```asm
scenery dw      0000h,   0,   0, 320,   8       ; behind the score
        dw      6666h,   0, FLOOR_Y, 320, 16    ; the floor
```

```asm
fill:   xor     si,si
        xor     di,di
        mov     ax,0900h        ; BLT Copy Word
        int     0EFh
gcp_wait:
        mov     ah,18h          ; wait until the graphics chip has finished
        int     0EFh
        ret
```

`GCP Wait` matters. The chip works while your program carries on, so wait before changing anything it may still be reading.

Text uses the PC BIOS to place the cursor and the Mindset BIOS to write the characters. Look at `text` in the source.

---

## Step 2: Something That Moves

### Sixty frames a second

The picture is sent to the screen about 60 times a second. If you move things while they are being sent, they flicker and tear. So wait for the moment just after a picture has gone out. The BIOS can call a routine of yours then:

```asm
        mov     bx,on_frame
        mov     ah,0Fh          ; Set Display Interrupt Address: call es:bx each frame
        int     0EFh
```

```asm
on_frame:
        inc     word [cs:frames]
        retf

wait_frame:
        mov     ax,[frames]
.same:  cmp     ax,[frames]
        je      .same
        ret
```

> **Two rules for that routine.** It is reached by a far call, so it must end in `retf`, not `iret`, and it must keep every register. And you **must** switch it off before leaving, as `quit` does. Otherwise the BIOS keeps calling memory that no longer holds your program.

### Drawing a sprite

A sprite is a picture in memory, here one hexadecimal digit per pixel. The graphics chip copies it to the screen, and with the transfer mode set to *transparent* it skips pixels of color 0, so the sky shows through.

```asm
; Pictures for BLT Copy:  address, segment, bytes per row, x and y in the picture,
;                         x and y on the screen, width, height, mask
sprites:
basket  dw      basket_pic, 0, 16, 0, 0, 144, BASKET_Y, 32, 16, 0FFFFh
```

The segment (the first `0`) is filled in when the program starts, because only then is it known. Two things the chip insists on: the picture must start at an even address (`align 2`), and each row must be an even number of bytes.

This block is also where the game keeps the basket's position: change the x at `[basket+10]`, and the next draw puts it there.

### Rub out, then draw

To move something, paint sky where it was and draw it where it is now. `remember` keeps the old positions:

```asm
draw:   mov     bx,old
        mov     cx,SPRITES
        call    fill
        mov     bx,0100h        ; Set Transfer Mode: color 0 is transparent, plain copy
        mov     ah,02h
        int     0EFh
        mov     bx,sprites
        mov     cx,SPRITES      ; this many blocks
        xor     dx,dx           ; no special directions
        xor     si,si           ; measured from the corner of the screen
        xor     di,di
        mov     ax,0800h        ; BLT Copy
        int     0EFh
        jmp     gcp_wait
```

The main loop draws **first**, straight after the wait, while the screen is not being shown. Working out the next move can take the rest of the frame:

```asm
frame:  call    wait_frame
        call    draw            ; first, while the screen is not being shown
        call    remember
        call    read_input
        jc      quit
        call    move_basket
        jmp     frame
```

### Joystick and keys

One call returns every switch of both controller ports. A switch that is **on** reads as `0`:

```asm
.joystick:
        mov     ah,1Fh          ; Joystick / Mouse I/O: a switch that is on reads as 0
        int     0EEh
        or      ah,00001111b    ; directions from port A, buttons from either port
        and     al,ah
        test    al,00001111b    ; all four directions at once is a mouse, not a joystick
        jnz     .joy
        or      al,00001111b
.joy:   not     al
        test    al,00110000b    ; buttons 1 and 2
        jz      .left
        mov     byte [button],1
```

> **A mouse is not a joystick.** With a mouse in a port, the four direction bits count its movement, and they are all `0` when it lies still. That looks like all four directions at once. A real joystick cannot do that, so the code above treats it as centered.

The keyboard only tells you about key presses, not releases, so an arrow key starts the basket moving and any other key stops it.

---

## Step 3: A Game

The stars are two more sprites in the same list, so `draw` needs no change except the count. That is why the program works through lists: adding a third star means changing `STARS`.

Each frame a star falls a little, and faster every ten points. Then there are three cases: still falling, caught, or on the floor.

```asm
.speed: add     [di+12],ax
        mov     ax,[di+12]
        cmp     ax,BASKET_Y-8   ; low enough to be caught?
        jb      .falling
        mov     bx,[di+10]
        sub     bx,[basket+10]
        add     bx,8            ; caught when -8 <= star - basket <= 24
        cmp     bx,32
        jbe     .caught
        cmp     ax,FLOOR_Y-16   ; not caught: on the floor yet?
        jb      .falling
        dec     word [lives]
        jmp     .again
```

The catch test uses a common trick. After subtracting and adding 8, the star is over the basket when the result is from 0 to 32. If the star is too far left the result is negative, which as an *unsigned* number is huge. So the single comparison `jbe` checks both sides.

Where does the next star come from? Computers have no dice, so `random_x` scrambles a number with shifts and `xor`. It also adds the frame counter. That depends on when you press buttons, so no two games are the same.

```asm
random_x:
        mov     ax,[seed]
        add     ax,[frames]     ; the player's timing makes every game different
        jnz     .go
        inc     ax
.go:    shr     ax,1
        jnc     .even
        xor     ax,0B400h
.even:  mov     [seed],ax
        and     ax,255
        add     ax,24
        ret
```

At this point the program ends when you run out of lives.

---

## Step 4: Sound and Finish

The [sound chip](sound-processor.md) plays by itself once told what to do. In mode 1 it has four voices, each with a pitch and a volume. The BIOS copies them from a 26-byte table, and the bits in `BX` say which entries to send:

```asm
; Play note ax for cx frames on voice 1.
play:   mov     [sound_left],cx
        mov     [sound_regs+2],ax
        mov     byte [sound_regs+10],200
set_sound:
        push    di
        mov     si,sound_regs
        mov     bx,0044h        ; send voice 1's pitch (bit 2) and volume (bit 6)
        xor     cx,cx           ; nothing for the stereo module
        mov     ax,2501h        ; Set Sound Registers, on-board chip
        int     0EEh
        pop     di
        ret
```

The number for a pitch is its frequency times 6.5536. The note keeps sounding until you stop it, so `sound_tick` counts frames and then sets the volume to 0. The game never has to wait for a sound.

The rest is presentation: a title, "game over", and `ask`, which waits for a button. It ignores the controls for the first second, so that a player still steering does not skip the message.

---

## Step 5: Put It on a Cartridge

```bash
yasm -f bin examples/first-game/catch.asm -o catch.com
tools/makecart.py build catch.com -o catch.bin
mindset --bios boot.rom --cart1 catch.bin
```

Switch on, and the game is there. There is no DOS on a cartridge, so `makecart.py` adds a small replacement for the simplest DOS calls and a loader that copies your program to memory. When you press Esc, the Mindset carries on starting up: from the disk if there is one.

For a real cartridge, split the image into the two EPROMs a cartridge board uses:

```bash
tools/makecart.py split catch.bin -d eproms
```

See [Cartridge header](peripherals-and-storage.md#cartridge-header) for what the BIOS looks for. If you have more programs, put them on the same cartridge [with a menu](../tools/guides/cartridges.md#several-programs-on-one-cartridge).

---

## When It Goes Wrong

| What you see | Likely reason |
| :--- | :--- |
| Sprites are missing or garbage | The segment in the block was not filled in, the picture is at an odd address, or a row has an odd number of bytes |
| Flicker | Drawing starts too late in the frame; draw right after `wait_frame` |
| It hangs waiting for a frame | The frame routine is only called in graphics modes, never in text modes |
| It crashes after leaving | The frame routine was not switched off |
| The basket drifts to the left | Directions were read from a port with a mouse in it |
| `Bad Cartridge in Slot 1` | The image was changed after it was built; check it with `makecart.py info` |

## Ideas to Try

- Give the basket a different picture. `tools/makeimage.py sprite` converts a PNG.
- Draw a background from tiles with the [level editor](../tools/guides/graphics.md#levels). The [second tutorial](second-game.md) shows how.
- Add a bad star that costs a life when caught.
- Make the catch sound rise with the score.
- Use three voices to play a tune on the title screen.
- Draw a night sky with `BLT Polypoint` (`INT EFh`, `AH=0Ch`).

## What Has Been Tested

All four programs were assembled with Yasm 1.3 and run from a cartridge in Mindset_Rust. The finished game was played by a script, with joystick and keyboard, on BIOS 1.07 and 2.10, from cartridge and from DOS, and with 32 KB of memory. They have **not** been run on a real Mindset or assembled with NASM.

---

## See Also

- [Your Second Game: Gem Cave](second-game.md), a platform game that continues from here, and [Your Third Game: Reef Run](third-game.md), which scrolls
- [Developer Workflow](developer-workflow.md): a build script, a debugger, and the way to a real cartridge
- [Programming Guide (C & Assembly)](programming-guide.md)
- [ROM BIOS Reference](bios-reference.md)
- [Graphics Subsystem (VDP & GCP)](graphics-vdp-gcp.md)
- [Tools](../tools/README.md)
