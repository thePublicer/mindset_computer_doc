# Troubleshooting

[← Back to README](../README.md)

Start with what you see. Each answer is short and leads to the page that knows more.

| It happens | Go to |
| :--- | :--- |
| When you switch on | [Starting](#starting) |
| On the screen | [Picture](#picture) |
| With a disk or a cartridge | [Disks and Cartridges](#disks-and-cartridges) |
| With keys, mouse, joystick or sound | [Keyboard, Mouse and Sound](#keyboard-mouse-and-sound) |
| With a PC program | [PC Programs](#pc-programs) |
| With a cable to another computer | [Serial Cable](#serial-cable) |
| In an emulator | [Emulators](#emulators) |
| With a program you are writing | [Your Own Programs](#your-own-programs) |

**Before you open a real Mindset:** pull the cord. The computer is never fully off while it is in. Read [Safety First](repair-guide.md#safety-first).

**Keys you need:** `Alt`+`Reset` starts again. `Alt`+`Sys Config` opens the settings. In emulators, these are [other keys](emulator-guide.md#keys-that-your-keyboard-does-not-have).

---

## Starting

| You see | What it means | What to do |
| :--- | :--- | :--- |
| Settings screen with a red **`Power Fail`** | Not a fault. The computer had no power and forgot its settings and clock | Set what you like, then `Alt`+`Reset`. Leave the cord in to keep them. If it comes back although the cord stayed in: [Repair Guide](repair-guide.md#other-problems) |
| The **turning MINDSET logo**, and nothing more | Not a fault either. It found nothing to start, and it does not look again by itself | Put an MS-DOS disk in drive A, or a cartridge in a slot, and press `Alt`+`Reset` |
| **`Not a system disk`** | The disk holds only files. This is the message of disks from our [`makedisk.py`](../tools/guides/disks-and-cable.md#disks); others say something similar | Put in an MS-DOS disk and press a key |
| `System Diagnostics in Progress` stays for a few seconds | Normal. The whole start takes 10 to 15 seconds | Wait |
| **`... Test Failed`** and `Press any key to continue...` | A part of the computer did not pass its test | Write the message down and press a key. It often goes on. Then: [Error Messages](repair-guide.md#error-messages) |
| **`Bad Cartridge in Slot`** | The contents of the cartridge do not add up | Clean its contacts. A key starts it anyway |
| It starts the **wrong thing first** | The load priority in the settings | `Alt`+`Sys Config`, *Program Load Priority*. Or use [`nvram.py`](../tools/guides/bios-and-testing.md#saved-settings) |
| **Nothing at all**, no red light | No power, or the keyboard cable: the power switch is on the keyboard | [No Power](repair-guide.md#no-power) |
| Red light, **dark screen** | Monitor, cable, or a serious fault | [Dark Screen](repair-guide.md#dark-screen) |
| **Less memory** than before | A bad memory chip, or bad contact to the upper box | [Finding a Bad Memory Chip](repair-guide.md#finding-a-bad-memory-chip) |

---

## Picture

| You see | What to do |
| :--- | :--- |
| Picture too far **left, right, up or down** | `Alt`+`Sys Config`, *Adjust Screen Position*, arrow keys. This also works when you can hardly see the screen |
| **Wrong or pale colors** | `Alt`+`Sys Config`: is `TV` or `Monitor` chosen, as it should be? Then `Alt`+`Reset`. BIOS 2.10 does not offer this choice |
| One **color is missing** | Try another output and another cable. [`hwtest`](../tools/guides/bios-and-testing.md#hardware-tester) shows color bars |
| **Garbage or nothing** after a program ends | Type `MODE 80`, even if you cannot see it, if your DOS disk has `MODE.COM`. Otherwise `Alt`+`Reset` |
| Colored text is only **black and white** | Normal. Text has two colors on a Mindset ([why](pc-compatibility.md#text)) |

---

## Disks and Cartridges

| You see | What to do |
| :--- | :--- |
| **`Disk error reading drive B`**, `Abort, Retry, Ignore?` | Is a disk in, the right way round, and the lever closed? Is it a 360 KB disk? Then try another disk. `A` gives up. One bad disk: copy what is left, with the [Floppy Preservation Guide](floppy-preservation.md#4-when-sectors-are-bad). All disks: clean the heads, then the [Repair Guide](repair-guide.md#other-problems) |
| **`Bad command or file name`** | The program is not on this drive. Look with `DIR`, and change the drive with `A:` or `B:` |
| It starts with **`C>`** instead of `A>` | Some DOS disks change to a memory disk in cartridge slot 2. Type `A:` |
| A disk **written on a modern drive** cannot be read | Probably written with a 1.2 MB drive, or on a high-density floppy: [Write a Floppy](floppy-preservation.md#5-write-a-floppy) |
| A **copied program** does not start, the original does | Copy protection: [which disks](floppy-preservation.md#copy-protected-disks) |
| A **cartridge** does not start | Knob turned? Contacts clean? Try the other slot. [More](repair-guide.md#other-problems) |
| A **RAM cartridge** forgets | Its battery. Leave it in the computer with the cord in for 24 hours |
| Files are **damaged or were deleted** | Do not write to the disk. Make an image and use [`diskcheck.py recover`](../tools/guides/disks-and-cable.md#disk-checker) or the [Disk Checker](https://thepublicer.github.io/mindset_computer_doc/tools/diskchecker.html) in your browser |

---

## Keyboard, Mouse and Sound

| What happens | What to do |
| :--- | :--- |
| **No key works** | Unplug mouse and joystick, and check the keyboard cable. Then the [Repair Guide](repair-guide.md#other-problems) |
| `Shift` gives capitals although **`Caps Lock`** is on | Normal. Unlike on a PC, `Shift` does not turn them back into small letters |
| **`Ctrl`+`Alt`+`Del`** does nothing | It is `Alt`+`Reset` here |
| **Strange letters** when you move the mouse or joystick | Some PC programs take their data for keys. Unplug them, or use the [`joystick` patch](../tools/guides/bios-and-testing.md#bios) |
| **Letters go missing**, or a wrong one appears, when you type while the mouse moves | [The keyboard forgets keys](peripherals-and-storage.md#mouse--joystick-interfaces) when it has too much to send. Let the mouse rest while you type. In Mindset_Rust, take version 0.1.8 or later |
| The **mouse** does nothing | It needs a program that knows the Mindset's mouse, or a [driver for PC programs](pc-compatibility.md#if-a-pc-program-will-not-run). Try the other socket |
| The **pointer** goes left and up more slowly than right and down | [The keyboard loses single steps](peripherals-and-storage.md#mouse--joystick-interfaces). Move the mouse a little faster |
| **BASIC hangs at `BLOAD`** | It needs `POKE &H774,1` first. [Why](basic-guide.md#pictures-from-a-file) |
| **No beep** from DOS or BASIC's `BEEP` | The beeper is off unless you switch it on: `Alt`+`Sys Config`, *Beeper* |
| **No music** | It comes from the sockets at the back, not from the beeper. Check volume and cable. `hwtest` plays every voice |
| Music from **one side** only | Some programs need the [Stereo Module](sound-processor.md) |

---

## PC Programs

Many PC programs do not run on a real Mindset either. [Running PC Software](running-pc-software.md) shows the whole way, with a start-up disk that avoids the usual problems.

1. Look for it in the [list of tested programs](tested-programs.md).
2. Let [`pccheck.py`](../tools/guides/pc-programs.md#pc-program-checker) look at it, or the [checker in your browser](https://thepublicer.github.io/mindset_computer_doc/tools/pcchecker.html).
3. Try the [nine steps](pc-compatibility.md#if-a-pc-program-will-not-run) of the PC Compatibility Guide.
4. If it hangs, start it in the [browser emulator](emulator-guide.md#in-the-browser) and click **Why did it stop?**. [`hangfind.py`](../tools/guides/pc-programs.md#hang-finder) does the same from the command line.

| You see | Probably |
| :--- | :--- |
| "I need an 80x25 display" | It needs [`SETEQUIP`](pc-compatibility.md#if-a-pc-program-will-not-run) |
| `Incorrect DOS version`, or a DOS command hangs | It belongs to another DOS. Use the one from your Mindset's disk. [`GUARD`](../tools/guides/pc-programs.md#guard-for-empty-interrupts) prevents the hang |
| A game ignores every key, or hangs on a black screen | It takes over the keyboard in a way that a Mindset does not know: [PC game loader](../tools/guides/pc-programs.md#pc-game-loader), or [`PCGAME`](../tools/guides/pc-programs.md#games-that-run-under-ms-dos) if it runs under MS-DOS |
| It runs far too fast | It counts loops, or waits for the screen in a way that [does not slow it down](pc-compatibility.md#graphics) here |

---

## Serial Cable

For [`transfer.py`](../tools/guides/disks-and-cable.md#serial-file-transfer) and [`debugger.py`](../tools/guides/programming.md#debugger):

- Is the RS-232 module in, and does `TRANSFER` or the debugger's program run on the Mindset?
- Do both sides use the **same speed**? It is 9600 unless you change it.
- Is it the right port? On a Mac, look with `ls /dev/tty.usb*`. On Windows it is a `COM` number.
- Is it a **null-modem** cable? A plain one does not work. If only `install` fails, the cable may lack the handshake lines.
- Does only one program use the port? Close terminal programs.
- With an emulator, start it with `--rs232 tcp:2323` and use `tcp:2323` as the port.

---

## Emulators

| You see | What to do |
| :--- | :--- |
| It asks for a **ROM**, or says that files are missing | The ROMs are not included. [What you need](emulator-guide.md#the-roms) |
| **`Power Fail`** at every start | Give Mindset_Rust or the MiSTer simulator a file for the settings, with `--nvram`. MAME cannot keep them |
| The **logo turns** | No disk was given, or it cannot start. Is it in drive A? |
| **Files you wrote are gone** | Mindset_Rust keeps changes only with `--save-disks`, and only in `.img` files. [`makedisk.py convert`](../tools/guides/disks-and-cable.md#disks) makes one from an `.imd` |
| **Settings** or `Reset` cannot be reached | [Which keys](emulator-guide.md#keys-that-your-keyboard-does-not-have). `F11` and `F12` may need `Fn` |
| The **mouse** is caught in the window | `Ctrl`+`Shift`+`G` in Mindset_Rust, the right `Ctrl` key in the MiSTer simulator |
| macOS or Windows **refuses to open** Mindset_Rust | It is not signed. On a Mac: *System Settings*, *Privacy & Security*, *Open Anyway* |
| A disk image is **refused** or a program stops halfway | Check the image: [`diskcheck.py check`](../tools/guides/disks-and-cable.md#disk-checker) or the [Disk Checker](https://thepublicer.github.io/mindset_computer_doc/tools/diskchecker.html) in your browser |
| **Wrong pictures** in MAME | [Known faults](emulator-guide.md#known-faults-2). Try Mindset_Rust |

---

## Your Own Programs

| What happens | Look at |
| :--- | :--- |
| It hangs or crashes | [What to do when...](developer-workflow.md#what-to-do-when) and the debugger |
| Sprites are missing, flicker, or are garbage | [When It Goes Wrong](first-game.md#when-it-goes-wrong) |
| It works in the emulator, but not on a Mindset | [Mistakes that cost time](developer-workflow.md#mistakes-that-cost-time) |
| It hangs waiting for the screen in text mode | The BIOS calls your routine only in [graphics modes](programming-guide.md) |
| It works from a disk, but not from a cartridge | [Calls that a cartridge lacks](../tools/guides/cartridges.md#cartridges) |
| It is too slow | [Graphics Speed Guide](graphics-speed.md) |

---

## Still Stuck?

Run the tests, because they often show more than the problem itself:

- [`hwtest`](../tools/guides/bios-and-testing.md#hardware-tester) for a real Mindset
- [`diskcheck.py`](../tools/guides/disks-and-cable.md#disk-checker) for a disk image
- The [BIOS Workshop](https://thepublicer.github.io/mindset_computer_doc/tools/biosworkshop.html) in your browser, or [`bootrom.py check`](../tools/README.md), for a `boot.rom`

Then ask in an [issue](https://github.com/thePublicer/mindset_computer_doc/issues). Say:

1. Which computer or emulator, and which BIOS version. It is on the first line at the start: `Version 1.07` or `2.10`
2. What you did, step by step, and what you saw. Copy messages exactly, or send a photo
3. What is plugged in: Expansion Unit, modules, cartridges
4. What you have tried

---

## What Has Been Tested

| How | What |
| :--- | :--- |
| **Seen in Mindset_Rust** | The logo without a disk on BIOS 1.07 and 2.10. On 1.07 also `Power Fail`, `Not a system disk`, `System ROM Test Failed` with a changed ROM, `Disk error reading drive B` without a disk, `Bad command or file name`, and the DOS disk that changes to `C:` |
| **From our other pages** | Everything else. Each of them says how it was tested |
| **General knowledge** | Checking cables, ports and volume |
| **Not tested** | A real Mindset |

## See Also

- [Repair Guide](repair-guide.md)
- [Emulator Guide](emulator-guide.md)
- [PC Compatibility Guide](pc-compatibility.md)
- [Floppy Preservation Guide](floppy-preservation.md)
