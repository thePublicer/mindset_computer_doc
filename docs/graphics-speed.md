# Graphics Speed Guide

[← Back to README](../README.md)

How long does it take to draw something on a Mindset, and how much fits into one frame? This page has measured times for the graphics calls of the BIOS (`INT EFh`), and what they mean for a game.

> **These numbers come from the emulator [Mindset_Rust](https://github.com/thePublicer/Mindset_Rust), not from a real Mindset.** They depend on two things. The time that the BIOS's own instructions take should be close, because the emulator's processor was compared with recordings of real machines. The speed of the graphics chip was fitted to a single video, so the times for **large areas** are less certain. [Measure your own Mindset](#measure-it-yourself) if you have one.

---

## The Short Version

A frame lasts **16.7 ms**, which is 16,683 microseconds (µs).

1. **Every call costs 200 to 450 µs before the first dot appears.** Draw many small things with one call, not with one call each.
2. **Clearing the whole screen is expensive.** In 16 colors it takes longer than a frame. Clear only what has changed.
3. **Slanted lines, polygons, ellipses and text are slow**, because the BIOS works them out dot by dot, line by line or letter by letter. Draw them once, and copy the result as a picture.
4. **Draw boxes last.** The graphics chip draws them while your program carries on.
5. **For small pictures at an even position, the processor is faster** than the BIOS.

---

## What Each Call Costs

Microseconds for one call after the other, on BIOS 1.07. BIOS 2.10 differs by about 1%.

| Mode | 0 | 1 | 2 | 3 | 4 | 5 | 6 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| *Dots* | *320×200* | *320×200* | *320×200* | *640×200* | *640×200* | *320×400* | *640×400* |
| *Colors* | *2* | *4* | *16* | *2* | *4* | *4* | *2* |
| A call that does nothing | 43 | 43 | 43 | 43 | 43 | 43 | 43 |
| Point | 234 | 234 | 234 | 234 | 234 | 234 | 234 |
| – 64 in one call, each | 121 | 121 | 121 | 121 | 121 | 121 | 121 |
| Line, 100 dots across | 327 | 307 | 297 | 328 | 307 | 307 | 327 |
| Line, 100 dots down | 399 | 387 | 388 | 407 | 398 | 386 | 407 |
| Line, slanted, 100×60 | 8,395 | 8,369 | 8,358 | 8,392 | 8,363 | 8,368 | 8,398 |
| Box 16×16 | 264 | 264 | 282 | 264 | 265 | 264 | 264 |
| Box 160×100 | 2,194 | 4,372 | 9,043 | 2,249 | 4,584 | 4,362 | 2,250 |
| Whole screen (`1Eh`) | 6,275 | 12,762 | 26,773 | 12,768 | 26,808 | 25,464 | 25,380 |
| Sprite 16×16 | 455 | 490 | 569 | 454 | 495 | 490 | 454 |
| – transparent | 454 | 490 | 569 | 454 | 495 | 490 | 454 |
| – at an odd position | 490 | 526 | 606 | 490 | 532 | 526 | 490 |
| – 32 in one call, each | 317 | 331 | 357 | 318 | 331 | 331 | 317 |
| – by the processor | 133 | 157 | 207 | 133 | 158 | 157 | 133 |
| Picture 160×100 | 2,614 | 4,904 | 9,718 | 2,663 | 5,068 | 4,907 | 2,661 |
| – fast mode | 1,845 | 3,313 | 6,376 | 1,862 | 3,398 | 3,313 | 1,863 |
| – from another place on the screen | 2,729 | 5,162 | 10,398 | 2,789 | 5,452 | 5,163 | 2,786 |
| – by the processor | 2,072 | 3,573 | 6,764 | 2,083 | 3,659 | 3,573 | 2,084 |
| Triangle 60×50 | 15,815 | 15,797 | 15,853 | 15,826 | 15,826 | 17,171 | 17,183 |
| – small clip rectangle | 14,806 | 14,778 | 14,828 | 14,815 | 14,824 | 14,798 | 14,811 |
| Filled ellipse 40×40 | 13,501 | 13,517 | 13,539 | 13,513 | 13,527 | 13,510 | 13,499 |
| Text, 20 letters, each | 266 | 264 | 270 | 266 | 264 | 264 | 266 |

Sizes are in dots. "By the processor" means a loop with `REP MOVSW` that writes straight to the screen.

### A rule for estimates

For sprites and pictures with `BLT COPY`, in every mode:

> **about 420 µs, plus 1.2 µs for each byte**

If they share one call, take about **210 µs** instead of 420 for each. The bytes are width × height × bits per dot ÷ 8. A 32×24 sprite in 16 colors has 384 bytes, so it takes about 420 + 460 = 880 µs. This rule was worked out from the 16×16 and 160×100 sizes, so other sizes are estimates.

---

## How Much Fits into One Frame

| In one frame at 60 Hz | Mode 1 (4 colors) | Mode 2 (16 colors) |
| :--- | ---: | ---: |
| Sprites 16×16, one call each | 34 | 29 |
| Sprites 16×16, 32 in a call | 50 | 46 |
| Boxes 16×16, one call each | 63 | 59 |
| Letters | 63 | 61 |
| Whole screen cleared | 1.3 times | 0.6 times |

That is with nothing else to do. A game also needs time for its rules, sound and input. A sprite that moves must also be removed from its old place, so count a box or a second copy for each one.

**A game at 30 frames a second has twice the time.** That is still smooth, and often the simplest cure.

---

## What to Do About It

### Many things in one call

All drawing calls take a list. Put the sprites of one frame into one list and call `BLT COPY` once, with their number in `CX`. In 16 colors that saves about 210 µs for each sprite.

### Clear only what moved

In mode 1, clearing the screen takes 12.8 ms of the 16.7. In mode 2 it does not fit at all. Draw a box in the background color over the old place of each sprite, or copy the piece of the background back.

### Use fast mode for pictures

Bit 4 of `DX` makes `BLT COPY` about a third faster for large pictures. The picture must be a whole number of words wide and is always copied opaque. That means steps of 4 dots in 16 colors, 8 in 4 colors, and 16 in 2 colors.

### Do not expect much from a small clip rectangle

Before a polygon, the BIOS prepares a table with an entry for every line of the clip rectangle. Setting the rectangle tightly around the triangle saves about 1 ms of 15.8. The rest of the time goes into the triangle's own lines.

### Draw slow things only once

A slanted line needs one job for the graphics chip for each dot, about 84 µs. A line of 100 dots across needs one job in all. Draw circles, slanted lines and text while the game starts, into a buffer in memory (`INT EFh`, `AH=04h`), and copy them from there.

### Do something useful while the chip draws

`BLT COPY WORD`, the box call, returns after about 260 µs and leaves the chip working. In mode 2 the box of 160×100 leaves you almost 9 ms for the rules of the game. `BLT COPY` and `FILL DEST BUFFER` do not do this: at the end, the BIOS waits in a loop until the chip has finished. So draw the largest boxes last.

### Let the processor draw small things

For a 16×16 picture the processor needs less than half the time, because most of a BIOS call goes into preparing it. The loop in this test only copies opaque pictures to positions at a whole word. Clear dots and other positions make it slower and longer.

---

## Find Out Where Your Program Is Slow

Do not guess. [`debugger.py`](../tools/guides/programming.md#profiler) can watch your program and tell you which routine takes how much of the time, and which BIOS calls:

```
- profile 3
1024 samples
  total    own  BIOS/DOS
  98.1%  98.1%      0.0%  wait_frame
   1.0%   1.0%      0.0%  (interrupts and system)
   0.6%   0.0%      0.6%  read_input
   0.3%   0.3%      0.0%  on_frame
```

This is Catch, from [Your First Game](first-game.md), at its title. It waits for the next frame 98% of the time, so there is plenty of room. When the share of the waiting routine goes towards 0, the game starts to miss frames.

---

## Measure It Yourself

```bash
tools/gfxspeed.py gfxspeed.com        # start it from MS-DOS
tools/gfxspeed.py gfxspeed.bin        # or from a cartridge
```

It takes about a minute, while test pictures flash over the screen. Then it shows the table above. Any key shows the second table, with the time until each call returns.

**If you have a real Mindset, please [tell us your numbers](real-mindset-testing.md#3-run-the-tests)**, above all for `Box 160 x 100`, `Whole screen` and `Picture 160 x 100`. They would show how fast the graphics chip really is.

---

## How It Was Measured

- `gfxspeed` repeats each call for a sixth of a second, times it with the 80186's timer, and takes off the time that measuring needs. The timer's steps are 15 µs. Until test disk 5 it drew the points and lines in black, so they could not be seen. The times are the same.
- It was run in Mindset_Rust on BIOS 1.07 and 2.10 from a cartridge, on 1.07 from MS-DOS, and with 32 KB of memory. The results were within about 1% of each other.
- According to [Mindset_Rust's notes](https://github.com/thePublicer/Mindset_Rust/blob/main/docs/ACCURACY.md), 128 sprites of 16×16 in 16 colors were compared with a video of a real Mindset, and the speed was right within about 10%. For the graphics chip itself it assumes 4 processor clocks for each word, from a second video.
- That `BLT COPY` waits and `BLT COPY WORD` does not, and what the BIOS does with the clip rectangle, was also checked in the disassembled BIOS 1.07.
- Your program's own instructions, sound and interrupts come on top.

---

## See Also

- [Graphics Subsystem (VDP & GCP)](graphics-vdp-gcp.md)
- [ROM BIOS Reference](bios-reference.md)
- [Your Third Game](third-game.md#is-every-picture-finished-in-time): counting late frames in your own program
- [Processor Speed Guide](processor-speed.md)
- [Accuracy Test](accuracy-test.md)
- [Programming Guide](programming-guide.md)
- [Developer Workflow](developer-workflow.md)
