# GEM Programming Guide

[← Back to README](../README.md)

This guide shows how to write a program for [GEM on the Mindset](gem-guide.md): one with a menu, a window and a mouse. The example, [`boxes.asm`](../examples/gem/boxes.asm), is a complete program of 2.6 KB. It puts a colored box wherever you click.

You need a disk with GEM from the [GEM guide](gem-guide.md), and `yasm` or `nasm`. It helps if you have written a small program before, such as [Your First Game](first-game.md).

---

## GEM or the Mindset's Own Graphics?

| | GEM | [Mindset graphics](programming-guide.md) |
| :--- | :--- | :--- |
| Good for | Tools: windows, menus, dialogs | Games: speed, smooth movement |
| Runs on | A Mindset with our screen driver. A PC or Tandy should do too, since nothing in the example is only for the Mindset; not tried | The Mindset only |
| Screen | The driver chooses it: 640×200, 640×400 or 320×200 | Your program chooses it |
| Needs | GEM on the disk, and a mouse | Nothing |

**Do not mix them.** Both are called with `INT EFh`. While GEM runs, that interrupt belongs to GEM, so a call for the Mindset's graphics goes to the wrong place.

## Build and Run It

In the `tools/gem` folder from the [GEM guide](gem-guide.md#step-1-collect-the-files):

```bash
yasm -f bin ../../examples/gem/boxes.asm -o BOXES.APP
../makedisk.py add ../gemboot.img BOXES.APP --replace --in-place
```

Start GEM, open drive A and double-click `BOXES.APP`. While you work on a program, this is quicker. It starts the program without the desktop, and quitting goes back to MS-DOS:

```
GEMVDI BOXES.APP
```

Try all of it: click in the window, move it, change its size, open *About Boxes*, put the calculator over it.

## The Two Halves of GEM

| | AES | VDI |
| :--- | :--- | :--- |
| Does | Windows, menus, dialogs, mouse, waiting | Drawing |
| `CX` | `00C8h` | `0473h` |
| `DX` | 0 | Offset of the parameter block |
| Parameter block | `ES:BX` | `DS:DX` |
| Then | `INT EFh` | `INT EFh` |

A parameter block is a list of far addresses, each an offset and then a segment:

| | AES | VDI |
| :--- | :--- | :--- |
| 1 | `control`: 5 words | `contrl`: 12 words |
| 2 | `global`: 15 words. Clear them once, then leave them alone | `intin`: numbers in |
| 3 | `intin`: numbers in | `ptsin`: points in, x and y |
| 4 | `intout`: numbers out | `intout`: numbers out |
| 5 | `addrin`: addresses in | `ptsout`: points out |
| 6 | `addrout`: addresses out | |

**The first array says what you want:**

| Word | AES `control` | VDI `contrl` |
| :--- | :--- | :--- |
| 0 | Function | Function |
| 1 | Words in `intin` | Points in `ptsin` |
| 2 | Words in `intout` | (out) points in `ptsout` |
| 3 | Addresses in `addrin` | Words in `intin` |
| 4 | Addresses in `addrout` | (out) words in `intout` |
| 5 | | Sub-function |
| 6 | | Handle: which drawing settings to use |

In the example, two macros fill this in. `aes 101,5,1,0` means: AES function 101, five words in, one word out, no addresses.

## The File

An `.APP` file is an ordinary `.EXE` file with another name. The example writes the header itself and keeps code, data and stack in one segment of memory.

The header asks MS-DOS for just the memory that the program needs, and no more. That matters: GEM and its accessories need the rest.

## What a GEM Program Does

| Step | Calls, in this order |
| :--- | :--- |
| 1. Say hello | `appl_init`, `graf_handle`, `v_opnvwk` |
| 2. Show the menu | `rsrc_obfix` for each object, `menu_bar` |
| 3. Open a window | `wind_get` (the free area), `wind_create`, `wind_set` (its name), `wind_open` |
| 4. Wait, and do what the message says | `evnt_multi`, again and again |
| 5. Clean up | `wind_close`, `wind_delete`, `menu_bar`, `v_clsvwk`, `appl_exit` |

You do **not** draw the window's content after opening it. GEM sends a message when it is time to.

### Waiting

`evnt_multi` waits for several things at once. The example asks for messages and for a click of the left button. Never wait in a loop of your own: menus, accessories and other windows only work while your program is inside such a call.

A click counts as long as the button is down. So the example waits for the release (`evnt_button`) before it goes on. Without that, one long click made many boxes.

### Messages

A message is 8 words. Word 0 is its number:

| Number | Name | The user… | The example does |
| ---: | :--- | :--- | :--- |
| 10 | `MN_SELECTED` | chose from the menu. Word 3 is the title, word 4 the entry | What the entry says, then `menu_tnormal`, or the title stays black |
| 20 | `WM_REDRAW` | uncovered a part of the window. Words 4–7 say which | Draws that part |
| 21 | `WM_TOPPED` | clicked on the window behind another one | `wind_set` with 10 |
| 22 | `WM_CLOSED` | clicked the close box | Ends |
| 23 | `WM_FULLED` | clicked the full box | `wind_set` with 5 and the biggest size, or the size before |
| 27, 28 | `WM_SIZED`, `WM_MOVED` | changed size or place. Words 4–7 say where to | `wind_set` with 5 |

GEM only *asks*. Nothing moves until your program calls `wind_set`.

### Drawing in a Window

This is the part that most first programs get wrong. Another window or the calculator may lie on top of yours, and the VDI does not know that. So never just draw. GEM keeps a list of the rectangles of your window that can be seen:

1. `wind_update` with 1: nobody else draws or opens a menu now.
2. `graf_mouse` with 256: hide the pointer.
3. `wind_get` with 11: the first rectangle. If its width and height are 0, go to step 6.
4. Work out what it has in common with the part from the message. If something is left, set `vs_clip` to it and draw **everything**. The VDI leaves out what is outside.
5. `wind_get` with 12: the next rectangle, as in step 3.
6. `vs_clip` off, `graf_mouse` with 257, `wind_update` with 0.

When your program changes something itself, such as adding a box, it does the same for the whole window.

Keep places as seen from the window's corner. The window will be somewhere else next time.

### The Menu

A menu is a tree of objects of 12 words each: next, first child, last child, type, flags, state, a far address or colors, x, y, width, height. The example has it as a table.

- Places are in characters. `rsrc_obfix` turns them into dots, so the menu fits every screen driver.
- The first menu must have eight entries: yours, a line, and six empty ones. GEM puts the desk accessories there.
- The last object needs the flag `20h`.

The usual tools for drawing menus and dialogs make a `.RSC` file instead, which `rsrc_load` reads. We have not tried them.

## Every Call in the Example

These work on the Mindset, with our driver. "In" and "Out" name the words.

**AES**

| No. | Name | In | Out |
| ---: | :--- | :--- | :--- |
| 10 | `appl_init` | | Our number, or -1 |
| 19 | `appl_exit` | | |
| 21 | `evnt_button` | Clicks, buttons, state to wait for | Clicks, x, y, buttons, keys |
| 25 | `evnt_multi` | 16 words: what to wait for, and the details of each | What happened, x, y, buttons, keys, key, clicks |
| 30 | `menu_bar` | 1 show, 0 remove. Address: the menu | |
| 33 | `menu_tnormal` | Title, 1. Address: the menu | |
| 52 | `form_alert` | Which button `Enter` means. Address: the text | The button |
| 77 | `graf_handle` | | VDI handle, then width and height of a letter and of a box around it |
| 78 | `graf_mouse` | 0 arrow, 256 hide, 257 show | |
| 100 | `wind_create` | Parts, then the biggest x, y, width, height | Window, or a negative number |
| 101 | `wind_open` | Window, x, y, width, height | |
| 102, 103 | `wind_close`, `wind_delete` | Window | |
| 104 | `wind_get` | Window (0 is the desktop), what | Then four words from the second one on |
| 105 | `wind_set` | Window, what, four words | |
| 106 | `wind_find` | x, y | The window there |
| 107 | `wind_update` | 1 begin, 0 end | |
| 114 | `rsrc_obfix` | Object. Address: the tree | |

- **What to ask with `wind_get`**: 4 the inside of the window, 5 all of it, 6 its size before, 7 the biggest size, 11 and 12 the visible rectangles.
- **What to change with `wind_set`**: 2 name (offset, segment), 5 place and size, 10 bring to the front.
- **Parts of a window**, added up: 1 name, 2 close box, 4 full box, 8 can be moved, `20h` can change size.
- **An alert** is one line of text: `[1][First line|Second line][ OK ]`. The number is the picture, 0 to 3.

**VDI**

| No. | Name | What it does |
| ---: | :--- | :--- |
| 100 | `v_opnvwk` | Gives you drawing settings of your own. Put the handle of `graf_handle` in `contrl` first; the new one comes back there. `intin`: ten times 1, then 2 |
| 101 | `v_clsvwk` | Gives them back |
| 129 | `vs_clip` | `intin` 1: draw only inside two corners. 0: everywhere |
| 11, sub-function 1 | `v_bar` | A filled box between two corners. The second one is inside the box |
| 8 | `v_gtext` | Text: one *word* for each letter. The point is the left end of the line the letters stand on |
| 22 | `vst_color` | Color of text |
| 23, 24, 25 | `vsf_interior`, `vsf_style`, `vsf_color` | How to fill: 1 solid or 2 pattern; which pattern; color |
| 32 | `vswr_mode` | 1: replace what was there |

**Colors:** 0 is white, 1 black, 2 red and 3 green. With `MINDM400` everything but white is black. `MINDC320` has 16. `MINDC400`, for the Mindset II, has the same four as `MINDC200`.

## Things That Went Wrong for Us

| You see | Reason |
| :--- | :--- |
| The hourglass stays, and nothing happens | The assembler used an instruction of the 386. `yasm` does that for a conditional jump that is too long, even after `cpu 186`. The Mindset's 80186 stops there. Make a listing with `-l` and look for it: `grep -E '^ *[0-9]+ [0-9A-F]{8} 0F8' boxes.lst`. Jump around a `jmp` instead |
| Many boxes from one click | The button was still down. See [Waiting](#waiting) |
| Text touches the edge with one driver only | Letters are 8 or 16 dots high. Ask `graf_handle` instead of using a fixed number |
| The first line of a menu is cut off at the top | Normal at 640×200: GEM's own desktop has it too |

To find out where a program hangs, see [the hang finder](../tools/guides/pc-programs.md#hang-finder).

## In C

The calls are the same. C programs for GEM used a set of small functions with these names, the *bindings*, from Digital Research's toolkit. We do not have it and have not tried GEM with the [C Starter Kit](c-starter-kit.md). The table above is enough to write the few functions you need.

## What Has Been Tested

`BOXES.APP` ran in [Mindset_Rust](emulator-guide.md) 0.1.3 with GEM 1.2 and our screen driver, on BIOS 1.07 with 256 KB and 2.10 with 512 KB:

| | Result |
| :--- | :--- |
| Window, menu and boxes with `MINDC200`, `MINDM400`, `MINDC320` | Yes |
| Moving, changing the size, full size and back | Yes, with `MINDC200` |
| *Clear*, *Quit*, the close box, the alert | Yes, with `MINDC200`. The alert on 2.10 only |
| The calculator over the window, and the window in front again | Yes, on 2.10 with `MINDC200` |
| Started from the desktop and back to it, and with `GEMVDI BOXES.APP` | Yes |

The call numbers and registers were compared with GEM's own programs. Not tried: a real Mindset, a PC, other versions of GEM.

## See Also

- [GEM on the Mindset](gem-guide.md): making the disk
- [Screen driver for GEM](../tools/guides/pc-programs.md#screen-driver-for-gem)
- [Programming Guide](programming-guide.md): the Mindset's own graphics
