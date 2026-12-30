[← Back to README](../README.md)

# Module Maker's Guide

How to build your own plug-in module for the slots in the back of a Mindset: the connector, the ID, the ports and interrupts, and a small example with eight lights and eight buttons.

You should be able to read a circuit diagram and to solder.

> **Nobody has built this example yet.** Its logic was only tried in an emulator. The connector comes from Mindset's own drawings, but measure it on your machine before you plug anything in. A wrong connection can destroy a computer that is hard to replace.

---

## The Slots

| Slot | First port | Where |
| :---: | :---: | :--- |
| 0 | `8080h` | Main unit |
| 1 | `80C0h` | Main unit |
| 2 | `8100h` | Main unit |
| 3 | `8140h` | Expansion unit |
| 4 | `8180h` | Expansion unit |
| 5 | `81C0h` | Expansion unit |

- All slots have the same signals. Only `MODSEL` is separate for each. A module works in any slot if its program looks up the port.
- Each slot has 64 port addresses, of which the 32 **even** ones can be used. The bus of a module is 8 bits wide, and there is no `A0`.
- A double-width module covers two openings. The Service Manual allows it only in ports 1 and 2. We do not know which slot numbers those are.
- **Not possible in these slots:** adding memory (there are no memory signals), or a ROM that starts by itself. Use a [cartridge](cartridge-guide.md) for that.

---

## The Connector

The board has an edge with 36 gold contacts, 18 on each side, 0.1 inch (2.54 mm) apart. Odd numbers are on the side with the parts. Seen from that side with the contacts pointing down, pin 1 is on the left and 35 on the right. Pin 2 is behind pin 1.

A `−` after a name means active when low. "Out" is from the computer to the module.

| Pin | Signal | Direction | Meaning |
| :---: | :--- | :---: | :--- |
| 1, 2 | GND | | |
| 3, 4 | +5 V | Power | |
| 5 | +12 V | Power | |
| 6 | −12 V | Power | |
| **7** | **Trickle charge** | **Power** | **About +5 V, also while the computer is switched off. Never connect it to ground** |
| 8 | LONG RESET− | Out | Low while the computer resets. Mindset's own modules use this one |
| 9–16 | D0–D7 | Both | Data |
| 17–21 | A1–A5 | Out | Address: which of the 32 ports |
| 22 | READ− | Out | |
| 23 | WRITE− | Out | |
| 24 | MODSEL− | Out | Low when the computer uses this slot |
| 25 | RESET | Out | High while the computer resets, [by the drawing of the main board](schematics.md#the-module-connector). Not measured, so better use pin 8 |
| 26 | CLOCK 0 | Out | Timer 0: a short low pulse 18.2 times a second, unless a program changes the timer |
| 27 | CLOCK 1 | Out | Timer 1: 1.5 MHz, see below |
| 28 | MODRDY | In | Pull low to make the computer wait |
| 29 | MODIRQ− | In | Pull low to interrupt |
| 30 | MODID− | Out | Low when the computer asks for the ID |
| 31 | WAKE-UP− | In | Pull low to switch the computer on |
| 32 | AUDIO IN | ? | Probably connected to nothing on the main board |
| 33 | AUDIO OUT | ? | The same |
| 34 | SYSCLK | Out | The processor's clock, 6 MHz. The hard disk module times its signals with it |
| 35, 36 | GND | | |

Three things to know:

- **Pin 7 is not the wake-up pin.** The *Software Developers Guide* says that a module wakes the computer with a low level on pin 7. Mindset's drawings of the backplane and of the hard disk module show the trickle charge there, and `WAKE-UP−` on pin 31. Following the book would short a power supply.
- **CLOCK 1:** the RS-232 drawing says 1.8432 MHz. But the BIOS divides it by 10 for 9600 baud and by 312 for 300, which only fits 1.5 MHz.
- **MODRDY, MODIRQ− and WAKE-UP− are shared by all slots.** Only ever pull them low, and let go of them otherwise. Never drive them high. Use an open-collector output, or a 74HCT125 with its input at ground.

### Power

There is no published limit for one slot. This is what Mindset's modules used, from the Service Manual:

| Module | +5 V | +12 V | −12 V | Trickle |
| :--- | ---: | ---: | ---: | ---: |
| Printer | 110 mA | | | |
| RS-232-C | 120 mA | 10 mA | 10 mA | |
| Stereo Sound | 120 mA | 10 mA | 10 mA | |
| 300-baud modem | 200 mA | 15 mA | 50 mA | |
| 1200-baud modem | 450 mA | 30 mA | 10 mA | 30 mA |

Staying below 120 mA is sensible. Lights, relays, motors and radio boards should have their own supply. The bus is 5 V: a modern 3.3 V chip needs level shifters.

### Size

| Part | Size | From |
| :--- | :--- | :--- |
| Case, single width | 4.1 × 3.1 × 1.1 inch (104 × 79 × 28 mm) | Service Manual |
| Case, double width | 8.2 inch (208 mm) wide | Service Manual |
| Board | About 94 × 68 mm | Measured on a photo of the RS-232 board |
| Contact edge | About 48 mm wide and 7 mm long, in the middle | The same photo |

The photo is good to about 1 mm. That is enough to plan a board, not to order one: **measure a real module or slot first**, also the thickness and the cutouts for the case. The drawing `Mindset_PCB_Dimensions` at Bitsavers shows a [*cartridge*](cartridge-guide.md), which is a different board.

---

## Being Recognized: the Module ID

At power-on the BIOS pulls `MODID−` low and visits all six slots. For each slot it does this four times:

```asm
        mov     al,0FFh
        out     dx,al           ; first writes FFh to the first port of the slot
        in      al,dx           ; then reads the ID from there
```

So a module must:

1. **Answer with its ID** when `MODSEL−`, `READ−` and `MODID−` are all low, at the first port at least.
2. **Not answer with anything else** while `MODID−` is low.
3. **Survive the write.** Every module gets `FFh` on its first port several times. Ignore writes while `MODID−` is low, or make sure that they do no harm.

An empty slot reads `FFh`. Mindset's own modules only pull down the bits that are 0 and leave the rest alone, which saves parts. It is safer to drive all eight bits.

### Which number?

**Bit 7 is not part of the ID.** It is 1 normally, and 0 while the module interrupts. Programs must ignore it (`and al,7Fh`).

| Bits 0–6 | Taken by | What the BIOS does |
| :---: | :--- | :--- |
| `13h` | Stereo Sound | Remembers its port |
| `3Fh` | 1200-baud modem | Reports it in `INT EEh`, function `30h` |
| `5Fh` | 300-baud modem | The same, and makes it a `COM` port |
| `6Fh` | Hard disk | 2.10 starts from it. On 1.07, the hard disk cartridge does |
| `70h` | Printer | Makes it an `LPT` port |
| `73h` | RS-232-C | Makes it a `COM` port |
| `7Fh` | Empty slot | |

- **For something new, pick any other number.** The BIOS only stores it. There is no list of all modules ever made: at least the video modules had numbers that we do not know. This guide uses `2Ah`.
- **For a serial port, use `73h`.** If the chip is compatible with the 8250 and connected in the same way, the BIOS and DOS use it as `COM1` without any new software. It needs `CLOCK 1`, or else 1.5 MHz of its own.

### Finding it in a program

`INT EEh`, function `20h` returns the number of slots in `CX`, the first port in `DX` and the table of IDs at `ES:BX`. The table is made once, at power-on.

```asm
        mov     ah,20h
        int     0EEh
.next:  mov     al,[es:bx]
        and     al,7Fh
        cmp     al,2Ah
        je      .found          ; DX is its port
        add     dx,40h
        inc     bx
        loop    .next
```

---

## Reading and Writing

A module is selected while `MODSEL−` is low. Then `READ−` or `WRITE−` goes low.

| Situation | MODSEL− | MODID− | READ− | WRITE− | What the module does |
| :--- | :---: | :---: | :---: | :---: | :--- |
| Other slot | 1 | any | any | any | Nothing |
| ID | 0 | 0 | 0 | 1 | Puts its ID on D0–D7 |
| Write during ID | 0 | 0 | 1 | 0 | Nothing |
| Read | 0 | 1 | 0 | 1 | Puts data on D0–D7 |
| Write | 0 | 1 | 1 | 0 | Takes D0–D7 when `WRITE−` goes up |

- **Time:** the BIOS adds three wait states to these ports, so `READ−` and `WRITE−` stay low for about 0.8 µs (calculated, not measured). That is plenty for 74HCT and 74LS chips.
- **Slower chips** can hold `MODRDY` low. Keep that short, a few microseconds at most: the computer stands still meanwhile, and its memory needs refreshing.
- **DMA:** no pin of the slot asks for it.

---

## Interrupts

Pulling `MODIRQ−` low raises `INT 0Ch`. Floppy drives, serial ports and the PC port emulation use the same interrupt. The BIOS looks after those first, then calls the handler that a program has set:

```asm
        push    cs
        pop     es
        mov     bx,handler      ; ES:BX = 0:0 switches it off again
        mov     ah,33h          ; Set Module Int
        int     0EEh
```

Rules for the handler:

- **Ask your module whether it was the one.** The handler is also called for everybody else's interrupts.
- **Make the module let go of the line.** The computer looks at the level, so if `MODIRQ−` stays low, the interrupt comes back at once, forever. The main program then stands still. We tried it in the emulator.
- End with `RETF`, not `IRET`. Do not send an end-of-interrupt; the BIOS does.
- `AX`, `DX` and `DS` are already saved. Save everything else that you use. `DS` points to the BIOS data, so load your own.
- Be quick. The *Developers Guide* plans 0.1 ms for module interrupts. The clock and the display wait meanwhile.

There is room for only one handler. To be polite to other programs, read the old one, call it at the end of yours, and put it back when you leave. BIOS 2.10 returns it in `ES:BX` with `INT EEh`, `AH=39h`. BIOS 1.07 has no call to read it, but both BIOSes keep it at `BBE8:3F61`, as offset and segment. We found that by disassembly.

On the module:

- **Start silent.** After `LONG RESET−` the module must not interrupt until a program allows it. Nobody would answer it.
- Have a port that says "it was me" and one that ends the interrupt.

---

## The Example: Eight Lights and Eight Buttons

| Port | Write | Read |
| :---: | :--- | :--- |
| +0 | Lights, 1 = on | Buttons, 0 = pressed |
| +2 | Bit 0: 1 = allow the interrupt. Also ends a waiting one | Bit 0: 1 = button 8 was pressed. Ignore the other bits |

Its ID is `2Ah`. Pressing button 8 interrupts.

### Parts

| Part | Type | Job |
| :---: | :--- | :--- |
| U1 | 74HCT138 | Decides which port is meant |
| U2 | 74HCT32 | Write signals and interrupt |
| U3 | 74HCT244 | ID |
| U4 | 74HCT244 | Buttons |
| U5 | 74HCT273 | Lights |
| U6 | 74HCT74 | Remembers the interrupt, and whether it is allowed |
| U7 | 74HCT125 | Pulls MODIRQ− low; answers port +2 |
| U8 | 74HCT14 | Cleans the signal of button 8 |

Also: 8 LEDs with 1 kΩ each, 8 buttons, 9 resistors of 10 kΩ, and 9 capacitors of 100 nF: one next to the supply pins of every chip and one for button 8. Use **HCT**, not HC, which does not reliably understand the levels of the older chips in the computer.

### Connections

"P" is a pin of the module connector. Supply pins are not listed: every chip needs +5 V and ground.

| Chip | Connections |
| :--- | :--- |
| **U1** 74HCT138 | A ← P17 (A1). B ← P22 (READ−). C ← P30 (MODID−). G2A− ← P24 (MODSEL−). G2B− to ground, G1 to +5 V |
| | Y0 = read the ID. Y4 = read +0. Y5 = read +2. Y6 = +0 chosen, not reading. Y7 = +2 chosen, not reading |
| **U2** 74HCT32 | Gate a: Y6, P23 (WRITE−) → `WR0−`. Gate b: Y7, P23 → `WR2−`. Gate c: U6a Q−, U6b Q− → `IRQ−` |
| **U3** 74HCT244 | Both enables ← Y0. Outputs → D0–D7. Inputs for D0–D6: 0, 1, 0, 1, 0, 1, 0 (ground or +5 V). Input for D7 ← `IRQ−` |
| **U4** 74HCT244 | Both enables ← Y4. Outputs → D0–D7. Inputs ← buttons 1–8, each with 10 kΩ to +5 V and the button to ground |
| **U5** 74HCT273 | D inputs ← D0–D7. Clock ← `WR0−`. Clear− ← P8 (LONG RESET−). Each output → 1 kΩ → LED → ground |
| **U6a** 74HCT74 | "Waiting". D and Preset− to +5 V. Clock ← U8 output. Clear− ← `WR2−` |
| **U6b** 74HCT74 | "Allowed". D ← D0. Clock ← `WR2−`. Clear− ← P8. Preset− to +5 V |
| **U7** 74HCT125 | Gate a: input to ground, enable− ← `IRQ−`, output → P29 (MODIRQ−). Gate b: input ← U6a Q, enable− ← Y5, output → D0 |
| **U8** 74HCT14 | Input ← button 8 through 10 kΩ, with 100 nF from the input to ground |

Connect the inputs of unused gates to ground, and the enables of the two unused gates of U7 to +5 V.

### Why it is safe

- `MODID−` goes into U1, so the `FFh` that the BIOS writes reaches neither the lights nor the control port.
- After a reset, "allowed" is off. Whatever "waiting" contains, `MODIRQ−` stays free.
- One write to +2 ends the interrupt and sets "allowed" at the same time.

### The program

[`modtest.asm`](../tools/examples/modtest.asm) lists the modules in all slots, finds the example, moves a light along and shows the buttons and the number of interrupts. It shows everything from this guide in one place.

```bash
yasm -f bin tools/examples/modtest.asm -o modtest.com
tools/makedisk.py add yourdisk.img modtest.com
```

```
Slot 0  port 8080  ID AA  <- this one
...
Buttons 81  interrupts 02
```

`AA` is `2A` with bit 7 set. The program also works without the example, to list the modules you have.

---

## The First Time You Plug It In

1. **Before building**, check the connector with a voltmeter on *your* machine: ground on 1, 2, 35 and 36, +5 V on 3 and 4. The contacts are close together and pin 5 has 12 V, so do not poke around in the slot. Make a bare board with only the contact edge and test points, plug it in while the power cord is out, and measure there.
2. **On the finished module, outside the computer**, check for shorts: between +5 V (3, 4) and ground, and between pins 5, 6 and 7 and everything else.
3. Feed the module with 5 V from a supply with a current limit of 100 mA. It should stay cool and use much less.
4. **Switch the computer off and pull the power plug.** Pin 7 has power even when the computer is off. Then plug the module in.
5. Start the computer without valuable disks or cartridges in it. If it does not start as usual, switch off at once.
6. Run `modtest`.

Print the contact numbers 1 and 35 on the board. In a module that goes in upside down, pin 1 meets contact 36, pin 3 meets 34, and so on: +5 V then lands on signal pins.

---

## What Has Been Tested

| Checked | How |
| :--- | :--- |
| Pin numbers | Same in Mindset's drawings of the backplane (100031-001), the RS-232 module (100107-001) and the hard disk module (100597-001), except for the notes above |
| Shape of the contact edge | Photos of an RS-232 module at Bitsavers |
| What the BIOS does with IDs and interrupts | Disassembly of 1.07 and 2.10 |
| The example's logic and `modtest` | A copy of Mindset_Rust with these eight chips added, modeled gate by gate. BIOS 1.07 in slots 0, 1 and 3; BIOS 2.10 in slots 0 and 5; also next to an emulated stereo and RS-232 module |
| Passing interrupts on to an older handler | The same emulator, 1.07 |
| Speed, signal levels, current | Not tested. Only calculated or taken from the manuals |
| **On a real Mindset** | **Nothing. The module has not been built** |

Mindset_Rust shows empty slots as `00`, not `FF`.

If you build it, please tell us what you measured, above all the clocks, the audio pins and the exact size of the board.

---

## See Also

- [Reading the Schematics](schematics.md): where the signals of the connector come from
- [Memory and Port Map](memory-and-ports.md)
- [Peripherals, MCUs & Storage](peripherals-and-storage.md#rear-plug-in-io-module-bus): Mindset's own modules and their registers
- [Hardware Architecture](hardware-architecture.md): all ports and interrupts
- [ROM BIOS Reference](bios-reference.md): `INT EEh`
- [Testing on a Real Mindset](real-mindset-testing.md)
- [Resources & Preservation](resources-and-preservation.md): the drawings and photos at Bitsavers, in `Mindset_Schematics/`, `schematic_set/` and `rs232/`
