# Processor Speed Guide

[← Back to README](../README.md)

How fast is the Mindset's 80186? This page has measured times for single instructions, for moving memory and for four small programs, and says what they mean for your own code. For drawing, see the [Graphics Speed Guide](graphics-speed.md).

> **These numbers come from the emulator [Mindset_Rust](https://github.com/thePublicer/Mindset_Rust), not from a real Mindset.** It works with the clocks from Intel's data sheet, so it is no surprise that many numbers agree with it. The other effects on this page, such as the wait for the next instruction, are the emulator's model. [Measure your own Mindset](#measure-it-yourself) if you have one.

---

## The Short Version

The processor runs at 6 MHz: 6 million clocks a second, and about **100,000 clocks for one picture** at 60 Hz.

1. **Short instructions are held up by memory.** Two bytes of program take 4 clocks to fetch, so `MOV` between registers takes 4 clocks and not 2.
2. **Jumps are expensive.** A jump that is taken costs 13 to 16 clocks, and one that is not taken costs 4. Let the usual case fall through.
3. **Words belong at even addresses.** At odd ones, a load costs 6 clocks more, and `REP MOVSW` takes twice as long.
4. **Multiplying is fine, dividing too.** 35 and 38 clocks are not much more than two jumps.
5. **For moving memory, use `REP MOVSW`.** It copies about 1,300 KB a second.

---

## Single Instructions

Clocks for one instruction, on BIOS 1.07. BIOS 2.10 gives the same within 0.1.

| Instruction | Measured | Intel says |
| :--- | ---: | ---: |
| `NOP` | 3.1 | 3 |
| `MOV` register, register | 4.4 | 2 |
| `MOV` register, constant | 6.6 | 4 |
| `MOV` register, memory | 9.3 | 9 |
| – word at an odd address | 15.4 | 13 |
| `MOV` memory, register | 12.0 | 12 |
| `ADD` register, register | 4.4 | 3 |
| `ADD` register, memory | 10.2 | 10 |
| `INC` memory | 15.2 | 15 |
| `SHL` register, 1 | 4.4 | 2 |
| `SHL` register, 8 | 13.0 | 13 |
| `MUL` word | 35.0 | 35–37 |
| `IMUL` word | 34.0 | 34–37 |
| `DIV` word | 38.0 | 38 |
| `IDIV` word | 53.0 | 53–61 |
| `PUSH` and `POP` | 20.4 | 20 |
| `CALL` and `RET`, near | 33.9 | 31 |
| `INT` and `IRET` | 75.0 | 75 |
| `JMP`, near | 14.0 | 14 |
| `JNC` that jumps | 13.0 | 13 |
| `JC` that does not jump | 4.4 | 4 |
| `LOOP` that jumps | 16.0 | 16 |

Intel's numbers are from its data sheet *80186/80188 High-Integration 16-Bit Microprocessors* (order number 272430-002, November 1994). They are the shortest times: the instruction is already fetched, and words are at even addresses. For the odd address we added the 4 clocks of a second memory access.

### Why some take longer

- **Fetching.** The processor reads its program ahead, two bytes in 4 clocks, while an instruction is busy with other things. A row of short instructions uses up what was read ahead. Then each has to wait for its own bytes: 4 clocks for two bytes, 6 for three. After a multiplication there is plenty again.
- **Memory refresh.** Every 92 clocks, timer 2 starts a DMA transfer that keeps the memory chips from forgetting. It takes 8 clocks, about 9% of the time that memory has. That is the last `.4` in `4.4`. Instructions that work inside the processor, such as `MUL`, do not notice.

---

## Moving Memory

Clocks for each word with a `REP` instruction, and how much that is in a second:

| Instruction | Measured | Intel says | KB in a second |
| :--- | ---: | ---: | ---: |
| `REP MOVSW`: copy | 8.8 | 8 | 1,330 |
| – both at odd addresses | 17.5 | 16 | 670 |
| `REP STOSW`: fill | 9.3 | 9 | 1,260 |
| `REP LODSW`: read | 11.1 | 11 | 1,060 |
| – from the BIOS ROM | 11.1 | 11 | 1,060 |
| `REPNE SCASW`: search | 15.0 | 15 | 780 |
| `REPE CMPSW`: compare | 22.0 | 22 | 530 |
| `REP MOVSW` to the screen | 9.2 | 8 | 1,270 |
| – from the screen | 8.8 | 8 | 1,330 |
| – inside the screen | 8.9 | 8 | 1,320 |
| `REP STOSW` to the screen | 9.9 | 9 | 1,180 |

**The four lines about the screen change from run to run**, between 8.8 and 9.9 clocks for copying. They depend on which part of the picture is being shown at that moment, because the display chip reads the same memory. They were measured in mode 2, 320 × 200 in 16 colors.

A full screen in mode 2 has 32,000 bytes, which is 16,000 words. Copying it takes about 150,000 clocks: one and a half pictures.

---

## Small Programs

Single instructions do not tell how fast a program is. These four do some real work:

| Program | Milliseconds | What it does most |
| :--- | ---: | :--- |
| Sieve, 1899 primes | 233 | Bytes in memory and jumps. It is the sieve from *BYTE* magazine, one round |
| Sort 256 numbers | 163 | Loading, comparing and storing words |
| CRC of 4096 bytes | 209 | Shifts and jumps, no memory |
| 100 decimals of e | 173 | A multiplication and a division for each step |

BIOS 2.10 takes up to 0.4% longer. Each program checks its answer. `0.0` means that it was wrong.

**How much faster than an IBM PC is that?** We do not know. The program cannot run on a PC, because it uses the timers inside the 80186, and we found no table for the PC's 8088 that we trust. Norton's `SI` says [5.1 times](pc-compatibility.md#processor-and-memory), but it measures mostly multiplication and division.

---

## The Emulators Disagree

| | Intel says | Mindset_Rust | MiSTer core | MAME 0.289 |
| :--- | ---: | ---: | ---: | ---: |
| `NOP` | 3 | 3.1 | 5.0 | 2.0 |
| `MOV` register, register | 2 | 4.4 | 5.0 | 2.0 |
| Load from an odd address | 13 | 15.4 | 13.0 | 9.0 |
| `MUL` word | 35–37 | 35.0 | 35.0 | 35.0 |
| `DIV` word | 38 | 38.0 | 38.0 | 38.0 |
| `INT` and `IRET` | 75 | 75.0 | 75.0 | 38.0 |
| `REP MOVSW`, each word | 8 | 8.8 | 8.0 | 16.0 |
| – odd addresses | 16 | 17.5 | 16.0 | 16.0 |
| Sieve, ms | – | 233 | 190 | 178 |
| Sort, ms | – | 163 | 159 | 140 |
| CRC, ms | – | 209 | 199 | 175 |
| Decimals of e, ms | – | 173 | 173 | 158 |

- **MAME** takes Intel's clocks for most instructions, but nothing for fetching them or for memory refresh. So its programs run faster. Its `REP` instructions are too slow.
- **The MiSTer core** gives almost every short instruction 5 clocks. That is too many for `NOP` and `MOV`, but it leaves out fetching and memory refresh. Multiplication, division, `INT` and `REP` take Intel's clocks since version [723a68e](https://github.com/thePublicer/Mindset_MiSTer/commit/723a68ef4f06279c12738dcd8b357aa7f9977c05). Before that they were much too fast: `MUL` took 5 clocks, and `REP MOVSW` 2.6 for each word.

So the numbers of a real Mindset are worth a lot. They would show which emulator is closest.

---

## Tips for Faster Code

- **Turn loops around.** With the test at the end, a loop has one jump for each round. With a test at the top and a jump at the end, it has two.
- **`LOOP` is good.** 16 clocks for counting and jumping are no more than `DEC` and `JNZ` take, and it is shorter.
- **Shift by a constant in one go.** From two places on, `SHL AX,2` (7 clocks) beats two times `SHL AX,1` (about 9). The 80186 can do it, an 8088 cannot.
- **Keep the numbers of an inner loop in registers.** `ADD` with memory takes 10 clocks, with a register 3 to 4.
- **`ALIGN 2` for data** that you read as words, and for buffers that you copy.
- **Copying a sprite?** For small ones at even places, `REP MOVSW` is [faster than the graphics chip](graphics-speed.md#what-each-call-costs), because the BIOS call costs time before it starts.
- **Measure first.** The [profiler](../tools/guides/programming.md#profiler) shows where your program spends its time. The rest is not worth the trouble.

---

## Measure It Yourself

```bash
tools/cpuspeed.py cpuspeed.com        # start it from MS-DOS
tools/cpuspeed.py cpuspeed.bin        # or from a cartridge
```

It takes about two seconds and shows the first table. Any key shows the other one, and `Esc` ends it.

It is also on the [test disk](help-us-test.md) from version 7 on, where choice `1` runs it by itself. The [Result Reader](https://thepublicer.github.io/mindset_computer_doc/tools/results.html) then compares your Mindset with the numbers here.

**Do not start it on a PC.** It waits for timers that only the 80186 has.

---

## How It Was Measured

- Each instruction stands 100 times in a row and is called ten times, with interrupts off. Timer 1 counts once every 4 clocks. The time for an empty call is taken off.
- For memory, one `REP` instruction handles 1000 words. The few clocks for starting it are included.
- The small programs run with interrupts on, as any program does. Timer 0 measures them.
- `cpuspeed` was run in Mindset_Rust from a cartridge and from the test disk on BIOS 1.07 and 2.10, in MAME from MS-DOS on 1.07, and in the simulator of the MiSTer core (version `723a68e`) from a cartridge on 1.07. It was not run on a real MiSTer. It has **not** been run on a real Mindset.
- The source is [`examples/cpuspeed.asm`](../tools/examples/cpuspeed.asm).

---

## See Also

- [Graphics Speed Guide](graphics-speed.md)
- [Accuracy Test](accuracy-test.md)
- [Hardware Architecture](hardware-architecture.md)
- [Programming Guide](programming-guide.md)
- [Developer Workflow](developer-workflow.md)
