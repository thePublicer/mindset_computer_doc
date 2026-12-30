# Printing Guide

[← Back to README](../README.md)

How to print text and pictures from a Mindset: from MS-DOS, BASIC, C and assembly. You need no printer to try it. The emulator makes pictures of the pages, and the [Print Viewer](https://thepublicer.github.io/mindset_computer_doc/tools/printviewer.html) shows them in your browser.

| You want to… | Go to |
| :--- | :--- |
| Try it without a printer | [Try It](#try-it) |
| Print a file or the screen | [From MS-DOS](#from-ms-dos) |
| Write a program that prints | [BASIC](#basic), [C](#c), [Assembly](#assembly) |
| Print bold, small or wide letters | [Printer Codes](#printer-codes) |
| Print a picture | [How Pictures Work](#how-pictures-work) |
| Know why it looks wrong | [When It Goes Wrong](#when-it-goes-wrong) |

---

## What You Need

**On a real Mindset:** the printer module in one of the slots, and a printer with a parallel cable. A Mindset has no printer socket of its own. The BIOS finds the module at power-on. Never plug a module in while the cord is in. [What is inside the module](peripherals-and-storage.md#printer-module-any-slot-id-0x70).

**In an emulator:** [Mindset_Rust](emulator-guide.md#mindset_rust) from version 0.1.9. It has the module, and a printer that understands the codes of Epson's 9-pin printers. Nearly all software of 1984 used these.

---

## Try It

Start the emulator with a folder for the pages:

```bash
mindset --bios boot.rom --floppy-a dos.imd --printer pages
```

In MS-DOS, type `dir >prn`. After a moment, `page-001.png` is in the folder `pages`.

**Or keep the data.** With a file name in place of the folder, the emulator writes down every byte that the Mindset sends:

```bash
mindset --bios boot.rom --floppy-a dos.imd --printer work.prn
```

Open `work.prn` in the [Print Viewer](https://thepublicer.github.io/mindset_computer_doc/tools/printviewer.html). There you can:

- save each page as a picture, or all of them as one PDF
- copy the text, or save it as a text file
- see which printer codes it did not understand
- choose what a carriage return does ([why this matters](#carriage-return-and-line-feed))
- use the Mindset's own letters, if you open your `boot.rom`. They are not in the viewer

The file stays on your computer. The viewer also takes printer data from other old computers, if it was made for an Epson.

---

## From MS-DOS

| Type | It prints |
| :--- | :--- |
| `dir >prn` | The list of files. `>prn` works behind most commands |
| `copy letter.txt prn` | A text file |
| `copy /b picture.prn prn` | A file with printer codes. **Do not forget `/b`:** without it, MS-DOS stops at the first byte 26 |
| `Shift`+`PrtSc` | The text on the screen |

GEM Paint can print too, with [three extra files](gem-guide.md#printing).

---

## BASIC

`LPRINT` works like `PRINT`, and `LLIST` prints your program:

```basic
10 E$=CHR$(27)
20 LPRINT E$;"E";"SCORES";E$;"F"
30 LPRINT "ANNA";TAB(20);1200
40 LPRINT "BEN";TAB(20);950
50 LPRINT CHR$(12);
```

Line 20 switches bold on and off. `CHR$(12)` pushes the page out.

Without a printer module, the program stops with `Device Unavailable`.

**Two things get in the way when you send a picture:**

- **BASIC starts a new line after 80 characters.** `WIDTH "LPT1:",255` stops that.
- **BASIC adds a line feed (10) behind every byte 13.** The printer takes it for one more column, and the picture breaks. We found no way to turn this off: `OPEN "LPT1:BIN"` stops with `Bad file mode`. So never send 13. Send 12 instead, and one dot is missing.

[`printscreen.bas`](../tools/examples/printscreen.bas) draws something in `SCREEN 2` and prints it, turned sideways. This is the part that prints. Put it behind your own drawing:

```basic
100 WIDTH "LPT1:",255
110 DEF SEG=&HB800
120 LPRINT CHR$(27);"3";CHR$(24);
130 FOR C=0 TO 79
140 LPRINT CHR$(27);"K";CHR$(144);CHR$(1);
150 FOR Y=199 TO 0 STEP -1
160 P=PEEK(Y*80+C):IF P=13 THEN P=12
170 LPRINT CHR$(P);CHR$(P);
180 NEXT:LPRINT:NEXT
190 LPRINT CHR$(27);"2";CHR$(12);
200 DEF SEG
```

**Why sideways?** One byte in the screen memory is 8 dots in a row, *next* to each other. One byte for the printer is 8 dots *below* each other. Turned by 90 degrees, they are the same, and BASIC has nothing to calculate. Each byte goes out twice, because the dots of this screen are twice as high as wide.

It takes 107 seconds in the emulator. A real printer may be slower.

---

## C

With the [C starter kit](../examples/c-starter), printing needs one BIOS call:

```c
#include "mindset.h"

static int send(unsigned char byte)             /* 0 if the printer does not take it */
{
    ms_regs r = {0};

    r.ax = byte;                                /* AH = 0 prints AL, DX = 0 is the first printer */
    ms_bios(0x17, &r);
    return !(r.ax & 0x0100);
}

static void print(const char *text)
{
    while (*text && send(*text++)) ;
}

int main(void)
{
    int i;

    print("Printed by C\r\n");
    print("\033E" "Bold" "\033F" " and plain\r\n");
    print("\033K"); send(200); send(0);         /* 200 columns of 8 dots follow */
    for (i = 0; i < 200; i++) send(1 << (i & 7));
    print("\r\n\f");
    return 0;
}
```

`print` stops at a zero byte, so send pictures with `send`.

---

## Assembly

| Way | Use it for |
| :--- | :--- |
| `INT 17h`, `AH=0`, `AL` = character, `DX=0` | **Our advice.** The same as on a PC. Bit 0 of `AH` is set if the printer did not take it |
| `INT 17h`, `AH=2`, `DX=0` | The state of the printer, in `AH` |
| `INT EEh`, `AH=23h`, `CX` = length, `ES:SI` = text, `DX=0` | The Mindset's own call, for many bytes at once ([details](bios-reference.md)) |
| `INT 21h`, `AH=05h` | One character through MS-DOS |

**First look whether there is a module.** The word at `0040:0008` is 0 without one:

```nasm
        mov     ax,40h
        mov     es,ax
        cmp     word [es:8],0
        je      no_printer
```

[`printpic.asm`](../tools/examples/printpic.asm) does all of this. It draws a picture in 16 colors and prints it. Each dot of the screen becomes 2 × 2 dots on paper, with none to all four of them black. So 16 colors turn into five shades of gray. `Esc` stops it.

```bash
yasm -f bin printpic.asm -o printpic.com
```

To print your own picture, replace the part that draws the rings.

> **The program hangs and prints nothing?** This happened to us here. Yasm turns a jump that is too far, such as `jc far_label`, into an instruction that a Mindset does not have ([more](developer-workflow.md)).

---

## Printer Codes

Most begin with the byte 27, called `ESC`. In BASIC that is `CHR$(27)`, in C `"\033"`. A number such as *n* is **one byte**, not a digit.

| Code | On | Off |
| :--- | :--- | :--- |
| Bold | `ESC E` | `ESC F` |
| Printed twice, a little lower | `ESC G` | `ESC H` |
| Italic | `ESC 4` | `ESC 5` |
| Underlined | `ESC -` 1 | `ESC -` 0 |
| Double width | `ESC W` 1 | `ESC W` 0 |
| Double width, only for this line | 14 | 20 |
| Small: 17 letters an inch | 15 | 18 |
| 12 letters an inch, not 10 | `ESC M` | `ESC P` |
| Raised, lowered | `ESC S` 0, `ESC S` 1 | `ESC T` |

| Code | What it does |
| :--- | :--- |
| 13, 10, 12 | Back to the left edge, one line down, next page |
| `ESC @` | Everything back to normal. A good first code |
| `ESC 2`, `ESC 0` | 6 or 8 lines an inch |
| `ESC 3` *n* | Lines are *n*/216 inch apart. 24 fits pictures: no gap between the rows |
| `ESC J` *n* | Down by *n*/216 inch, now |
| `ESC C` *n* | A page has *n* lines |
| `ESC l` *n*, `ESC Q` *n* | Left and right margin, in letters |

These are the codes that the viewer and the emulator's printer know, with a few more. A code they do not know prints nothing, and the viewer names it.

### How Pictures Work

The print head has 8 wires for pictures, one below the other. **One byte is one column of 8 dots.** The highest bit (128) is on top.

1. Set the line distance: `ESC 3` 24.
2. Say how many columns follow: `ESC K` *low high*. The number is *low* + 256 × *high*. So 400 is `144` `1`.
3. Send that many bytes. The printer takes **every** byte as dots now, also 13 and 27.
4. Send 13 and 10. Go on with 2 for the next 8 rows of dots.
5. At the end, `ESC 2` for normal lines.

| Code | Dots an inch | Columns across 8 inches |
| :--- | ---: | ---: |
| `ESC K` | 60 | 480 |
| `ESC L` | 120 | 960 |
| `ESC Z` | 240 | 1920 |
| `ESC *` 4 | 80 | 640 |
| `ESC *` 5 | 72 | 576 |
| `ESC *` 6 | 90 | 720 |

Down the page there are always 72 dots an inch. With `ESC *` 5, a circle is round. `ESC *` takes its mode first, then *low* and *high*. Printers older than the FX-80 may not have it.

---

## When It Goes Wrong

### Carriage Return and Line Feed

This is the most common trouble. Programs end a line in one of two ways:

| The program sends | Set the printer to | Otherwise |
| :--- | :--- | :--- |
| 13 and 10: MS-DOS, BASIC, most programs | *Automatic line feed* **off** | An empty line after each line |
| Only 13: GEM | *Automatic line feed* **on** | All on one line, black on black |

On old printers this is a small switch. The emulator and the viewer look at each page and find out by themselves. If the viewer guesses wrong, choose it under *New line after a carriage return*.

### Other Problems

| You see | Reason |
| :--- | :--- |
| `Device Unavailable` in BASIC | No printer module, or the BIOS did not find it |
| Nothing, or the page comes late | The last page stays in the printer. Send 12 |
| The picture has white stripes | The line distance is too large: `ESC 3` 24 |
| A picture turns into strange letters | The number behind `ESC K` is too small, or a byte was lost or added. In MS-DOS, use `copy /b`. In BASIC, never send 13 |
| All letters are bold or small | An earlier program left it that way. Send `ESC @` |

---

## Printing from a Real Mindset without a Printer

**An idea, not a plan yet.** A small Arduino board could sit on the cable of the printer module and pretend to be a printer. It would take each byte, confirm it, and send it to a PC through USB. The file could go straight into the Print Viewer. That would save documents from programs that can only print them.

What is missing is a real module to try it on. We know its chip and how the BIOS uses it, but not which wire is where in its 25-pin socket. If you have one, [photos of both sides](https://github.com/thePublicer/mindset_computer_doc/issues) would help.

---

## What Has Been Tested

All of it on 30 December 2026 in Mindset_Rust 0.1.9, with BIOS 1.07 and 2.10. Both sent exactly the same bytes.

| | |
| :--- | :--- |
| **MS-DOS** | `dir >prn`, `copy` with and without `/b`, `INT 21h` `AH=05h` |
| **BASIC** | `LPRINT`, `TAB`, `LLIST`, bold, the picture, and what happens without a module |
| **C and assembly** | The program above, `printpic.asm`, and `INT EEh`, `AH=23h` |
| **The Print Viewer** | One page with all styles and picture codes, and the pages of `printpic.asm`, `printscreen.bas` and the C program. With the Mindset's letters, it was the same as the emulator's pages in every dot |

- **Nothing was printed on real paper or from a real Mindset.** Emulator and viewer follow Epson's codes in the same way, so they can share a mistake.
- **Saving a PDF was not tried.** Your browser does that part, through its normal *Print* window.

## See Also

- [Printer Module](peripherals-and-storage.md#printer-module-any-slot-id-0x70): its ports
- [GEM: Printing](gem-guide.md#printing)
- [BASIC Guide](basic-guide.md)
- [What We Still Don't Know](open-questions.md)
