# Modern Screens and Drives

[← Back to README](../README.md)

What can you connect to a 1984 Mindset today, when its old monitor or floppy drive is gone?

> **We have not tried any of this on a real Mindset.** Plugs and signals come from [Mindset's drawings](schematics.md), and the rest from the makers of the converters. If something works for you, or does not, please [tell us](https://github.com/thePublicer/mindset_computer_doc/issues).

---

## Screens

### Which output?

| Output | Plug | Colors | For you if |
| :--- | :--- | :--- | :--- |
| **Composite Video** | One round (RCA) plug | 16 out of 512 | **Start here.** Many TVs and cheap converters take it. Small letters look soft |
| **RGB Video** | 9 pins, two rows | 16 fixed ones | You want sharp text, and buy a converter for old PCs |
| **TV/RF** | Antenna, channel 3 or 4 | 16 out of 512 | Nothing else works. It needs a TV with an *analog* NTSC tuner |

**Composite and RGB do not show the right colors at the same time.** The drawing shows why: both outputs get four of their wires from the same pins of the display chip. The BIOS puts either TV colors or monitor colors on them.

- **BIOS 1.07:** press `Alt`+`Sys Config` and choose `TV` for composite and TV, or `Monitor` for RGB.
- **BIOS 2.10** does not offer the choice. A program can still make it, with [`INT EEh`, `AH=02h`](bios-reference.md).

### What the signal is

| | |
| :--- | :--- |
| Lines per second | 15,734: that of an American TV (NTSC). **A VGA monitor needs at least 31,500, so a simple adapter plug cannot work** |
| Pictures per second | 59.94 |
| 200-line modes | The same lines in each picture ("240p") |
| 400-line modes | Interlaced ("480i"). They flicker on a tube, and converters may smear movement |
| Dots | 640 across at 14.318 MHz, 320 at half of that |

"240p" is the usual problem with composite. Some TVs and cheap converters show nothing, or treat it as interlaced and make thin lines flicker. Converters made for old game consoles, such as the RetroTINK and OSSC families, are built for it. Check whether the model has a *composite* input: the OSSC itself needs an extra one.

### The RGB plug

This is for the first Mindset, `M1001`. It is the same as that of an IBM CGA card:

| Pin | Signal | | Pin | Signal |
| :---: | :--- | :--- | :---: | :--- |
| 1 | Ground | | 6 | Intensity |
| 2 | Ground | | 7 | Not connected |
| 3 | Red | | 8 | Sync of the lines, high when active |
| 4 | Green | | 9 | Sync of the picture, high when active |
| 5 | Blue | | | |

- **These are digital signals of 0 or 5 V (TTL).** An input for *analog* RGB, such as SCART or VGA, expects 0.7 V. Do not connect one directly.
- **Pin 8 carries both syncs.** On the drawing it is the composite sync, turned round. A CGA card has only the sync of the lines there. Most devices should accept that. If the picture is torn at the top, choose *composite sync* on your converter.
- **Pin 9 has two jobs.** The display chip can also put the [key signal for video mixing](graphics-vdp-gcp.md) on it. So do not look at the RGB output while a program mixes in outside video.
- **Mindset II and the `-S` models have an analog plug** instead ([Model differences](mindset-ii.md)). We have no drawing of it. Nothing on this page about the RGB plug counts for them.

| Way | What we know |
| :--- | :--- |
| A CGA, EGA or C128 monitor (RGBI) | Should work: the same plug and line rate |
| [RGBtoHDMI](https://github.com/hoglet67/RGBtoHDMI/wiki) (a Raspberry Pi Zero with an extra board) | **Our first choice.** Made for digital RGB, accepts both kinds of sync, and [versions with a CGA plug](https://www.tindie.com/products/rdupuy5000/rgbtohdmi-mda-cga-ega-to-hdmi-adapter-low-cost) are sold ready to use. It has a setting for CGA. The Mindset probably has 910 dots per line instead of 912, so adjust *clocks per line* if letters look uneven |
| A board that turns RGBI into analog RGB, such as [this one](https://tindie.com/products/gglabs/cga2rgbv2-digital-to-analog-rgb-for-mdacgaega) | Then any converter that takes analog RGB at 15 kHz, for example an OSSC |
| `GBS-8200` and other cheap boards | Take only analog signals. Wired directly, they [ignore the intensity](https://www.dosdays.co.uk/topics/mda_cga_ega_converter%20-%20pt1.php), so 8 colors are left |

### Sound

It has its own plug, *Audio Out*, for any amplifier or powered speaker. The TV output carries it, too. HDMI converters without an audio input stay silent.

---

## Drives

### A USB floppy emulator

A *Gotek* is a box of the size of a 3½-inch drive. It reads disk images from a USB stick, and the computer takes it for a drive. With the free program [FlashFloppy](https://github.com/keirf/FlashFloppy/wiki), the drawing of the disk controller fits it well:

| The Mindset's disk controller | For the Gotek |
| :--- | :--- |
| Each drive has its **own cable**: `P2` for A, `P3` for B | Both are set alike |
| Each cable uses *Drive Select 1* on pin 10 | Jumper at **`S0`** |
| Motor on pin 16, no *ready* or *disk change* (pin 34 is unused) | FlashFloppy's [normal setting](https://github.com/keirf/FlashFloppy/wiki/Initial-Setup) (*Shugart*). No jumper at `JC` |
| Double density only, 40 tracks, 2 sides, 9 sectors | Plain images of 360 KB (368,640 bytes), such as [those we offer](https://github.com/thePublicer/mindset_computer_doc/releases) |
| Inputs with 150 Ω to 5 V | **Check this.** The emulator has to pull down 33 mA on each. Old PCs were the same, but a weak one may not manage it, and then nothing can be read |

**Cable:** straight, 34 wires, **without the twist** that PC cables have. The plug at the old 5¼-inch drive does not fit a Gotek, which has two rows of pins. A flat cable with a pin connector at both ends does, if your board has pins at `P2`. Watch pin 1: usually the red wire.

**Power:** a Gotek needs only 5 V, from a small plug. The big drive plug normally has 12 V, ground, ground, 5 V. **Measure it before you connect an adapter.** 12 V on the 5 V pin destroys the Gotek.

**Steps**

1. Pull the power cord. Read how to [open the machine](repair-guide.md#opening-the-machine).
2. Leave drive A in, and put the Gotek at **`P3`** as drive B first. Then you can still start from a real disk.
3. Put a 360 KB image on the USB stick and try `DIR B:`.
4. If that works, copy a file to it and back, and compare. Then change to drive A if you like.

Mindset's manual warns not to change jumpers in its *own* drives, so leave those as they are.

Images from other formats: the [Disk Builder](https://thepublicer.github.io/mindset_computer_doc/tools/diskbuilder.html) and [`makedisk.py`](../tools/README.md) turn `.IMD` files into plain images. Copy-protected disks need [other formats](floppy-preservation.md#copy-protected-disks).

### Another real drive

| Drive | Fits? |
| :--- | :--- |
| 5¼ inch, 360 KB | Yes. Set it as the *first* drive: `DS0` or `DS1`, depending on whether the maker counts from 0 or 1 |
| 5¼ inch, 1.2 MB | Not good: it turns faster, so the data comes at the wrong speed unless it can be switched to 300 turns per minute, and it [writes badly](floppy-preservation.md) for other drives |
| 3½ inch from a PC | It would need the twisted cable, because these are fixed as the *second* drive. Then it might work with 720 KB disks, but we expect MS-DOS to use only 360 KB of them |

### Without any drive

- A **cartridge** starts without a disk: [Cartridge Maker's Guide](cartridge-guide.md), or the [Cartridge Builder](https://thepublicer.github.io/mindset_computer_doc/tools/cartbuilder.html) in the browser.
- With the RS-232 module, files can come [through a cable](../tools/README.md).

---

## What Has Been Checked

| Checked | How |
| :--- | :--- |
| RGB plug, syncs, shared wires | Read on `cpu_09.tif`. The names at its edge are cut off, but their first letters fit |
| Line and picture rate | The composite output uses the same sync, so it has to be that of a TV. 910 dots per line is what the emulators use |
| Drive cables | Read on `cpu_21.tif` and `cpu_22.tif` |
| Jumper `S0` | From FlashFloppy's instructions |
| **On a real Mindset** | **Nothing** |

## See Also

- [A Replacement Keyboard](replacement-keyboard.md), [A Mouse or Joystick](mouse-and-joystick.md)
- [Replacing the Power Supply](power-supply.md)
- [Repair Guide](repair-guide.md)
- [Floppy Preservation Guide](floppy-preservation.md)
- [Reading the Schematics](schematics.md)
