# Sprites and the Mouse Pointer

[← Back to README](../README.md)

**The Mindset has no hardware sprites and no hardware mouse pointer.** Everything you see is in the frame buffer. This guide shows how to move pictures and a pointer over a background all the same, without flicker.

- [What the Mindset Has Instead](#what-the-mindset-has-instead)
- [Why Things Flicker](#why-things-flicker)
- [Three Ways to Rub Out](#three-ways-to-rub-out)
- [The Example Program](#the-example-program)
- [A Mouse Pointer in Your Program](#a-mouse-pointer-in-your-program)
- [When It Goes Wrong](#when-it-goes-wrong)
- [What Has Been Tested](#what-has-been-tested)

---

## What the Mindset Has Instead

On a machine with hardware sprites, such as the Commodore 64 or the Amiga, the display chip adds small pictures while it sends the screen out. The frame buffer does not change, so there is nothing to rub out. A mouse pointer is usually one of these sprites.

The Mindset's display chip (VDP) only sends out the frame buffer. We know of no register and no BIOS call for a sprite. What the Mindset has is a fast graphics chip (GCP) that copies pictures:

| | Hardware sprites | The Mindset |
| :--- | :--- | :--- |
| Who draws it | The display chip, on every line | The graphics chip, when your program asks |
| Moving it | Change its position | Rub out, then draw again |
| Number and size | Fixed limits | Any, as long as [there is time](graphics-speed.md#how-much-fits-into-one-frame) |
| Colors | Often its own few | Those of the screen |
| See-through parts | Yes | Yes: color 0, with the transfer mode *transparent* |
| Noticing that things touch | Often in hardware | The graphics chip can look for a color while it copies (`INT EFh`, `AH=12h` and `16h`) |

The [objects of Mindset BASIC](basic-guide.md#objects-sprites-that-move-by-themselves) move by themselves, but they are not hardware sprites either. BASIC does the copying for you. For more of them there is [a small machine program](basic-guide.md#many-sprites-at-once) that BASIC can call.

To draw sprites, there is a [sprite editor](../tools/guides/graphics.md#sprites) for the web browser.

In text modes the BIOS has a blinking cursor. That is not a mouse pointer, and the BIOS draws it into the frame buffer too.

---

## Why Things Flicker

The picture goes to the screen line by line, about 60 times a second. To move a thing, a program first rubs it out and then draws it again. If the lines with the thing are sent between these two steps, it is missing from that picture. If it is half done, the thing is cut in two (*tearing*).

After the last line there is a break of about 4 ms until the first line of the next picture. **Finish rubbing out and drawing in that break, and nothing flickers.** The BIOS calls your routine right after line 199, at the start of the break (`INT EFh`, `AH=0Fh`).

If that is not enough time:

- **Work from top to bottom.** The lines at the bottom are sent up to 12 ms later. A thing there may still be drawn when the top is already on its way.
- **Use two frame buffers** in modes 0, 1 and 3. Draw in the hidden one and switch with `AH=11h`. Nothing flickers, however long it takes. But each buffer has its own old places to rub out, those of two pictures ago. Mode 2 with 16 colors has only one buffer.
- **Move only every second picture**, and use fewer or smaller things.

Modes 5 and 6 are interlaced, so thin lines can flicker there even when nothing moves. No program can prevent that. A pointer with thick lines looks steadier.

---

## Three Ways to Rub Out

| Way | Good for | Example |
| :--- | :--- | :--- |
| Paint the background color over it | A plain background | [Your First Game](first-game.md) |
| Draw the piece of scenery again | A background made of tiles | [Your Second Game](second-game.md) |
| Keep a copy of what was there, and put it back | Any background: pictures, windows, a mouse pointer | This page |

With the third way, the order matters if two things can overlap. This one always works:

1. **Put back** the old pieces of background, all of them.
2. **Keep** the pieces at the new places, all of them.
3. **Draw** all the things. The last one is on top.

All copies are made while no thing is on the screen, so no copy has a piece of another thing in it.

`XOR` is a fourth way (`AH=02h`, `BL=3`): draw the same thing twice, and it is gone, without a copy. But its colors change with the background. It is best for frames and cross-hairs.

---

## The Example Program

[`pointer.asm`](../tools/examples/pointer.asm) moves a ball and a mouse pointer over a pattern, in 16 colors.

```bash
cd tools
yasm -f bin examples/pointer.asm -o pointer.com      # nasm works too
./makedisk.py create pointer.img pointer.com
```

Start `POINTER` from MS-DOS. The mouse can be in either socket.

- **Space** makes it draw at the wrong time, a little later for each picture. The ball and the pointer now flicker and tear, although the program does exactly the same work. Space again brings back the right way.
- **Esc** ends it.

This is the heart of it:

```nasm
frame:  mov     ax,[frames]     ; wait until the last line has been shown
.same:  cmp     ax,[frames]
        je      .same

        mov     bx,put_back     ; 1. the picture comes back where the things were
        call    copy_solid
        call    places
        call    keep_picture    ; 2. keep the picture where they will be
        call    draw_things     ; 3. draw them there

        call    move_ball       ; then everything that takes time but does not show
        call    read_mouse
```

**Each step is one call.** `BLT COPY` takes a list, so both things go together. By the [rule for estimates](graphics-speed.md#a-rule-for-estimates), the three calls take about 3 ms, which just fits into the break. Without a list it would be more.

**Keeping the background** needs a trick: the graphics chip can draw into any memory, not only the screen. `Set Destination Buffer` (`AH=04h`) points it to 256 bytes of the program's own, 16 dots wide and 32 lines high: one square for each thing, one below the other. Then the screen is the *source* of the copy. Afterwards the program sets the screen as the destination again.

**The edges:** the graphics chip cuts off what is too far right or down, so the pointer can go up to the last dot. It cuts nothing at the left and top. The tip of the arrow is its upper left corner, so it never has to go there. A pointer with its hot spot in the middle, such as a cross, has to be cut by your program: start further inside the picture (`x_src`, `y_src`) and make it smaller.

---

## A Mouse Pointer in Your Program

**Reading the mouse:** `INT EEh`, `AH=1Fh` gives the movement since the last call, for both sockets, and the buttons. There is no position: add up the movement and stop at the edges yourself. [`read_mouse`](../tools/examples/pointer.asm) shows it, and also how to notice in which socket the mouse is. If the pointer is slower to the left and up, [your program is not to blame](peripherals-and-storage.md#mouse--joystick-interfaces).

**Before you draw anything else, hide the pointer.** Otherwise the copy under it becomes out of date, and putting it back damages the new drawing:

1. Put back what is under the pointer.
2. Draw.
3. Keep the new background, and draw the pointer.

This is why the pointer often blinks in windows and paint programs while they draw. You can make it rarer: hide the pointer only if the drawing touches it, and draw in the break.

**If your program is busy for a long time,** the pointer stops. Then it can be moved inside the routine that the BIOS calls after each picture. That is harder:

- The routine must keep all registers, use its own stack, and end with `RETF`.
- It can interrupt your own drawing halfway. So do not use the graphics chip in it. The processor is fast enough for one 16×16 pointer.
- Use a flag, so that it leaves the pointer alone while the main program draws or hides it.

Our [GEM driver](../tools/guides/pc-programs.md#screen-driver-for-gem) works this way: see `frame` and `update_pointer` in [`gemdrv.asm`](../tools/examples/gemdrv.asm).

**PC programs** ask a mouse driver through `INT 33h`. Our [`MOUSE.COM`](../tools/guides/pc-programs.md#mouse-driver-for-pc-programs) draws a pointer in the PC's text modes and in modes 4, 5 and 6. It moves the pointer 18 times a second and does not wait for the break, so the pointer jumps a little and can flicker.

---

## When It Goes Wrong

| What you see | Likely cause |
| :--- | :--- |
| Things flicker, mostly near the top | Drawing takes longer than the break, or starts too late. Move the mouse and the rules first, and draw right after waiting |
| Trails | The background is put back at the new place instead of the old one |
| A piece of one thing sticks to another | The background was copied while a thing was still on the screen. Use the order above |
| Black box around a thing | The transfer mode is *opaque*, or the edge is not color 0 |
| Holes in a thing | Its black parts have color 0. Use another number, and make that color black |
| Garbage under the pointer after drawing | The program drew without hiding the pointer |
| Nothing is drawn any more | The destination is still your own memory. Set the screen again |
| It crashes after the program ends | The routine for each picture was not switched off (`AH=0Fh` with `0:0`) |

---

## What Has Been Tested

`pointer.asm` was run in Mindset_Rust under MS-DOS 2.11, on BIOS 1.07 and 2.10. The emulator draws the screen line by line, so it shows flicker in its screenshots.

| Test | Result |
| :--- | :--- |
| 24 pictures in a row on each BIOS, drawn at the right time | All 48 correct, dot for dot |
| The same, drawn at the wrong time | 21 of 48 damaged: a thing missing or cut |
| Ball and pointer over each other, 10 pictures (1.07) | All correct |
| Pointer in the upper left corner and ball within 8 dots of the top, 7 pictures (1.07) | All correct |
| Pointer in the lower right corner, both versions | Correct, cut off at the edges |
| Mouse in the other socket, both versions | Correct |
| `Esc` back to MS-DOS, both versions | Correct |

It has **not** been run on a real Mindset. The break and the speed of the graphics chip come from documents and the emulator. That the VDP has no sprites follows from its registers and BIOS calls as far as we know them.
