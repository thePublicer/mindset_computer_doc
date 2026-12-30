# Replacing the Power Supply

[← Back to README](../README.md)

If the [Repair Guide](repair-guide.md#no-power) says that your power supply is bad, this page shows what it has to deliver, and which modern ones could do it.

> **Nobody has tried this on a real Mindset yet.** The numbers come from Mindset's Service Manual and [drawings](schematics.md), and those of the new parts from their makers. A wrong voltage can destroy the computer within a moment, and there is no spare part for its special chips. **Measure at every step.** If you are not sure, ask somebody who does this often.

**The old supply stays closed.** It holds mains voltage, also for a while after you pull the plug. Everything here is about the low voltages that come out of it.

---

## First: Is It Really the Supply?

Pull the cord, unplug `P8` from `J8`, put the cord back in and measure at the open plug. If the voltages are right there, **your supply is fine** and something else pulls them down. The [Repair Guide](repair-guide.md#no-power) goes on from there.

A few old supplies do not start without a load. We do not know whether this one does.

---

## What the Mindset Needs

Six wires at `J8`, on the main board. This plug feeds everything, also the Expansion Unit, drives and modules.

| Pin | Wire | Voltage | Allowed | Current |
| :---: | :--- | :--- | :--- | :--- |
| 1 | Red | +5 V | 4.875 to 5.125 V | [See below](#how-much-current) |
| 2 | Green | Ground for +5 V | | |
| 3 | Orange | +12 V | 11.4 to 12.6 V | |
| 4 | Brown | **−12 V** | −11.4 to −12.6 V | |
| 5 | Blue | Ground for +12 V | | |
| 6 | White | +5 V *trickle charge* | 4.875 to 5.125 V. 5.2 V is normal while switched off | |

**Careful with the colors:** in modern supplies, *orange* is 3.3 V and *blue* is −12 V. Here orange is +12 V and blue is ground. Go by the numbers, never by the colors.

**All voltages must be there as soon as the cord is in.** The supply has no switch. The computer has one of its own: the relay `K1` on the main board connects +5 V and +12 V when you use the switch on the keyboard. The rest works all the time:

| Always on | For |
| :--- | :--- |
| Trickle charge | `U17`, which waits for the switch and keeps clock and settings. Also batteries in RAM cartridges |
| +12 V | The keyboard with the switch, and the coil of the relay |

So a supply that waits for a signal before it starts will not do, unless you make it start by itself.

### How much current

| What you have | +5 V | +12 V | −12 V | Trickle |
| :--- | ---: | ---: | ---: | ---: |
| System Unit and keyboard | 1.5 A | 0.35 A | 0.01 A | 0.16 A |
| + Expansion Unit, one drive | 3.1 A | 1.0 A | 0.01 A | 0.16 A |
| + second drive, both running | 3.7 A | 1.65 A | 0.01 A | 0.16 A |
| + six modules of 120 mA | 4.4 A | 1.7 A | 0.07 A | 0.16 A |

These are sums of the numbers in the Service Manual. Choose a supply that gives more: **5 A or more at +5 V, 2 A or more at +12 V, 0.1 A at −12 V, and 0.5 A for the trickle charge.** A [Gotek](modern-screens-and-drives.md#a-usb-floppy-emulator) needs less than a drive, and no 12 V.

Old modems need more: 50 mA at −12 V and up to 30 mA of trickle charge each.

---

## Which Supply?

| Way | For you if |
| :--- | :--- |
| **Have the old one repaired** | You know somebody who repairs such supplies. It keeps the machine original. Bad capacitors are the usual fault at this age |
| **A 12 V adapter and a small PC converter** (*picoPSU* or similar) | **Our first choice.** The mains part stays in a closed, tested adapter. It has all five voltages, also the trickle charge. And the adapter works with 100 to 240 V, so also outside America |
| A normal PC supply (ATX) | Good for a test on the table. Too big to go inside |
| A built-in supply with +5, +12 and −12 V, such as the Mean Well RT-65B | It has open mains contacts. **Only for a professional.** It has no separate trickle charge ([see below](#no-trickle-charge)) |

### The converter

A picoPSU is a small board that makes the voltages of a PC from 12 V. The maker gives [these numbers](https://cartft.com/support_db/support_files/picoPSU-90_EN.pdf) for the 90 W version. Clones differ, so check yours.

| | It gives | The Mindset needs, at most |
| :--- | ---: | ---: |
| +5 V | 6 A | 4.4 A |
| +12 V, straight from the adapter | 5 A | 1.7 A |
| −12 V | **0.05 A** | 0.01 A, and more with modules |
| +5 V standby | 1.5 A | 0.16 A |

- **The −12 V is the weak point.** It is enough for the System Unit with up to four RS-232 or Stereo modules. It is not enough for a 300-baud modem.
- **The adapter must give steady 12 V** (*regulated*), 5 A or more. Its 12 V go straight to the Mindset, so measure them first.
- The 3.3 V stay unused.

### Which wire goes where

This is the 24-pin plug of a PC. Not every maker keeps to the colors, so **measure each wire before you use it.**

| Mindset `J8` | | PC plug | Usual color |
| :---: | :--- | :---: | :--- |
| 1 | +5 V | 4, 6, 21, 22, 23. Use at least two | Red |
| 2 | Ground | 3, 5, 7. Use at least two | Black |
| 3 | +12 V | 10, 11 | Yellow |
| 4 | −12 V | 14 | Blue |
| 5 | Ground | 15, 17 | Black |
| 6 | Trickle charge | 9 (+5 V standby) | Purple |
| — | **Makes it start by itself:** connect to ground | 16 | Green |

- Put a **fuse** into the +5 V (7 A) and into the +12 V (3 A). A PC supply can push enough current through a short circuit to burn the board.
- Use wires of at least 1 mm² (AWG 18) for +5 V and ground, and keep them short. Each 0.1 V lost on the way counts.
- We do not know the exact type of the plug `P8`. Measure the distance of its pins and find one that fits, so that the old supply stays complete.

### No trickle charge?

Some supplies have no separate standby voltage. On the drawing, nothing speaks against feeding pins 1 and 6 from the same +5 V: both have to be there all the time, and the relay switches only pin 1. That is our conclusion, not Mindset's advice.

---

## Test It, Then Connect It

**1. Alone.** Nothing connected. Switch it on and measure all six contacts of your new plug against pin 2. Check the numbers twice, above all that **−12 V is at pin 4** and nowhere else.

**2. With a load.** A supply can look good without one. Connect these for ten minutes, and measure again:

| Between | Resistor | Current |
| :--- | :--- | ---: |
| Pin 1 and 2 | 4.7 Ω, 10 W | 1.1 A |
| Pin 3 and 5 | 47 Ω, 5 W | 0.26 A |
| Pin 4 and 5 | 1.2 kΩ, ¼ W | 0.01 A |
| Pin 6 and 2 | 33 Ω, 2 W | 0.15 A |

They get **hot**. Lay them on something that cannot burn. All voltages must stay within the limits of the table above.

**3. Look for a short circuit in the computer.** Cord out, meter on resistance, from pin 2 of `J8` to 1, 3, 4 and 6: [how to do it](repair-guide.md#no-power). Do not go on if you find one.

**4. The System Unit alone.** No Expansion Unit, modules or cartridges. Connect keyboard and monitor. Clip the meter to pin 1 and 2, plug in, and check that the voltages are right while the computer is off. Then use the switch. The relay should click, the red light come on, and the configuration screen appear: it had no power, so it has [forgotten its settings](troubleshooting.md).

**5. The rest,** one part after another, with the cord out each time. Measure +5 V again when everything is in and a drive is running. If it is below 4.875 V, use thicker wires.

**The fan must run.** It sits on the old supply, but gets its power from the main board (`J13`: +5 V, ground, +12 V). Leave it in, also when the old supply is out.

If something smells or gets very hot, pull the plug at once.

---

## What Has Been Checked

| Checked | How |
| :--- | :--- |
| Pins and voltages | Service Manual, page 4-4, and `cpu_24.tif`. They agree |
| What is always on | `cpu_06.tif`: `U17`, `U18` and the keyboard plug hang on the trickle lines, before the relay |
| Currents | Added up from the Service Manual. How much the fan needs, and whether it is included, is not written there |
| The picoPSU's numbers | From its maker. RT-65B: 5 A, 2.8 A and 0.5 A, from [a dealer](https://uk.rs-online.com/web/p/switching-power-supplies/0413645) |
| **On a real Mindset** | **Nothing** |

## See Also

- [Repair Guide](repair-guide.md)
- [Specifications](specifications.md#power)
- [Modern Screens and Drives](modern-screens-and-drives.md)
- [Reading the Schematics](schematics.md)
