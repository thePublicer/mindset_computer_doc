# A Mouse or Joystick for the Mindset Keyboard

[← Back to README](../README.md)

The mouse and the joystick of a Mindset plug into its **keyboard**, one socket on each side. Few of them are left. This page shows how to make either one yourself:

- A **joystick** is easy: six switches and a plug, no electronics.
- A **mouse** needs a small Arduino board between a PS/2 mouse and the socket.

> **Nobody has tried this on a real Mindset yet.** The wiring comes from [Mindset's drawings](schematics.md) of the keyboard, and the mouse program was tested in an emulator with the keyboard's original program ([details](#what-has-been-tested)). If you build one, please [tell us](https://github.com/thePublicer/mindset_computer_doc/issues) how it went.

No keyboard either? Then [A Replacement Keyboard](replacement-keyboard.md) does keyboard and mouse together.

---

## The Socket

Both sockets are the same. The names are those of the drawing.

| Contact | Name | Joystick | Mouse | You should measure |
| :---: | :--- | :--- | :--- | :---: |
| 1 | `SW1` | Button 1 | Left button | 5 V |
| 2 | `SW2` | Button 2 | Right button | 5 V |
| 3 | `Q0/UP` | Up | Data 0 | 5 V |
| 4 | `Q1/DOWN` | Down | Data 1 | 5 V |
| 5 | `Q3/RIGHT` | Right | Data 3 | 5 V |
| 9 | `Q2/LEFT` | Left | Data 2 | 5 V |
| 10 | `+5V` | — | Power | 5 V |
| 11 | `GND` | Ground | Ground | 0 V |
| 12 | `SHIELD` | — | Shield, also ground | 0 V |
| 13 | `SXY` | — | Chooses X or Y | Near 0 V |
| 14 | `SHL` | — | Chooses the low or high digit | Near 0 V |
| 15 | `HC` | — | "I am reading you now" | Near 0 V |

**5 is right and 9 is left.** They are easily swapped.

**What plug is it?** The drawing gives only the numbers, up to 15. They would fit the 15-pin D plug in two rows (*DA-15*) that old PC joysticks had. We have not seen a real one, so look at yours first. **A joystick for the PC does not work here**, even if its plug fits: it has variable resistors instead of switches.

**Measure before you connect anything:** computer on, nothing in the socket, black probe on contact 11. If you find something else than in the last column, stop.

**Which socket?** Mindset's manual tests the mouse in the right one and the joystick in the left one. Most programs should expect it that way. If not, try the other one.

Always switch off before you plug something in or out. The manual says so, too.

---

## A Joystick

Each direction and each button connects its contact to **ground, contact 11**, while it is pressed. That is all: the keyboard has the resistors.

A stick for Atari or Commodore 64 home computers has the same kind of switches. It only needs another plug:

| Stick (9 holes) | Meaning | Mindset |
| :---: | :--- | :---: |
| 1 | Up | 3 |
| 2 | Down | 4 |
| 3 | Left | 9 |
| 4 | Right | 5 |
| 6 | Fire | 1 |
| 8 | Ground | 11 |

- Leave everything else open. Sticks with autofire need 5 V at their contact 7, from contact 10.
- Contact 2 is the second button. Add a push button to contact 11 if you like.
- **Test your stick with a multimeter first.** Gamepads for the Sega Mega Drive or Genesis look the same but have a chip inside. They do not fit.

---

## A Mouse

### What you need

| Part | Notes |
| :--- | :--- |
| Arduino Nano or Uno | With an ATmega328P, **5 V** and 16 MHz |
| PS/2 mouse | An old USB mouse that came with a PS/2 adapter works, too. New USB mice do not |
| PS/2 socket | Mini-DIN with 6 pins |
| Plug for the Mindset | See above |

### Wiring

| Arduino | Goes to |
| :---: | :--- |
| `A0` | Mindset 3 |
| `A1` | Mindset 4 |
| `A2` | Mindset **9** |
| `A3` | Mindset **5** |
| `A4` | Mindset 1 |
| `A5` | Mindset 2 |
| `D2` | Mindset 15 |
| `D8` | Mindset 14 |
| `D9` | Mindset 13 |
| `D3` | Mouse, clock (PS/2 contact 5) |
| `D4` | Mouse, data (PS/2 contact 1) |
| `5V` | Mindset 10, and PS/2 contact 4. **Not `VIN`** |
| `GND` | Mindset 11, and PS/2 contact 3 |

The keyboard already has 100 Ω in each of its signal wires, so you need no resistors.

### Does the keyboard have enough power?

This is the weak point. The keyboard makes its 5 V with a small regulator or transistor that must feed the keyboard, too. On the drawing of the later version the part reads *78M05 / 78L05*, and the smaller of these gives only 100 mA in all.

1. Before you connect the Mindset, measure what Arduino and mouse need together. A cheap USB power meter does it.
2. **Try to stay below about 60 mA.** That is our careful guess, not a number from Mindset. An optical mouse needs less with a dim light, and the label shows its maximum.
3. If it is more, leave contact 10 open, and feed the Arduino through its USB plug. Ground must stay connected. Then switch both on and off together.

**Never use USB and contact 10 at the same time.**

### Load the program and try it

1. Open [`tools/arduino/mindset_mouse/mindset_mouse.ino`](../tools/arduino/mindset_mouse/mindset_mouse.ino) in the [Arduino IDE](https://www.arduino.cc/en/software). [`socket_core.h`](../tools/arduino/mindset_mouse/socket_core.h) must stay next to it. It needs no library.
2. Choose your board and press *Upload*.
3. **Try it without a Mindset:** connect only the mouse and USB. The light at `D13` should come on after a second. That means the mouse answers. Unplug the mouse, and it goes out.
4. Unplug USB, connect the keyboard, and switch on.
5. Run part 6 of the [test disk](real-mindset-testing.md), or the [hardware tester](../tools/guides/bios-and-testing.md#hardware-tester). They show movement and buttons for both sockets.

**Too slow or too fast?** Change `RESOLUTION` at the top of the program (0 to 3). We do not know how fast the original mouse was.

---

## How the Mouse Is Read

For those who want to build it in another way. It was read from the keyboard's own program, version 3.0, and the times were measured in Mindset_Rust.

The keyboard reads both sockets every 20 ms (18.8 to 21.9 ms), one after the other:

| Time for the second socket | What happens | On contacts 3, 4, 9, 5 |
| ---: | :--- | :--- |
| 0 µs | `HC` goes high | |
| 7.5 µs | First reading, with `SXY` and `SHL` low | X, lower four bits |
| 25 µs | `SHL` high, reading at once | X, upper four bits |
| 50 µs | `SXY` high too, reading at once | Y, upper four bits |
| 70 µs | `SHL` low, reading at once | Y, lower four bits |
| 100 µs | Last reading | Buttons on 1 and 2: 0 V = pressed |
| 127.5 µs | `HC` low again | Then the mouse starts counting from 0 |

- "At once" is the next instruction, so the mouse has about 3 µs to change its answer.
- X and Y are the movement *since the last reading*, from −128 to 127. Right and down are positive.
- The program never subtracts anything itself. So a real mouse must begin again at 0 after each reading. We take the end of `HC` for that.
- The first socket (`J1`) gets a few microseconds more for the first reading.

**A trap:** the keyboard ignores a reading if nothing changed since the last one and both hex digits of each byte are the same. That is how it passes over joysticks and empty sockets. But a mouse that moves slowly to the left sends `FF`, `FF`, `FF`, and [loses steps](peripherals-and-storage.md#mouse--joystick-interfaces). Our program knows this. It answers 0 in between and adds the step to the next answer, so none is lost.

---

## What Has Been Tested

| Tested | How |
| :--- | :--- |
| Contacts of the socket | Read on both drawings of the keyboard, `keyboard_01.tif` and `keyboard_02.tif`. They agree |
| Does the program answer correctly? | It runs on a PC with a pretended mouse and keyboard. A [test](../tools/tests/mouse_sim.cpp) sends hundreds of random movements at three speeds, and every step arrives |
| Does the original keyboard understand it? | In a copy of Mindset_Rust, the keyboard's own program read these answers. The hardware tester then showed every step and both buttons correctly, on BIOS 1.07 and 2.10 |
| Does it fit an Arduino? | It is compiled for the Nano at every change of this repository |
| Is a real Arduino fast enough? | **Not measured.** The part that answers is only a few instructions long, and we expect 1 to 1.5 µs of the 3 |
| The joystick wiring | Only read on the drawings |
| **A real Arduino, mouse, joystick or Mindset** | **No** |

## See Also

- [A Replacement Keyboard](replacement-keyboard.md)
- [Peripherals, MCUs & Storage](peripherals-and-storage.md#mouse--joystick-interfaces)
- [Repair Guide](repair-guide.md)
