# What We Still Don't Know

[← Back to README](../README.md)

This page lists what no manual, drawing or program has told us about the Mindset, and what would settle each question. Much of what we write here comes from reading Mindset's own code and from emulators. **Our tests have not run on a real machine yet.**

| You have | You can answer |
| :--- | :--- |
| A working Mindset and one empty 360 KB floppy | [Most of this page](#with-the-test-disk), in one evening |
| Also a mouse, a Mindset II, or both | [The questions about them](#mouse-and-mindset-ii) |
| An oscilloscope, or just a multimeter | [The connectors](#with-a-measuring-instrument) |
| Old disks, manuals or a module | [What is missing](#from-a-drawer-or-an-attic) |

If you know something, please open an [issue](https://github.com/thePublicer/mindset_computer_doc/issues). "It works as expected" is an answer too.

---

## With the Test Disk

**[Help Us Test](help-us-test.md)** shows how to get the test disk and run it. The [longer guide](real-mindset-testing.md#3-run-the-tests) explains every part. It writes every answer to a file, and the [Result Reader](https://thepublicer.github.io/mindset_computer_doc/tools/results.html) puts them into words. The choices are those of its menu. Choice 4 can stop the machine, so do it last.

### The most important ones

| Question | What we have so far | Answered by |
| :--- | :--- | :--- |
| **How fast is the graphics chip?** Every number in the [Graphics Speed Guide](graphics-speed.md) depends on it | The emulators disagree: a box of 160 × 100 takes 8.9 to 9.5 ms, 1.5 ms or 0.3 ms. The slowest one was fitted to a video of a real Mindset | Choice 1: `Box 160 x 100`, `Whole screen`, `Picture 160 x 100` |
| **Are the 80 expected answers right?** Two emulators were repaired to fit them | They come from Intel's and Mindset's manuals, and a few from the BIOS or common knowledge | Choice 1. Any `FAIL` is news |
| **What does a program get when it reads a port of the IBM PC?** Many PC games depend on it | The BIOS answers through [`NMI`](bios-reference.md#emulated-ibm-pc-ports). [The drawing](schematics.md#reading-a-pc-port) and the code of the BIOS agree. Nobody has seen the answers on a real one | Choice 1: the line `Port 201`, `Port 3DA` |
| **How does the chip copy from right to left?** | Our own guess: the address is that of the last word. MAME ignores the direction | Choice 4: `Right to left: words written`. `0340` = the guess is right |

### Processor

| Question | What we have so far | Answered by |
| :--- | :--- | :--- |
| **How fast is the processor?** The [Processor Speed Guide](processor-speed.md) depends on it | The emulators disagree: `REP MOVSW` takes 8.8, 8 or 16 clocks for each word. Intel says 8, without memory refresh | Choice 1: the part `Processor speed`, from test disk 7 on |
| How long do 100 `NOP`s take, and 100 words of DMA? | 296–320, about 500 or 200 clocks, and 880–900, about 110 or 16 | Choice 1, measured values of page 1 and 2 |
| Does an interrupt wait after every segment register, or only after `SS`? | The manual names `SS`. The emulators are split | Choice 4: `Wait after MOV DS …` |
| What do opcodes do that are not in the manual, such as `D6`? | Each emulator has its own answer | Choice 4: the lines with `Opcodes`, `LEA`, `Segment numbers`, `REP` |
| What is in the flags that the manual calls undefined? | The emulators agree on some | Choice 4: `Undefined flags` |

### Graphics and display chips

Both chips were made for Mindset, and no data sheet is known.

| Question | What we have so far | Answered by |
| :--- | :--- | :--- |
| What does bit 15 of the drawing packet do? The BIOS sets it when it writes text | Perhaps "keep the other settings". [Why we think so](accuracy-test.md#6-undocumented-the-graphics-chip) | Choice 4: `Bit 15 keeps …` |
| What do bits 13, 1 and 0 do, and the commands that the BIOS never gives? | Nothing at all is known | Choice 4: `Packet bits`, `Commands` |
| Do the ports `8302` to `831E` start the graphics chip like `8300`, and does reading `8300` start it, too? | [The drawings](schematics.md#ports) say yes. No emulator does it | Choice 4: `Start: WAIT …`, from test disk 10 on |
| Does the chip wait while the picture is being shown? | One emulator makes it wait a little, two do not | Choice 4: `Drawing outside the picture` and the two lines below |
| Can a program see which line or half picture is being shown? | No bit of display register 5 changes in any emulator | Choice 4: `Display register 5` |
| What can be read from the other display registers? | The emulators agree, but they share much of their knowledge | Choice 4: `Display register 0, 2, 3 …` |

### Memory, ports and disk

| Question | What we have so far | Answered by |
| :--- | :--- | :--- |
| What do empty addresses return? | `FFFF` or `0000` | Choice 4: `Word at …` |
| Does the display chip also answer at other ports? | Not in the emulators. The decoder [selects the chip](schematics.md#ports) from `8320` to `833E`, but the chip may look at the address itself | Choice 4: `Address lines that port 8322 ignores` |
| How soon does a held key repeat, and how fast? | About 500 ms, then about 20 a second | Choice 1, page 5 |
| How fast does the head of the drive move? | 119–166 ms for 20 tracks | Choice 1, page 5 |

---

## Mouse and Mindset II

| Question | What we have so far | Answered by |
| :--- | :--- | :--- |
| Does slow movement to the left or up get lost? | [The keyboard's own program](peripherals-and-storage.md#mouse--joystick-interfaces) loses about half of it in the emulator. How a real mouse counts is not known | Choice 6, with a mouse |
| Do keys get lost if you type while the mouse moves? | [The keyboard's own program](peripherals-and-storage.md#mouse--joystick-interfaces) forgets its queue after about 8 keys in the emulator. The mouse must not rest in between | Choice 7, with a mouse |
| Does port `8200` choose which half of the video memory the Mindset II shows? | [640×400 with 4 colors](graphics-vdp-gcp.md#640400-with-4-colors-on-the-mindset-ii) depends on it. We know it from BIOS 2.10 and PC Paintbrush II, and the emulator was made to fit. [A drawing changed by hand](mindset-ii.md#a-schematic-changed-by-hand) has the same choice, but on the auxiliary output of the System MCU. From test disk 9 on, the choice tries both | Choice 8 on a Mindset II, with a photo |
| What are ports `82C0` and `82E0` of the Mindset II? | BIOS 2.10 reads bit 0 of `82C0` in every picture and writes to `82E0` if it is 1. On the first Mindset [both are spare](memory-and-ports.md#what-the-schematic-says) | `Ports 82C0 and 8380` in choice 4 is a first step. A drawing of the Mindset II's main board would settle it |
| Do our results hold for the Mindset II at all? | BIOS 2.10 was only run in emulators, and one of them was made from the other | Choices 1, 4 and 8 on a Mindset II |

---

## With a Measuring Instrument

These matter to anyone who builds a [module](module-guide.md) or a [cartridge](cartridge-guide.md). Pins of the 36-pin module connector:

| Question | What we have so far |
| :--- | :--- |
| Is `RESET` on pin 25 low while the machine runs? | [The drawing of the main board](schematics.md#the-module-connector) says so. A multimeter is enough |
| Do `CLOCK 0` (pin 26) and `SYSCLK` (pin 34) have 18.2 pulses a second and 6 MHz? | So says the same drawing, with the values from the BIOS |
| Are `AUDIO IN` and `AUDIO OUT` (pins 32 and 33) connected to anything? | Probably not, by the drawing |
| Which slot numbers are module ports 1 and 2? | The Service Manual uses the port numbers, the BIOS the slot numbers |
| How thick is a cartridge board, and where are all its holes? | [The drawing](cartridge-guide.md) leaves this out. A ruler and a photo help |

> **Be careful.** A slipped probe can destroy a machine that is hard to replace. Do not start with this if you have not measured on running boards before. The power supply holds dangerous voltages.

---

## From a Drawer or an Attic

| What is missing | Why it matters |
| :--- | :--- |
| Another BIOS than 1.07 and 2.10 | The test disk shows a number: `8E78` is 1.07, `924C` is 2.10. Anything else is new to us |
| Original disks of Lumena, Designer, 4-Point or Caddraft | [Our copies do not start](software-catalog.md#missing-software) |
| Any `M42xx` program for the Mindset II | We have none |
| A list of module numbers | The video modules had some that we do not know |
| Any paper about the graphics or display chip | It would answer more than all the tests here |

Please copy old disks [before you use them](floppy-preservation.md).

---

## What an Answer Changes

- **Speed of the graphics chip:** the speed guide, both emulators, and the advice on how many sprites fit into a picture.
- **A failed accuracy test:** the test, the document it came from, and both emulators, which were changed to pass it.
- **Slow mouse movement:** the emulator hides the loss today. If real mice do not lose anything, it can stop.
- **Keys lost while the mouse moves:** the emulator hides this too.
- **Port `8200`:** the emulator, and our GEM driver for the Mindset II.
- **Bit 15 and the direction bit:** faster text and scrolling for new programs.

## See Also

- [You Found a Mindset](found-a-mindset.md): in a safe order, and what is rare
- [Testing on a Real Mindset](real-mindset-testing.md)
- [Accuracy Test](accuracy-test.md)
- [Emulator Guide](emulator-guide.md)
- [Memory and Port Map](memory-and-ports.md)
