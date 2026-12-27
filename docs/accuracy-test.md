# Accuracy Test

[← Back to README](../README.md)

Does an emulator, or a copy of the machine in an FPGA, behave **exactly** like a Mindset? `accuracy` checks 64 things that the manuals promise, and measures 18 things that no manual says. The idea comes from [AccuracyCoin](https://github.com/100thCoin/AccuracyCoin), a test like this for the NES.

> **Nobody has run it on a real Mindset yet.** The expected answers come from the manuals. If a real Mindset fails a test, the test or the manual is wrong, and we would like to know. [Send us your results](#send-in-your-results).

This is not a search for broken chips. For that, use the [hardware tester](../tools/README.md#hardware-tester).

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
| `A` | All four pages, then the summary |
| `S` | The summary: all results in four short lines |
| `Esc` | End |

On pages 3 and 4 the screen flickers and shows test pictures. The results come afterwards.

### Two kinds of test

| It says | Meaning |
| :--- | :--- |
| `pass` | Every check in this test gave the documented answer |
| `FAIL 3  found 7EFD not 40FD` | The third check was wrong. The test stops at the first wrong check |
| `0140 = 320` | A **measured** value, in hexadecimal and decimal. There is no right or wrong: no document gives the answer, or two documents disagree |

To see what check 3 was, find the test in [`accuracy.asm`](../tools/examples/accuracy.asm) and count the lines with `is` and `near_to`. Many have the number as a comment.

### The summary

```
1 ....1....2...... 0002 0000 FFFE 0000 0000 0000
2 ..................4. 0140 0374
3 .....3........... 0000 F00F 000F 2450 0112
4 ........... 61C0 61C1 0804 4A1C 0080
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

---

## Where the Answers Come From

| Letter | Document |
| :--- | :--- |
| A | Intel, *80186/80188 Hardware Reference Manual* (1990), appendix A: differences to the 8086 |
| B | Intel, *AP-186: Introduction to the 80186 Microprocessor* (March 1983), appendix H: new instructions |
| C | The same manual as A, chapters 5 (relocation), 6 (timers), 8 (DMA) and 9 (interrupts) |
| Guide page | *Mindset Software Developer's Guide* |
| BIOS | Read from the machine code of BIOS 1.07 and 2.10, because no document says it |
| common | The usual definition for every 8086 processor. We did not look these up in a Mindset or 80186 document |
| – | Follows from the rest: data must come back as it was |

Some things are left out because the documents do not cover them, for example `AAM` with a number other than 10, or a value other than 0 in `AL` for the collision pattern.

---

## Results So Far

| | Passed | Failed |
| :--- | :--- | :--- |
| [Mindset_Rust](https://github.com/thePublicer/Mindset_Rust), BIOS 1.07 and 2.10 | 64 | 0 |
| [MiSTer core](https://github.com/thePublicer/Mindset_MiSTer) in its simulator, BIOS 1.07 and 2.10 | 64 | 0 |
| Real Mindset | – | – |

Mindset_Rust failed four tests at first. They were repaired in [e8f3303](https://github.com/thePublicer/Mindset_Rust/commit/e8f3303fb29f2363dfd8b1d6d5fbc2fcf14fdcb2). Older versions still give 60 passed and 4 failed.
The MiSTer core failed five tests at first, in its version `de1e647`. The next version, `fa71fcc`, had already repaired "Collisions" and "Interrupt after drawing". We repaired the other three in [82563c8](https://github.com/thePublicer/Mindset_MiSTer/commit/82563c8401e383228f0d69372d9aa1ba45df3ad9), so expect three failures on `fa71fcc` itself. We ran only pages 1 and 3 on it.

For "Directions" both repairs are our own guess at how the chip works.

| Failed test | Mindset_Rust before the repair | MiSTer core `de1e647` | What happened |
| :--- | :--- | :--- | :--- |
| Words at the end of a segment | FAIL 1 | pass | The second byte went to the start of the segment |
| Coprocessor instructions | FAIL 2 | FAIL 2 | Nothing happened. In Mindset_Rust the reason was that it looked at bit 14 and not at bit 15 |
| DMA interrupt | FAIL 4 | FAIL 4 | It came without the "stop at 0" bit |
| Directions | FAIL 3 | FAIL 3 | A copy to the right onto itself destroyed the source. The chip's bit for "from right to left" was ignored |
| Collisions | pass | FAIL 1 | Never reported |
| Interrupt after drawing | pass | FAIL 1 | Never called |

Measured values that differ:

| Value | Mindset_Rust | MiSTer core |
| :--- | ---: | ---: |
| Unknown opcode returns to + | 0 | 1 |
| Bytes fetched in advance | 0 | 10 |
| Clocks for 100 `NOP`s | 296–320 | about 500 |
| Clocks for 100 words of DMA | 880–900 | about 110 |
| Box 160 × 100, µs | 8,900–9,500 | 1,534 |
| Until the call returns, µs | 273 | 1,495 |
| Line 199 to flyback, in 2/3 µs | 2,052 | 2,287–2,297 |

**We do not know which is right.** This is where one evening with a real Mindset would help most.

---

## Send in Your Results

1. Press `A` and wait for the summary.
2. Take a photo of the screen, or copy the four lines.
3. Open an [issue](https://github.com/thePublicer/mindset_computer_doc/issues) with the lines, the BIOS version, the memory size and the modules in the machine.

Please run it twice. Values that change between runs are interesting too.

### Is it safe?

It writes to no disk and changes no saved setting. DMA channel 0 and timer 2 keep the memory alive on a Mindset. The program only reads them, waits for a quiet moment before each test, and keeps interrupts off for less than the 500 µs that the Developer's Guide allows.

Run it from a cartridge or from plain MS-DOS, without programs that stay in memory. If the machine stops in the middle of a test, switch it off and on, and tell us the name of the last test on the screen.

---

## What Has Been Tested

| How | What |
| :--- | :--- |
| **In Mindset_Rust** | All four pages, on BIOS 1.07 and 2.10, from both cartridge slots and from MS-DOS |
| **Repeated** | 38 single pages, started at different moments, on both BIOS versions in a corrected copy of Mindset_Rust (see below). Every one passed |
| **In the simulator of the MiSTer core** | All four pages, on BIOS 1.07 and 2.10, with the three repairs. Not on a real MiSTer |
| **With 32 KB of memory** | All four pages, in the same corrected copy |
| **After the repair** | We first repaired the four faults in a copy of Mindset_Rust, then in Mindset_Rust itself. All 64 tests passed in both, on BIOS 1.07 and 2.10 |
| **In emulators broken on purpose** | 51 faults, one at a time, in all four areas. 46 gave a `FAIL`, nearly always in the test meant for it. Two stopped the machine during that test: interrupts that leave the single-step flag on, and an unknown opcode that is ignored. Three went unnoticed: `AAM` with a number other than 10, the order of two timer interrupts at once, and the "all but this color" mode of collisions |
| **Not tested** | A real Mindset, and MAME |

## See Also

- [Hardware Architecture](hardware-architecture.md)
- [Graphics Subsystem (VDP & GCP)](graphics-vdp-gcp.md)
- [Graphics Speed Guide](graphics-speed.md)
- [Testing on a Real Mindset](real-mindset-testing.md)
