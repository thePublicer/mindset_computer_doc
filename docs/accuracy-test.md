# Accuracy Test

[← Back to README](../README.md)

Does an emulator, or a copy of the machine in an FPGA, behave **exactly** like a Mindset? `accuracy` checks 95 things, most of them promised by a manual, and measures 75 things that no manual says. The idea comes from [AccuracyCoin](https://github.com/100thCoin/AccuracyCoin), a test like this for the NES.

> **Nobody has run it on a real Mindset yet.** The expected answers come from the manuals. If a real Mindset fails a test, the test or the manual is wrong, and we would like to know. [Send us your results](#send-in-your-results).

This is not a search for broken chips. For that, use the [hardware tester](../tools/guides/bios-and-testing.md#hardware-tester).

---

## Run It

```
tools/accuracy.py accuracy.com        # start it from MS-DOS
tools/accuracy.py accuracy.bin        # or from a cartridge
```

| Key | What it does |
| :--- | :--- |
| `1` | Processor |
| `2` | Timers, interrupts and DMA |
| `3` | Graphics chip |
| `4` | Display |
| `5` | Sound, keyboard, clock and disk |
| `6` | Undocumented, graphics chip: 22 more measured values. Read [the warning](#6-undocumented-the-graphics-chip) first |
| `7` | Undocumented, processor, memory and ports: 22 more. The same warning |
| `8` | BIOS calls |
| `A` | Pages 1 to 5 and 8, then the summary |
| `S` | The summary: all results in short lines |
| `Esc` | End |

On pages 3, 4 and 8 the screen flickers and shows test pictures. The results come afterwards.

Page 5 takes about a minute and needs two things from you:

- **A disk** in drive A, for the tests that read. Any normal MS-DOS disk will do. Nothing is written to it.
- **The space bar.** Hold it for two seconds when the program asks. If you do nothing for 10 seconds, it goes on without this test.

### Two kinds of test

| It says | Meaning |
| :--- | :--- |
| `pass` | Every check in this test gave the documented answer |
| `FAIL 3  found 7EFD not 40FD` | The third check was wrong. The test stops at the first wrong check |
| `0140 = 320` | A **measured** value, in hexadecimal and decimal. There is no right or wrong: no document gives the answer, or two documents disagree |
| `not run` | Only on page 5: no key, no drive, no disk, or a disk that the BIOS cannot read |

To see what check 3 was, find the test in [`accuracy.asm`](../tools/examples/accuracy.asm) and count the lines with `is` and `near_to`. Many have the number as a comment.

### The summary

```
1 ....1....2...... 0002 0000 FFFE 0000 0000 0000
2 ..................4. 0140 0374
3 .....3........... 0000 F00F 000F 2450 0112
4 ........... 61C0 61C1 0804 4A1C 0080
5 ................ 00C8 01F6 0200 0064 07D1 00A6
8 ............... 4000 BBE8 4001 0007 0000 0000 0000
```

One line for each page. A dot is a pass, a number or letter is the code of the failed check (`A` is 10), and `?` was not run. The measured values follow. The order is that of the tables below.

---

## 1. Processor

| Test | What must happen | Source |
| :--- | :--- | :--- |
| Opcodes that do not exist | `63`–`67`, `F1`, `0F`, `FE /7` and `FF /7` call interrupt 6 | A |
| BOUND | Interrupt 5 outside the limits. The limits themselves are allowed, and numbers have a sign | B |
| Division errors | Interrupt 0 when the result does not fit. −32768 and −128 are allowed, unlike on the 8086 | A |
| Shift counts above 31 | Only the lowest 5 bits of the count matter | A |
| Words at the end of a segment | The second byte of a word at `FFFF` goes **behind** the segment, not to its start. The same for `PUSH` with `SP` = 1 | A |
| PUSHA and POPA | The order on the stack, and the `SP` from before | B |
| ENTER and LEAVE | Levels 0, 1 and more | B |
| PUSH and IMUL with a number | Small numbers keep their sign | B |
| INS and OUTS | Repeated, and with another segment | B |
| Coprocessor instructions | They call interrupt 7 only if bit 15 of the relocation register is set. The address on the stack is that of the instruction or its prefix | C |
| Single step | One interrupt 1 after one instruction, with interrupts off inside | common |
| INT 3 and INTO | The right number and return address | common |
| Flags | 18 additions and subtractions | common |
| Decimal instructions | `DAA`, `DAS`, `AAA`, `AAS`, `AAM`, `AAD` with every pair of numbers | common |
| Multiply and divide | Signs, the carry, and the rest | common |
| String instructions | Length 0, both directions, and a copy that is interrupted all the time | common |

| Measured | Why |
| :--- | :--- |
| Division error returns to + | How far behind the start of the instruction the program goes on. The 8086 and 80286 differ here |
| Unknown opcode returns to + | The same for interrupt 6 |
| PUSH SP pushes SP + | `FFFE` is the 8086's way, `0000` the 80286's |
| Undefined flags after MUL | The manual leaves them open |
| Interrupted copy resumes at prefix | With two prefixes. Two places in Intel's manual disagree. 0 is the first, 1 the second, 2 the instruction without any |
| Bytes fetched in advance | How far ahead a program can change itself without effect |

## 2. Timers, Interrupts and DMA

Timer 1 and DMA channel 1 are used here. The BIOS needs them only for the disk drives.

| Test | What must happen | Source |
| :--- | :--- | :--- |
| Speed of the timers | Timer 1 counts once every 4 clocks | C |
| Timer 1 behind timer 2 | It counts once when timer 2 starts again | C |
| Maximum count | The program never sees the maximum itself | C |
| Run once | The timer stops, and its sign stays until the program clears it | C |
| INHIBIT bit | Without it, the start bit does not change | C |
| Two maximum counts | They take turns, and a bit says which one is in use | C |
| Count above the maximum, maximum 0 | It runs on to 65535 first. Maximum 0 means 65536 | C |
| Timer interrupt | Number `12h`, once, and the status says which timer | C |
| Masks and requests | A masked interrupt waits. The mask is the same bit in two registers | C |
| Two interrupts at once | The more important one is first | C |
| Interrupt inside an interrupt | Only a more important one gets through | C |
| Priority mask | Less important ones wait | C |
| End of interrupt | With and without a number | C |
| Poll registers | One only looks, the other accepts the interrupt | C |
| DMA copies words | Data, pointers, count, and the stop at 0 | C |
| DMA directions | Forward, backward, and staying in place | C |
| DMA at odd addresses | Words still arrive whole | C |
| DMA start bit | It needs the "change" bit | C |
| DMA interrupt | Only if **both** the interrupt bit and the "stop at 0" bit are set | C |
| DMA across 64 KB | Pointers have 20 bits | C |

**Measured:** the clocks for 100 `NOP`s and for 100 words of DMA. They depend on how the processor, memory refresh and graphics share the memory.

## 3. Graphics Chip

Most tests draw a small random picture twice: once with the BIOS and the graphics chip, and once dot by dot with the processor, following the words of the Developer's Guide. Both must be the same.

| Test | What must happen | Guide page |
| :--- | :--- | :--- |
| Eight ways of combining | Replace, AND, OR, XOR, and the same with the source inverted | 4-30 |
| Every position to every other | All shifts inside a word | 4-38 |
| Transparent dots | Dots of color 0 are left out, with 1, 2 and 4 bits for each dot | 4-30 |
| Write mask | Protected bits stay | 4-35 |
| Source mask | Bits of the source count as 0 | 4-38 |
| Directions | Upside down, mirrored, and pictures that overlap themselves | 4-38 |
| Boxes | `BLT COPY WORD` | 4-43 |
| Fill the whole buffer | Ignores mode and clip rectangle | 4-69 |
| Fast mode | Copies whole words, whatever is set | 4-38 |
| Clipping | Dots outside stay, and `GCP WAIT` counts them | 4-58 |
| Clip rectangle | A new destination resets it, and one that is too large is cut | 4-52 |
| Linked lists, no size | The list ends where it says, and empty boxes draw nothing | 4-38 |
| Collisions | The color, the bits that do not matter, and which box it was | 4-50 |
| Interrupt after drawing | One call for each box, with the ID | 4-54 |
| Save and restore | The state of the graphics calls | – |
| On the screen | The same drawing in the real screen memory | – |
| Processor in the screen memory | Single bytes, and words at odd addresses | – |

| Measured | Why |
| :--- | :--- |
| Masked dots: left out 0, drawn 1 | If the source mask makes a dot 0, is it transparent? |
| Write mask FF00, source mask FF00 | Where in a word the mask begins, and which of its bytes is on the left |
| Box 160 × 100 | Time until it is drawn, and until the call returns |

## 4. Display

| Test | What must happen | Guide page |
| :--- | :--- | :--- |
| Length of a frame | 16.7 ms, give or take 0.1 | 4-6 |
| Interrupts in each frame | One flyback and one display interrupt | 4-16 |
| Display interrupt in every mode | In all graphics modes. In text mode BIOS 1 does not call your routine, and BIOS 2 does | 4-16 and BIOS |
| Line 199 after a new mode | The interrupt comes at the last line | 4-9 |
| Line of the display interrupt | From the last line to the flyback and the next picture. All lines take the same time | 4-6 |
| What a new mode resets | Masks, clipping, collisions, and an empty screen | 4-9 |
| Information about the mode | Dots, bits and buffers for modes 0 to 6 | 4-8 |
| Switching buffers | It waits for the flyback. With 128 KB of screen memory, BIOS 2 switches at once | BIOS |
| Palette | Colors and border can be read back | 4-19 |
| Interrupt priorities | As in table 3-1 | 3-43 |
| Display control register | It can be read, changed and put back, as the BIOS does | BIOS |

**Measured:** the length of a frame, the same with interlace, the time from line 199 to the flyback, and from line 0 to line 199. All are in steps of 2/3 µs. The last value is display register 5.

## 5. Sound, Keyboard, Clock and Disk

| Test | What must happen | Source |
| :--- | :--- | :--- |
| Status of the sound chip | It takes a byte within a millisecond. A status bit says whether the last one was a command | D |
| Sound modes and registers | All four modes take all registers and go on answering | Guide pages 5-8 and 5-9 |
| Lights | Green and yellow go on and off, as the system controller sees its own outputs. They are put back | Guide page 10-9 and BIOS |
| Space bar | One code when it goes down, another when it comes up, and the right answer from `INT 16h` | BIOS |
| Setting the clock | Time, date, alarm time and the "valid" mark come back as they were set | Guide pages 7-5 to 7-12 |
| Speed of the clock | Three seconds, give or take 1%, compared with timer 0 | – |
| Calendar | Midnight on 28 and 29 February 1984, 28 February 1985, 30 April and 31 December, with the day of the week | – |
| Alarm | Your routine is called once, at the right second, and not if the alarm is off | Guide pages 7-3 and 7-13 |
| Unknown disk commands | The answer is one byte, `80h`. The same for "why did you interrupt?" when there was no interrupt | E * |
| Back to track 0 | An interrupt at the end, "busy" until the program asks why, and the right answer | E * |
| Seek | To track 5 and back, and the "track 0" signal of the drive | E |
| Read ID | Track, side, number and size of the next sector | E |
| Read a sector | Through DMA: the same 512 bytes that the BIOS reads, and not one more | E * |
| Read two sectors | The controller goes on to the next sector by itself | E |
| Missing sector | It gives up, with "no data" | E |
| End of the track | It stops after the last sector that the program allows, with "end of cylinder" | E * |

\* We found no sentence for part of this in the data sheet: that a question without a reason gives `80h`, how long a drive counts as busy, which sector number comes back after a normal end, and the exact cause of "end of cylinder". For these parts we used what is generally known about this controller.

The five tests that read need a disk, and "Read a sector" compares with the BIOS. A fault that also stops the BIOS from reading gives `not run` and not `FAIL`. If a good disk is in the drive and you still see `not run`, that is a fault too.

| Measured | Why |
| :--- | :--- |
| Sound chip takes 10 bytes, microseconds | In mode 4, which is for digitized sound. The guide says about 22 µs for each byte |
| First repeat of a key, ms | From pressing the key to its first repeat |
| Ten more repeats, ms | The speed after that |
| Year after 99 | The guide allows 0 to 99 and does not say what follows |
| Ten turns of the disk, ms | 2000 on a drive that turns 300 times a minute |
| Seek over 20 tracks, ms | With the step time that the BIOS sets |

## 6. Undocumented: the Graphics Chip

This page and the next ask what the chips do where no document says anything, or where only a guess exists. They only **measure**. Nothing can pass or fail.

> **It can stop the machine.** The graphics chip gets orders that no program is known to give it. Both pages only start when you press `Y`, and `A` leaves them out. Take the disks out first. Each line is on the screen before the next test begins, so if the machine stops, note the last line, then switch it off and on.

In an emulator these values only show what its author chose. They become useful when a **real Mindset** gives them.

| Measured | How to read it |
| :--- | :--- |
| Rows of memory, density 0 and 3 | The display control register has two bits for the dots in a byte. The BIOS never sets both. The left two digits are the normal picture, the right two the unknown one: `88` = 160 bytes in a row, `44` = 80, `22` = 40 |
| AAM and AAD with 16 | `3535` if they work with other numbers than 10. `5323` if they always use 10 |
| Opcodes D6, F6 /1 and D0 /6 | One digit for each: 0 = does nothing, 1 = calls interrupt 6, 2 = works like `SALC`, `TEST` and `SHL`, 3 = gives `FF`, 4 = something else |
| Display register 0, 2, 3, 4, 6, 7 | What can be read there. Register 1 gives dots of the picture, and 5 is on page 4 |
| Display control bits 15, 12, 3 | Which of these bits keep a new value: `9008` = all three |
| Status word after drawing | As the processor reads it. The program clears the word first |
| Collision with all but one color | The mode that only the *ISV Toolkit Guide* mentions. Four boxes: on the color, on another, on the color with one other dot, and with a mask that ignores everything. 1 = collision. By that guide it should be `0110` |
| Transparent, 8 bits for a dot | A depth that no screen mode has. `01FF` = 8 bits belong together, `F1FF` = 4 |
| Collision, 8 bits for a dot | Pattern `12` on `12`, `32` and `13`. `0100` = all 8 bits count, `0110` = only the lower 4 |
| Copy onto itself, to the right | 1 2 3 4 5, moved by one word without asking for right to left. `1111` = each word is written before the next is read, `1234` = the source is read ahead |
| Right to left: words written | The words 4 and 5 go to word 3, and the digits show words 1 to 4. `0045` = the direction does not matter, `0340` = the address is that of the last word. Mindset_Rust's right-to-left copy is a guess, and this checks it |
| in fast mode | The same |
| Waits for width 0, height 0 | How often the processor asks until the chip has finished, two digits each. A small number means that nothing was drawn. `FF` means that 0 stands for 65,536 or so. The write mask keeps the memory safe |
| Bit 15 keeps width, way, both masks | See below. 1 = the old value was used, 0 = the new one, 2 = nothing was drawn |
| Packet bits 13, 1, 0 | Bits that the BIOS never sets. 0 = no difference, 1 = another picture, 2 = another status, `F` = the chip did not finish |
| Commands 0501, 0001, 0004, 0100 | The BIOS gives `0101` and `0005` to draw, and `0501` when it sets a screen mode. 0 = draws nothing, 1 = the usual picture, 2 = something else, `F` = the chip did not finish |

| Start: WAIT, other ports, reading 8300 | See below. Mindset's drawings predict `01F1` |

If the chip does not finish, the tests after it say `not run` or show `F`, and the BIOS may stop at its next drawing.

**Bit 15 of the packet.** When the BIOS writes text, it uses two packets in turn. It sets bit 15 in each after its first use, and then changes only the addresses, the source shift and the depth. This looks like "keep the other settings", which would save the chip some reading. We changed a copy of Mindset_Rust to work like that for width, height, way of combining and both masks: the text of MS-DOS looked exactly the same on BIOS 1.07 and 2.10. So the idea fits, but it is not proven. No emulator here does anything with the bit.

**Starting the graphics chip.** [Mindset's own drawings](schematics.md#ports) say three things that no manual mentions, and this line tests them. Read the four digits from the left:

| Digit | Asks | Answers |
| :---: | :--- | :--- |
| 1 and 2 | Does the processor's `WAIT` instruction wait until a drawing is finished? | `00` = no, `01` = yes, `02` = only with a short pause before it, `0E` = the drawing was over too soon to tell |
| 3 | Do other ports start the chip? | The sum of 1 for port `8302`, 2 for `8304`, 4 for `8308` and 8 for `8310`. `F` = all four |
| 4 | Does *reading* port `8300` start it? | `0` = no, `1` = yes, `F` = the chip did not finish |

Mindset's own BIOS uses `WAIT` around its drawing, so the first answer is almost certain. We also changed a copy of Mindset_Rust to work like the drawing for the ports: it gave `01F1`, so the test can tell.

Nothing is written to unknown display registers, because the program could not put back what was there.

## 7. Undocumented: Processor, Memory and Ports

The [warning of page 6](#6-undocumented-the-graphics-chip) counts here too. In rows with several digits, the first digit belongs to the first thing in the name.

| Measured | How to read it |
| :--- | :--- |
| REP before DIV, IDIV, MUL, IMUL | 0 = the `REP` does nothing. 1 = the result has the other sign: the 8086 is known to do that. 2 = an interrupt, 3 = something else |
| Segment numbers 4 to 7, stored | `MOV AX,`*segment register* has room for eight numbers, but only four registers exist. 0 = the numbers start again (4 is ES, 5 is CS and so on), 1 = nothing happens, 2 = interrupt 6, 3 = something else |
| Segment numbers 4 to 7, loaded | The same in the other direction. Number 5 would be `MOV CS,AX`: the program goes on in another place, and is ready for that |
| LEA, LES, LDS, BOUND with a register | These need a place in memory. 1 = nothing happens, 2 = interrupt 6, 3 = the register is copied, 4 = something else, 5 = interrupt 5 |
| Opcodes C6 /1, C7 /1, 8F /1, F7 /1 | A number inside these should be 0. 1 = nothing happens, 2 = interrupt 6, 3 = works as with 0, 4 = something else |
| Wait after MOV DS, MOV ES, POP ES, MOV SS | An interrupt is waiting when `STI` and then one of these runs. The digit says how many instructions longer it waits. For `SS` the manual promises 1. `F` = the interrupt never came |
| High flags after POPF of 0000, FEFF | The upper 8 bits of the flags after each. The top four have no meaning. `F0` = they are always 1 |
| Undefined flags after DIV, AAM, DAA, SHL by 4 | Two digits when all flags were 0 before, two when all were 1. They are the lower flags as `PUSHF` stores them, with bit 1 for overflow. Some of these flags are defined and must be right. The rest is what we want to know |
| Drawing outside the picture | The chip copies 20 rows of 80 bytes in the screen memory, less the time for one row of 8 bytes, in units of 2/3 µs. It starts after the last line of the picture |
| inside, 40 and 160 bytes in a row | The same from the first line of the picture, in modes 0 and 2. The display reads the memory at the same time, so the chip may have to wait |
| Display register 5: bits that change | Read 5,000 times over several pictures. A 1 is a bit that was sometimes 0 and sometimes 1. Perhaps one tells where the picture is being drawn, or whether an external picture is there |
| interlaced | The same with the interlaced picture. Perhaps one tells which half is being shown |
| Word at A0000, B0000, E0000 | Memory that should be empty. BIOS 2.10 machines have screen memory at the first two |
| Ports 8000 and 8240, 82C0 and 8380 | Two digits for each, the lower byte. No document gives them a use, and [the schematic](memory-and-ports.md#what-the-schematic-says) calls `8000` and `82C0` spare. But BIOS 2.10 reads `82C0` again and again |
| Address lines that port 8322 ignores | The display chip's port is tried with one address line changed. A 1 means that the chip answered there too: bit 2 is address line 2, up to bit 14. `0000` = only at its own address. Lines 5 and 9 are not tried, because other parts are there |

## 8. BIOS Calls

Do the calls of `INT EFh` and `INT EEh` answer as the [BIOS Reference](bios-reference.md) says? No warning is needed: these are the calls that normal programs use. The expected answers come from the machine code of BIOS 1.07 and 2.10. So on a real Mindset with one of these, a failure points at the machine, the test or the emulator that we checked it with. **With another BIOS version**, it may only mean that this version is different.

| Test | What must happen | Source |
| :--- | :--- | :--- |
| What was set comes back | Destination, clip rectangle, letters, collision color, linked lists and both routines: each "Get" call gives what "Set" was told | BIOS |
| Colors after a new mode | Color 0 is black. All others are white on an RGB monitor, until the program sets its own | BIOS |
| Size of the saved state | `EFh/1Ch` gives 72 bytes in `AX` and leaves `CX` alone | BIOS |
| Memory for drawing, chip is idle | `EFh/26h` allows all of the first megabyte. `24h` says that the chip has finished | BIOS |
| Letters in the ROM | The shapes of "A" and of "Ç" | BIOS |
| Points and lines | The color is in `DH`. With `DL` = 1 every two points are a line of their own, with 0 all are joined | BIOS |
| Polygon and ellipses | `DL` colors the dots where x + y is odd, `DH` the others. Nothing outside the shape | BIOS |
| Part of an ellipse | From one point to another **against the clock**. Here three quarters are filled | BIOS |
| Four directions of text | `EFh/21h` writes to the right, left, down and up | BIOS |
| Moving a picture up, down, right | Onto a place that overlaps the old one, with the direction bits that this needs | 4-38 |
| Text with and without attribute | `EEh/00h` keeps the colors that are on the screen, `01h` sets new ones | BIOS |
| Table of the modules | `EEh/20h`: the sound chip's number, 6 slots, and the first slot's port | BIOS |
| Rate of the clock interrupt | `EEh/34h` with 10 makes 25 ms, and `35h` gives the 10 back | BIOS |
| Beeper switch | `EEh/36h` sets it, `37h` reads it | BIOS |
| Screen position | `EEh/03h` sets it, `04h` reads it | BIOS |

| Measured | How to read it |
| :--- | :--- |
| Call 40, the version on BIOS 2 | `0A02` = 2.10. BIOS 1.07 does not know the call and leaves `AX` as it was, `4000` |
| Segment of the second picture | From `EFh/0Eh`. `BBE8` on 1.07, `B000` on 2.10, which has more screen memory |
| Flags of screen mode 2 | From `EFh/01h`. `4001` on 1.07, `4189` on 2.10 |
| Copy with direction 0F: wrong lines | How many of 7 lines are damaged when a picture moves down and right at once. All 7 on 1.07, none on 2.10 |
| Modules in slots 1 and 0, 3 and 2 | The number of each module, two digits. `73` is the RS-232 module, `13` the stereo module, `00` nothing |
| Serial ports and modems | From `EEh/30h`: serial ports in the first two digits, modems in the last two |

---

## Where the Answers Come From

| Letter | Document |
| :--- | :--- |
| A | Intel, *80186/80188 Hardware Reference Manual* (1990), appendix A: differences to the 8086 |
| B | Intel, *AP-186: Introduction to the 80186 Microprocessor* (March 1983), appendix H: new instructions |
| C | The same manual as A, chapters 5 (relocation), 6 (timers), 8 (DMA) and 9 (interrupts) |
| D | Intel's data sheet for the UPI-42 family (8042) |
| E | Intel's data sheet for the 8272 disk controller. The Mindset has the 8272A |
| Guide page | *Mindset Software Developer's Guide* |
| BIOS | Read from the machine code of BIOS 1.07 and 2.10, because no document says it |
| common | The usual definition for every 8086 processor. We did not look these up in a Mindset or 80186 document |
| – | Follows from the rest: data must come back as it was |

Things that the documents do not cover, such as `AAM` with a number other than 10, are not in the tests that can fail. Some are on [page 6](#6-undocumented-the-graphics-chip) and [page 7](#7-undocumented-processor-memory-and-ports).

---

## Results So Far

| | Passed | Failed |
| :--- | :--- | :--- |
| [Mindset_Rust](https://github.com/thePublicer/Mindset_Rust), BIOS 1.07 and 2.10 | 95 | 0 |
| [MiSTer core](https://github.com/thePublicer/Mindset_MiSTer) in its simulator, BIOS 1.07 and 2.10 | 95 | 0 |
| MAME 0.289, BIOS 1.07 | 80 | 15 |
| Real Mindset | – | – |

Mindset_Rust failed four tests at first. They were repaired in [e8f3303](https://github.com/thePublicer/Mindset_Rust/commit/e8f3303fb29f2363dfd8b1d6d5fbc2fcf14fdcb2). Older versions still fail those four.

The MiSTer core failed five tests at first, in its version `de1e647`. The next version, `fa71fcc`, had already repaired "Collisions" and "Interrupt after drawing". We repaired the other three in [82563c8](https://github.com/thePublicer/Mindset_MiSTer/commit/82563c8401e383228f0d69372d9aa1ba45df3ad9), so expect three failures on `fa71fcc` itself. We ran only pages 1 and 3 on it.

All the failures were on pages 1 to 3 of the test, and in MAME one more on page 4 and one on page 8. All three pass the whole of page 5. This is less of a surprise than it sounds: they run the original programs of the sound chip, system controller and keyboard, so most of what page 5 asks is answered by Mindset's own code.

For "Directions" both repairs are our own guess at how the chip works.

**Two faults in the test itself.** Copies from before 29 December 2026 sometimes gave a `FAIL` that is none. Both came from an interrupt at just the wrong moment, and could happen on a real Mindset too:

| False alarm | How often in Mindset_Rust | Why |
| :--- | :--- | :--- |
| String instructions, `FAIL 10  found 0002` | 3 of 60 runs | The interrupt came right after the last byte of a copy, so it returned to the next instruction |
| Count above the maximum, `FAIL 1  found 0020` | 2 of 75 runs | In text mode, the BIOS's flyback interrupt can take 11 ms. Meanwhile the timer reached its maximum |

From version 5 on, the test disk has neither. Page 8 is new in version 6. The [Result Reader](https://thepublicer.github.io/mindset_computer_doc/tools/results.html) knows both.

| Failed test | Mindset_Rust before the repair | MiSTer core `de1e647` | What happened |
| :--- | :--- | :--- | :--- |
| Words at the end of a segment | FAIL 1 | pass | The second byte went to the start of the segment |
| Coprocessor instructions | FAIL 2 | FAIL 2 | Nothing happened. In Mindset_Rust the reason was that it looked at bit 14 and not at bit 15 |
| DMA interrupt | FAIL 4 | FAIL 4 | It came without the "stop at 0" bit |
| Directions | FAIL 3 | FAIL 3 | A copy to the right onto itself destroyed the source. The chip's bit for "from right to left" was ignored |
| Collisions | pass | FAIL 1 | Never reported |
| Interrupt after drawing | pass | FAIL 1 | Never called |

Measured values that differ. Those of the MiSTer core are from before its version `723a68e`, which changed the [speed of the processor](processor-speed.md#the-emulators-disagree):

| Value | Mindset_Rust | MiSTer core | MAME 0.289 |
| :--- | ---: | ---: | ---: |
| Unknown opcode returns to + | 0 | 1 | 1 * |
| Bytes fetched in advance | 0 | 10 | 0 * |
| Clocks for 100 `NOP`s | 296–320 | about 500 | 200 |
| Clocks for 100 words of DMA | 880–900 | about 110 | 16 |
| Box 160 × 100, µs | 8,900–9,500 | 1,534 | 260 |
| Until the call returns, µs | 273 | 1,495 | 230 |
| Line 199 to flyback, in 2/3 µs | 2,052 | 2,287–2,297 | 4,193 |
| Sound chip takes 10 bytes, µs | 200–221 | 213 | 336 |
| First repeat of a key, ms | 502–512 | 512–514 | 512 |
| Ten more repeats, ms | 512 | 504–506 | 520 |
| Ten turns of the disk, ms | 1,997–2,001 | 15–17 | 1,999 |
| Seek over 20 tracks, ms | 121–166 | 0 | 119 |

\* From a changed copy of the test, because page 1 crashes in MAME ([see below](#mame-0289)). It used opcode `0Fh`, which MAME does know as unknown.

The disk of the MiSTer core does not turn: every sector is there at once, and the head needs no time to move. A program that relies on the slowness of the drive can behave differently.

The year after 99 is 100 in all of them. The clock counts on, although the guide only allows 0 to 99.

**We do not know which is right.** This is where one evening with a real Mindset would help most. [All open questions](open-questions.md).

Page 6 gives the same in all three, except here:

| Value | Mindset_Rust | MiSTer core | MAME 0.289 |
| :--- | ---: | ---: | ---: |
| Rows of memory, density 0 and 3 | 8888 | 8888 | 8800 |
| Status word after drawing | 0300 | 0300 | 0700 |
| Collision with all but one color | 0110 | 0110 | 1111 * |
| Collision, 8 bits for a dot | 0110 | 0110 | 0111 * |
| Right to left, also in fast mode | 0340 | 0340 | 0045 |
| Waits for width 0, height 0 | 0202 | 0000 | 0000 |
| Start: WAIT, other ports, reading 8300 | 0100 | 0E00 † | 0E00 † |

\* MAME reports a collision after every drawing.

† The first look of the program already finds the drawing finished, so these two cannot be tested for `WAIT`. MAME draws in no time, and the MiSTer core stops the processor while it draws.

Page 7, where the three differ:

| Value | Mindset_Rust | MiSTer core | MAME 0.289 |
| :--- | ---: | ---: | ---: |
| Segment numbers 4 to 7, loaded | 0000 | 0000 | 2222 |
| LEA, LES, LDS, BOUND with a register | 2222 | 1112 | 4335 |
| Opcodes C6 /1, C7 /1, 8F /1, F7 /1 | 3333 | 1113 | 3333 |
| Wait after MOV DS, MOV ES, POP ES, MOV SS | 0001 | 1111 | 0001 |
| Undefined flags after DIV | 00D7 | 00D7 | 0097 |
| Undefined flags after DAA | 0093 | 00D7 | 0093 |
| Undefined flags after SHL by 4 | 0414 | 0416 | 0416 |
| Drawing outside the picture, 2/3 µs | 2,798–2,870 | 378 | 0 |
| inside, 40 bytes in a row | 2,719–2,729 | 378–379 | 0 |
| inside, 160 bytes in a row | 3,004–3,031 | 378–379 | 0 |
| Words at A0000 and B0000, BIOS 1.07 | FFFF | FFFF | 0000 |
| Word at E0000 | FFFF | FFFF | 0000 |

In the other lines all three gave the same. No bit of display register 5 changed, all the unknown ports gave 0, and port `8322` answered only at its own address. That is what their authors wrote, and says nothing about a real Mindset.

The measured values of page 8 are the same in all three, apart from the modules that are plugged in.

The emulators share much of their knowledge, so agreement between them proves little.

### MAME 0.289

This is MAME as it comes, without any change. It has no cartridge slots for the Mindset and no BIOS 2.10, so the test ran from an MS-DOS disk on BIOS 1.07. The same 14 tests on pages 1 to 5 failed in every run, and one on page 8. The reasons come from reading MAME's source code.

| Failed test | Result | Why |
| :--- | :--- | :--- |
| Opcodes that do not exist | FAIL 2 | `63h` to `67h` and `F1h` do what they do on an 8086: `63h` to `67h` are jumps, `F1h` is `LOCK`. The 80186 calls interrupt 6 |
| Division errors | FAIL 1 | A result of −32768 calls interrupt 0, as on the 8086 |
| ENTER and LEAVE | FAIL 7 | With 2 or more levels, the space for variables is taken before the pointers are stored, not after |
| Maximum count | FAIL 1 | The program can see the maximum itself |
| Poll registers | FAIL 3 | The poll register clears its top bit before the program gets the value |
| DMA interrupt | FAIL 4 | It comes without the "stop at 0" bit |
| Every position to every other | FAIL 1 | The shift register, see below |
| Transparent dots | FAIL 7 | The same. Only the part with 4 bits for each dot needs such a shift |
| Linked lists, no size | FAIL 1 | The same |
| On the screen | FAIL 1 | The same |
| Directions | FAIL 3 | Right to left is not implemented. MAME's source says so |
| Moving a picture up, down, right | FAIL 3 | The same |
| Collisions | FAIL 1 | Not implemented. MAME's source says so |
| Interrupt after drawing | FAIL 1 | Not implemented. MAME's source says so |
| Line of the display interrupt | FAIL 1 | It always comes at the last line, whatever line the program asks for. MAME's source says so |

**The shift register.** MAME moves the picture through a variable of 32 bits. If the shift goes to the left and the picture is wider than one word, it needs up to 47, and the highest bits are lost. We calculated all 256 pairs of source and destination positions with MAME's formula: 105 give a wrong picture. They are exactly those where the destination shift is larger than the source shift and smaller than 15.

**Page 1 crashes.** All 16 tests give a result, but the machine stops during the measured values. The reason is `63h` again: the test jumps to a wrong place. With `0Fh` there instead, the page runs to its end. For the same reason, do not press `A` in MAME. Press `2`, `3`, `4`, `5` and `8`, and `1` last.

To repeat it:

1. Put `accuracy.com` on a copy of a Mindset MS-DOS disk: `tools/makedisk.py add dos.imd accuracy.com -o test.img`
2. Start `mame mindset -flop1 test.img`. You need the ROMs of [BIOS 1.07](resources-and-preservation.md).
3. The setup screen appears if MAME has no saved settings. Leave it with `Alt` and the Mindset's `Reset` key. MAME's input menu shows which key on your keyboard that is.
4. Type `accuracy`.

---

## Send in Your Results

**With a real Mindset, the easiest way is the [test disk](real-mindset-testing.md).** It runs this test and others, and writes every screen to a file. The [Result Reader](https://thepublicer.github.io/mindset_computer_doc/tools/results.html) then compares it with the emulators.

1. Press `A` and wait for the summary.
2. Take a photo of the screen, or copy the six lines.
3. If you like, run pages 6 and 7 afterwards, one at a time, and take a photo of each. Read [the warning](#6-undocumented-the-graphics-chip) first.
4. Open an [issue](https://github.com/thePublicer/mindset_computer_doc/issues) with the lines, the BIOS version, the memory size and the modules in the machine.

Please run it twice. Values that change between runs are interesting too.

### Is it safe?

It writes to no disk. Page 8 changes two saved settings, the position of the picture and the beeper switch, and puts them back within a few milliseconds.

**Page 5 sets the clock.** It keeps the date, time and alarm, tries others, and puts them back with the seconds that have passed. If you switch off or restart in the middle of the page, the clock stays wrong. Set it again in the System Configuration screen. To be safe, the clock tests do not start in the last minute before midnight.

DMA channel 0 and timer 2 keep the memory alive on a Mindset. The program only reads them, waits for a quiet moment before each test, and keeps interrupts off for less than the 500 µs that the Developer's Guide allows.

Pages 6 and 7 hold back all other interrupts while the graphics chip draws. That takes microseconds, or one to two seconds if the chip does not finish.

Run it from a cartridge or from plain MS-DOS, without programs that stay in memory. If the machine stops in the middle of a test, switch it off and on, and tell us the name of the last test on the screen.

---

## What Has Been Tested

| How | What |
| :--- | :--- |
| **In Mindset_Rust** | All five pages, on BIOS 1.07 and 2.10, from both cartridge slots. Pages 1 to 4 from MS-DOS in an earlier version, page 5 from MS-DOS on both. Someone holding the space bar was simulated |
| **At random moments** | 190 runs of pages 1 to 4 and 40 of page 5 in Mindset_Rust 0.1.4, each page started at another moment, on BIOS 1.07 and 2.10. Every one passed. This was done with the version of test disk 5, and it found the [second false alarm](#results-so-far). The space bar and the two values that need it were left out |
| **Repeated** | 38 single pages of the first four, started at different moments, on both BIOS versions in a corrected copy of Mindset_Rust (see below). Every one passed |
| **In the simulator of the MiSTer core** | All five pages, on BIOS 1.07 and 2.10, with the three repairs. Page 5 ran just before two of its measured values were corrected. We measured those two again alone. Not on a real MiSTer |
| **With 32 KB of memory** | All five pages, in the same corrected copy |
| **After the repair** | We first repaired the four faults in a copy of Mindset_Rust, then in Mindset_Rust itself. The 64 tests of that time passed in both, on BIOS 1.07 and 2.10 |
| **In emulators broken on purpose** | 51 faults on pages 1 to 4, one at a time. 46 gave a `FAIL`, nearly always in the test meant for it. Two stopped the machine during that test: interrupts that leave the single-step flag on, and an unknown opcode that is ignored. Three went unnoticed: `AAM` with a number other than 10, the order of two timer interrupts at once, and the "all but this color" mode of collisions |
| **The same for page 5** | 26 faults: in the emulator's disk controller, sound chip and clock, in the program of the system controller, and at the space bar. 22 gave a `FAIL`, nearly always in the test meant for it. Two stopped the machine during the test: a disk controller without interrupts, and an alarm signal without its reason. A controller that does not stop after the last byte gave `not run`, because the BIOS could not read the disk either. A wrong byte in every sector went unnoticed, because the BIOS read the same wrong byte. The clock was right again after the page, checked against the time that had passed |
| **Page 6** | In Mindset_Rust 0.1.3 on BIOS 1.07 and 2.10, in the simulator of the MiSTer core on both, and in MAME 0.289 on 1.07. The first version stopped MAME: there, width 0 means 65,536 words, and the drawing ran over the program. That is why the write mask now protects the memory |
| **Page 6 in changed emulators** | 17 changes to a copy of Mindset_Rust, one at a time, such as a chip that never finishes or one that keeps its settings with bit 15. All showed up in the line meant for them |
| **Page 7** | In Mindset_Rust on BIOS 1.07 and 2.10, also from the test disk, in the simulator of the MiSTer core on both, and in MAME 0.289 on 1.07. In the last two, a copy of the program that starts the page without a key |
| **Page 7 in changed emulators** | 13 changes to a copy of Mindset_Rust, one at a time, such as a `REP` that changes the sign, or a display port that answers at more addresses. All showed up in the line meant for them |
| **Page 8** | In Mindset_Rust on BIOS 1.07 and 2.10: from a cartridge, from the test disk, and 60 times started at random moments. Every run gave the same. Also once each in the simulator of the MiSTer core on both, and in MAME 0.289 on 1.07 |
| **Page 8 with mistakes built in** | 21 changes to a copy of the page, one at a time, such as a call left out or a wrong expected value. Each gave a `FAIL` in the test meant for it, and in no other |
| **In MAME 0.289** | Pages 1 to 4 four times, page 5 three times, on BIOS 1.07 from an MS-DOS disk. Page 1 crashes after its tests |
| **Not tested** | A real Mindset |

## See Also

- [Emulator Guide](emulator-guide.md)
- [Hardware Architecture](hardware-architecture.md)
- [Graphics Subsystem (VDP & GCP)](graphics-vdp-gcp.md)
- [Graphics Speed Guide](graphics-speed.md)
- [Testing on a Real Mindset](real-mindset-testing.md)
