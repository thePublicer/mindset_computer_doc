# A Replacement Keyboard

[← Back to README](../README.md)

The power switch of a Mindset is on its keyboard. So **without a keyboard the computer cannot even be switched on.** This page shows how to use a PS/2 keyboard and a PS/2 mouse instead, with a small Arduino board in between.

> **Nobody has built this for a real Mindset yet.** The wiring comes from [Mindset's drawings](schematics.md), and the program was tested with a pretended keyboard and in an emulator ([what exactly](#what-has-been-tested)). If you build it, measure every wire as described, and please [tell us](https://github.com/thePublicer/mindset_computer_doc/issues) how it went.

**Is only the mouse missing?** Then see [A Mouse or Joystick for the Mindset Keyboard](mouse-and-joystick.md). It needs less.

Is your keyboard only broken? Then see the [Repair Guide](repair-guide.md) and the [Chip Finder](https://thepublicer.github.io/mindset_computer_doc/tools/chipfinder.html) first. It has only a few chips.

---

## What You Need

| Part | Notes |
| :--- | :--- |
| Arduino Nano or Uno | The classic one with an ATmega328P and **5 V**. Boards with 3.3 V do not fit |
| PS/2 keyboard | Many older USB keyboards also work with a simple plug adapter. New ones mostly do not |
| PS/2 mouse | If you like |
| One or two PS/2 sockets | Mini-DIN with 6 pins |
| A converter from 12 V to 5 V, 500 mA or more | Best a small switching one ("buck converter"). The regulator on the Arduino gets **too hot** at 12 V with a keyboard connected |
| A switch that stays on or off | It becomes the power switch of the Mindset |
| A resistor of 330 Ω | Protects the data wire |
| A cable to the Mindset | The plug has 6 contacts and a lock tab. The cable of an old Mindset keyboard is ideal |
| A multimeter | Not optional |

The Mindset has 200 mA at 12 V for its keyboard. That is enough for all of this with a switching converter.

---

## Find the Six Wires

**Measure at the computer's plug before you connect anything.** The power cord has to be in, and the computer may be off: this socket always has power.

Mindset's drawing numbers the contacts of the socket on the main board like this, and each gives another voltage against ground. The metal around the picture outputs is ground.

| Contact | You should measure | Signal | Connect to |
| :---: | :---: | :--- | :--- |
| 1 | about 5 V | A keyboard is there, when connected to ground | Ground |
| 2 | about 5 V | Data | Arduino pin 7, through 330 Ω |
| 3 | 0 V | Ground | Ground |
| 4 | **12 V** | Power | Input of the converter |
| 5 | 0 V | Ground | Ground |
| 6 | 0 V | Ground | Ground |

We do not know which end contact 1 is on. The voltages tell you: **5, 5, 0, 12, 0, 0** is the right order. If you read 0, 0, 12, 0, 5, 5, you are counting from the other end. **If you measure anything else, stop:** then something is broken, or your machine differs from the drawing.

The original cable swaps the ends. On the keyboard's side the same wires arrive in the opposite order.

Then pull the cord out, and connect the rest without power.

---

## Wiring

```text
 Mindset 4  (12 V) ----> [ converter 12 V -> 5 V ] ----> 5 V  (Arduino pin "5V", both PS/2 sockets)
 Mindset 1, 3, 5, 6 ---------------------------------> ground (Arduino "GND", converter, PS/2 sockets, switch)
 Mindset 2  (data) <---- 330 ohms <------------------- Arduino pin 7
```

| Arduino | Goes to |
| :---: | :--- |
| `5V` | Output of the converter. **Not `VIN`** |
| `GND` | Ground |
| 2 | Keyboard, clock (PS/2 contact 5) |
| 4 | Keyboard, data (PS/2 contact 1) |
| 3 | Mouse, clock (PS/2 contact 5) |
| 5 | Mouse, data (PS/2 contact 1) |
| 6 | Power switch. Its other side goes to ground. Closed = on |
| 7 | Data of the Mindset, through 330 Ω |

In a PS/2 socket, contact 3 is ground and 4 is 5 V. Contacts 2 and 6 stay free.

- **Set the converter to 5 V before you connect it.** Many come set to more.
- **Never connect the USB cable while the Mindset supplies the power.** Load the program first, then unplug USB.

---

## Load the Program

1. Get the [Arduino IDE](https://www.arduino.cc/en/software).
2. Download this repository and open [`tools/arduino/mindset_keyboard/mindset_keyboard.ino`](../tools/arduino/mindset_keyboard/mindset_keyboard.ino). [`mindset_core.h`](../tools/arduino/mindset_keyboard/mindset_core.h) must stay next to it. It needs no library.
3. Choose your board (Nano or Uno) and press *Upload*. If it fails with a Nano, try *Processor: ATmega328P (Old Bootloader)*.

**Try it without a Mindset first.** Let USB supply the power, close the switch, and press `Caps Lock`. The light on the keyboard should go on and off. Then Arduino and keyboard understand each other.

Then unplug USB, connect the Mindset, put the cord in and close the switch. The red light should come on.

---

## The Keys

Letters, digits, `F1` to `F10`, arrows and the keys above them are where you expect them. The others:

| Mindset | On the PS/2 keyboard |
| :--- | :--- |
| `Start` | `F11` |
| `Break` | `F12`, or `Ctrl`+`Pause` |
| `Pause` | `Pause` |
| `Sys Config` | `Num Lock`, or the left Windows key |
| `Reset` | The right Windows key, or the menu key |

- **System Configuration** is `Alt`+`Num Lock`. A **restart** is `Alt`+`Reset`, or `Ctrl`+`Alt`+`Del`.
- **`Caps Lock` and `Scroll Lock` stay on until you press them again.** On a Mindset's keyboard these keys count as pressed all that time. The program remembers this, and shows it with the lights of the keyboard.
- The number pad gives plain digits. The Mindset has none of its own.
- To move a key, change its line in the tables at the top of `mindset_core.h`.

The **mouse** is in the Mindset's second socket (B), as in the emulators. A joystick is not supported.

---

## What the Mindset Expects

This is for you if you would like to build another one, with another chip or for USB. All of it was read from the program of the original keyboard, version 3.0, and from that of `U17`, which receives the data.

### One byte

At rest, contact 2 is high (5 V). One byte looks like this:

| Part | Level | Original | |
| :--- | :--- | ---: | :--- |
| Start 1 | Low | 142 µs | `U17` accepts up to about 0.8 ms |
| Start 2 | High | 155 µs | The time is counted from its beginning |
| 8 bits, the lowest first | 1 = **low**, 0 = high | 160 µs each | Read about 230 µs after that, then every 161 µs |
| Parity | Low if the number of 1s is odd | 160 µs | |
| Rest | High | | The next byte starts 4 ms after this one did |

`U17` keeps only one byte, so do not send faster.

### What the bytes mean

| Byte | Meaning |
| :---: | :--- |
| `01`–`58` | A key was pressed |
| The same + `80h` | It was let go |
| `70` | **Switch the computer on.** The original sends it 19 times |
| `7E` | **Switch it off.** Also 19 times |
| `60`–`6F` | Sockets: this byte and 4 more. Bits 3–2 are the buttons of socket A and bits 1–0 those of B, where 0 means pressed. Then the movement of A right and down, and of B right and down. An empty socket gives `FF`, `FF` |

So the power switch is nothing but a code, which is why a program can act as the switch.

- A held key repeats after 510 ms, and then every 50 ms. Only the last one pressed does. The *keyboard* does this, not the computer.
- After switching on, the original reports the sockets once.
- `U17` watches for `70`, `7E` and `60`–`6F` itself, and hands all but the first two to the BIOS.

### The codes of the keys

They are those of the IBM PC, and these are different or new:

| Key | Code | | Key | Code |
| :--- | :---: | :--- | :--- | :---: |
| `Start` | `54` | | `Insert` | `52` |
| `Pause` | `55` | | `Delete` | `53` |
| `Sys Config` | `56` | | `Home`, `End` | `47`, `4F` |
| `Reset` | `57` | | `PgUp`, `PgDn` | `49`, `51` |
| `Break` | `58` | | Arrows: up, down, left, right | `48`, `50`, `4B`, `4D` |
| `PrtSc` | `37` | | `Caps Lock`, `Scroll Lock` | `3A`, `46` |

---

## What Has Been Tested

| Tested | How |
| :--- | :--- |
| Codes and times of the original | Mindset_Rust runs the original program. We pressed all 84 keys and recorded the wire |
| Keys, repeats, mouse, switch, lights | The Arduino program runs on a PC with a pretended keyboard and mouse. A [test](../tools/tests/keyboard_sim.cpp) checks every key |
| Does a Mindset understand it? | In a copy of Mindset_Rust we replaced the wire of the keyboard with that of our program. It switched the computer on and off, and typed in MS-DOS on BIOS 1.07 and 2.10. `Alt`+`Sys Config` opened the configuration. The [hardware tester](../tools/guides/bios-and-testing.md#hardware-tester) counted the mouse's steps and its button correctly |
| Does it fit an Arduino? | It is compiled for the Nano at every change of this repository |
| **A real Arduino, keyboard, mouse or Mindset** | **No** |

## See Also

- [A Mouse or Joystick for the Mindset Keyboard](mouse-and-joystick.md)
- [Modern Screens and Drives](modern-screens-and-drives.md)
- [Repair Guide](repair-guide.md)
- [Peripherals, MCUs & Storage](peripherals-and-storage.md#keyboard-mouse--joystick-mcu-i8749--6000-mhz)
