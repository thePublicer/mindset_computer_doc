# Every Chip and What It Does

[← Back to README](../README.md)

This page lists the chips of a 1984 Mindset: the main board, the disk controller board in the Expansion Unit, both keyboards, the RS-232 module and the hard disk module. For each one it says what it does, and what probably goes wrong without it.

**Faster to search:** the [Chip Finder](https://thepublicer.github.io/mindset_computer_doc/tools/chipfinder.html) has the same lists in your browser. Type `U77`, `74LS244` or `sound`, or choose what is wrong.

> **Nobody has tried these faults on a real Mindset.** The numbers, types and connections come from [Mindset's drawings](schematics.md). The column "If it fails" is our conclusion from them. Use it to decide where to *measure* first, not what to buy.

Before you suspect a chip, do the [first ten minutes](repair-guide.md#the-first-ten-minutes) of the Repair Guide. Bad contacts and missing voltages are far more common than dead chips.

---

## What Is Wrong?

The likeliest suspect comes first. "Likeliest" is an opinion, too.

| What you see | Look at | Know this first |
| :--- | :--- | :--- |
| **The computer does not switch on** | Main board: `U17`, `U15`, `U61`, `U18`, `Q3`, `K1` | Check the voltages at J8 first. U17 switches the relay, so it must run before anything else does. |
| **All three picture outputs are dark** | Main board: `U43`, `U42`, `U78`, `U59`, `U60`, `U35`, `U36`, `U37`, `U38`, `U72`, `U77`, `U58`, `U34`, `Y4` | The manual replaces U43, U42 and U78, in this order. Try the sockets and the first 32 KB of memory before. |
| **Only the RGB monitor is dark or has wrong colors** | Main board: `U39`, `U52` | The computer works. Check the cable and the monitor. |
| **Only composite and TV are dark or have wrong colors** | Main board: `U41`, `U40`, `U53`, `U70`, `Q2` | The computer works, and RGB is fine. |
| **Only the TV is dark** | Main board: `RFM1`, `Q1` | Check the channel switch on the back. |
| **Stripes, wrong dots, or one plain color** | Main board: `U63`, `U64`, `U65`, `U66`, `U67`, `U75`, `U22`, `U31`, `U44`, `U54`, `U42` | Or it says Display RAM Test Failed. One bad chip changes the same bits everywhere. |
| **It hangs when something is drawn** | Main board: `U43`, `U23`, `U24`, `U25`, `U13`, `U7` | The processor and both graphics chips share the video memory. |
| **No sound, or distorted sound** | Main board: `U16`, `Y2`, `U8`, `U9`, `U1` | If the beeper works, the computer is fine. Check the sound cable, too: the TV output has the same sound. |
| **No beep** | Main board: `U14`, `U17` | The beeper does not use the sound chip. |
| **Keyboard dead or wrong letters** | Keyboard -001: `U5`, `U2`, `Q1`, `Y1`. Keyboard -004: `U3`, `U2`, `VR1`, `Y1`, `U6`. Main board: `U17`, `U33`, `U56` | Unplug mouse and joystick, and try the cable. |
| **Mouse or joystick dead** | Keyboard -001: `U4`, `U8`, `U6`. Keyboard -004: `U5`, `U7`, `U4` | Try the other socket. If that one works, it is the receiver of the first. |
| **Settings and time are lost** | Main board: `U17` | Does the power cord stay in? The settings live in U17. |
| **Cartridges fail** | Main board: `U34`, `U26`, `U57`, `U15` | Clean the contacts, and try the other slot. |
| **Expansion RAM Test Failed** | Disk controller board: `U7`, `U8`, `U12`, `U11`, `U37`, `U23`, `U22`, `U5`, `U6`, `U74`. Main board: `U21`, `U30` | Our hardware tester names the bad memory chip. If it names many, look for a bad contact, then at these. |
| **No disk works** | Disk controller board: `U24`, `U52`, `U53`, `U72`, `U58`, `U93`, `U76`, `U8`. Main board: `U28`, `U76`, `U71`, `U21` | Try another disk, clean the heads, and check cables P2 to P5. |
| **The drives turn, but nothing can be read** | Disk controller board: `U18`, `U19`, `U20`, `U70`, `U48`, `U50`, `U2`, `U24`, `U86` | Try another disk, and clean the heads. |
| **Only drive A fails** | Disk controller board: `U69`, `U49`, `U35`, `U2` | Swap the cables of the drives. If the fault stays with the cable, it is the board. |
| **Only drive B fails** | Disk controller board: `U98`, `U97`, `U2` | Swap the cables of the drives. If the fault stays with the cable, it is the board. |
| **Disks can be read but not written** | Disk controller board: `U67`, `U68`, `U49`, `U97`, `U35`, `U24` | Is the notch of the disk open? |
| **PC programs fail, Mindset programs work** | Main board: `U68`, `U71`. Disk controller board: `U56`, `U57`, `U25`, `U26`, `U38`, `U39`, `U88`, `U89`, `U90`, `U91`, `U87`, `U51`, `U3` | Many PC programs fail on a good Mindset, too. Try one that is known to work. |
| **No module is found** | Main board: `U28`, `U76`, `U21`, `U51`, `U77`, `U29`. RS-232 module: `U6`, `U7`. Hard disk module: `U14`, `U15`, `U1`, `U6` | Try another slot, and clean the contacts. |
| **The serial port sends or receives nothing** | RS-232 module: `U4`, `U1`, `U3`, `U5` | Check the cable first. |

---

## Main board

Drawing 100062-004. `U27` and `U82` exist, but the scans do not show them: some sheets are cut off at the edge. The drawings were [changed by hand](mindset-ii.md#a-schematic-changed-by-hand) for more video memory. This table shows the state before, so it fits the first Mindset.

\* In a socket in 1984. `U16`, `U17` and `U23` have a program inside, so a new, empty one does nothing. `U42` and `U43` were made by Mindset and are not sold.

| Chip | Type | What it does | If it fails | Drawing |
| :---: | :--- | :--- | :--- | :--- |
| `U1` | LM358 | Amplifies and filters the sound | No sound, or very quiet or distorted sound | `cpu_06` |
| `U2` | 74LS112 | Timing of the video memory: row and column | Dark or broken picture, Display RAM Test Failed | `cpu_10` |
| `U3` | 74LS112 | End of a video memory cycle, and a wait state for the graphics ports | Dark or broken picture | `cpu_10`, `cpu_11` |
| `U4` | 74LS112 | Timing of the main memory | Dark screen | `cpu_03` |
| `U5` | 74LS112 | Timing of the main memory: row and column | Dark screen, System RAM Test Failed | `cpu_03` |
| `U6` | 74LS08 | Combines requests for the main memory | Dark screen | `cpu_03` |
| `U7` | 74LS195 | Tells the processor when the graphics side has answered | Dark screen: the processor waits forever | `cpu_11` |
| `U8` | DAC-08 | Turns the sound chip's numbers into a voltage | No sound, or distorted sound | `cpu_06` |
| `U9` | DAC-08 | A second converter. It seems to set the volume of U8 | No sound, or always the same volume | `cpu_06` |
| `U10` | 74LS32 | Timing of the main memory, and switches on the data lines of the modules | Dark screen. Or no module and no Expansion Unit | `cpu_03`, `cpu_07` |
| `U11` | 74LS10 | Video memory requests, and the data lines of the modules | Dark or broken picture. Or no module and no Expansion Unit | `cpu_07`, `cpu_10` |
| `U12` | 74F00 | Row signal of the video memory, and requests for the main memory | Dark screen | `cpu_03`, `cpu_10` |
| `U13` | 74LS112 | Asks for the graphics bus, and hands the processor's bus to the graphics chip | Dark screen, or it hangs when something is drawn | `cpu_12` |
| `U14` | 74LS04 | Inverters: beeper, video memory, graphics bus | No beep. Or a dark screen | `cpu_02`, `cpu_06`, `cpu_24` |
| `U15` | 74LS74 | Halves the picture clock for U17, and a wait state for cartridges | The computer does not switch on | `cpu_24` |
| `U16` | 8042\* | Sound chip, with its own program inside | No sound. The beeper still works | `cpu_06` |
| `U17` | 8042\* | System MCU: keyboard, clock, settings, lights, power | The computer does not switch on. Keyboard dead. Settings forgotten | `cpu_06` |
| `U18` | 74LS367 | Clock for U17, green and yellow light, power relay | The computer does not switch on. Green or yellow light dead | `cpu_06` |
| `U19` | 74F74 | Column signal of the video memory while the display chip reads | Broken picture | `cpu_16` |
| `U20` | 74LS155 | Chooses between the graphics chip, display chip, System MCU and sound chip | Dark screen, or keyboard and sound dead | `cpu_23` |
| `U21` | 74LS245 | Data lines 0 to 7 of the modules and the Expansion Unit | No module found, no disk, Expansion RAM Test Failed | `cpu_07` |
| `U22` | 74LS245 | Data lines 0 to 7 between processor and video memory | Stripes in the picture, Display RAM Test Failed | `cpu_02` |
| `U23` | PAL10H8 | Decides who gets the video memory next. A programmed chip | Dark screen, or it hangs when something is drawn | `cpu_12` |
| `U24` | 74LS279 | Remembers who has the video memory | Dark screen, or it hangs when something is drawn | `cpu_02`, `cpu_12` |
| `U25` | 74LS00 | Timing for U24 and U7 | Dark screen, or it hangs when something is drawn | `cpu_11`, `cpu_12` |
| `U26` | 74LS21 | Notices that a cartridge is used | Cartridges fail | `cpu_23` |
| `U28` | 74LS138 | Chooses a module slot or the floppy controller | No module found, no disk | `cpu_23` |
| `U29` | 74LS11 | Ready signal of the processor, auxiliary input, data lines of the modules | Dark screen. Or no module | `cpu_05`, `cpu_06`, `cpu_07` |
| `U30` | 74LS245 | Data lines 8 to 15 of the Expansion Unit | Expansion RAM Test Failed, no disk | `cpu_07` |
| `U31` | 74LS245 | Data lines 8 to 15 between processor and video memory | Stripes in the picture, Display RAM Test Failed | `cpu_02` |
| `U32` | 74LS367 | Address lines 16 to 19 between processor and graphics chip | Graphics Coprocessor Test Failed, or a dark screen | `cpu_02` |
| `U33` | 74LS00 | Data of the keyboard, and data lines of the video memory | Keyboard dead. Or a dark screen | `cpu_02`, `cpu_06` |
| `U34` | 74LS138 | Chooses the BIOS chips or a cartridge | Dark screen, or cartridges fail | `cpu_23` |
| `U35` | 4416 | First 32 KB of main memory, odd addresses | Dark screen, System RAM Test Failed | `cpu_14` |
| `U36` | 4416 | First 32 KB of main memory, odd addresses | Dark screen, System RAM Test Failed | `cpu_14` |
| `U37` | 4416 | First 32 KB of main memory, even addresses | Dark screen, System RAM Test Failed | `cpu_14` |
| `U38` | 4416 | First 32 KB of main memory, even addresses | Dark screen, System RAM Test Failed | `cpu_14` |
| `U39` | 74LS244 | Sends the picture to the RGB monitor | RGB monitor dark or in wrong colors, while a TV is fine | `cpu_09` |
| `U40` | LM1889 | Makes the color signal for the composite output and the TV | Composite and TV without color or dark, while RGB is fine | `cpu_09` |
| `U41` | LM1886 | Turns the color numbers into voltages for U40 | Composite and TV in wrong colors or dark, while RGB is fine | `cpu_09` |
| `U42` | Mindset\* | Display chip (VDP). The drawings call it Read Processor | Dark screen, Display Processor Test Failed | `cpu_09` |
| `U43` | Mindset\* | Graphics chip (GCP). The drawings call it RHB | Dark screen, Graphics Coprocessor Test Failed | `cpu_13` |
| `U44` | 74LS373 | Address lines 8 to 15 of the video memory | Broken picture, Display RAM Test Failed | `cpu_11` |
| `U45` | 74LS245 | Address lines 8 to 15 between processor and graphics bus | Dark or broken picture | `cpu_02` |
| `U46` | 74F32 | Row and column signals of the main memory, data lines of the video memory | Dark screen | `cpu_02`, `cpu_03`, `cpu_14` |
| `U47` | 74F00 | Long reset, address line 19, bus handover | Dark screen | `cpu_06`, `cpu_12`, `cpu_24` |
| `U48` | 74LS138 | Recognizes the first 32 KB | Dark screen, System RAM Test Failed | `cpu_14` |
| `U49` | 74LS158 | Address lines of the main memory | Dark screen, System RAM Test Failed | `cpu_14` |
| `U50` | 74LS158 | Address lines of the main memory | Dark screen, System RAM Test Failed | `cpu_14` |
| `U51` | 74LS32 | Write signals of the main memory, and the signal that asks modules for their number | Dark screen. Or no module found | `cpu_06`, `cpu_14` |
| `U52` | 74F04 | Picture clock, sync for RGB, auxiliary output | Dark screen, or a rolling RGB picture | `cpu_06`, `cpu_09`, `cpu_24` |
| `U53` | 74LS74 | Color clock of the composite output and the TV | Composite and TV without color, while RGB is fine | `cpu_09` |
| `U54` | 74LS373 | Address lines 0 to 7 of the video memory | Broken picture, Display RAM Test Failed | `cpu_11` |
| `U55` | 74LS245 | Address lines 0 to 7 between processor and graphics bus | Dark or broken picture | `cpu_02` |
| `U56` | 74LS00 | Interrupt of keyboard and graphics chip, timing of the main memory | Dark screen. Or keyboard dead | `cpu_03`, `cpu_05`, `cpu_24` |
| `U57` | 74LS32 | Ready signal for cartridges, timing of the main memory | Cartridges fail, or a dark screen | `cpu_11`, `cpu_14`, `cpu_24` |
| `U58` | 74LS08 | Selects the BIOS chips and the video memory | Dark screen | `cpu_02`, `cpu_05`, `cpu_11`, `cpu_23` |
| `U59` | EPROM\* | BIOS, high half | Dark screen, System ROM Test Failed | `cpu_01` |
| `U60` | EPROM\* | BIOS, low half | Dark screen, System ROM Test Failed | `cpu_01` |
| `U61` | 14.31818 MHz | Oscillator for the picture and for U17 | The computer does not switch on | `cpu_24` |
| `U62` | 74F74 | Synchronizes with an outside picture | The picture cannot be mixed with a video | `cpu_09` |
| `U63` | 4416 | Video memory, even addresses | Wrong dots or stripes, Display RAM Test Failed | `cpu_16` |
| `U64` | 4416 | Video memory, even addresses | Wrong dots or stripes, Display RAM Test Failed | `cpu_16` |
| `U65` | 4416 | Video memory, odd addresses | Wrong dots or stripes, Display RAM Test Failed | `cpu_16` |
| `U66` | 4416 | Video memory, odd addresses | Wrong dots or stripes, Display RAM Test Failed | `cpu_16` |
| `U67` | 74LS158 | Address lines of the video memory | Broken picture, Display RAM Test Failed | `cpu_16` |
| `U68` | 74LS32 | Write signals of the video memory. Notices access to a PC port | Broken picture. Or PC programs fail | `cpu_05`, `cpu_16` |
| `U69` | 74F32 | Write and column signals of both memories | Dark screen, or a broken picture | `cpu_03`, `cpu_10`, `cpu_16` |
| `U70` | 74LS74 | Switches the color off on the composite output | Composite and TV stay gray, or have color fringes | `cpu_09` |
| `U71` | 74LS08 | Raises the interrupt for PC ports, asks for floppy data, timing of the video memory | Broken picture. Or no disk, or PC programs fail | `cpu_05`, `cpu_07`, `cpu_16` |
| `U72` | 74LS367 | System clock for the memories and graphics chips | Dark screen | `cpu_02`, `cpu_05`, `cpu_24` |
| `U73` | 74LS04 | Inverters: reset, interrupts of modules, graphics chip is busy | Dark screen. Or no disk | `cpu_02`, `cpu_05`, `cpu_07`, `cpu_24` |
| `U74` | 74LS241 | Read and write signals between processor and graphics chip | Dark screen, Graphics Coprocessor Test Failed | `cpu_02` |
| `U75` | 74LS158 | Address lines of the video memory | Broken picture, Display RAM Test Failed | `cpu_16` |
| `U76` | 74LS21 | Notices access to the ports of modules and floppy controller | No module found, no disk | `cpu_23` |
| `U77` | 74LS244 | Read and write signals for everything, clock and reset for the modules | Dark screen. Or no module and no Expansion Unit | `cpu_05`, `cpu_07` |
| `U78` | 80186\* | The processor, 6 MHz | Dark screen, System Timer or DMA Controller Test Failed | `cpu_05` |
| `U79` | 74LS373 | Address lines 16 to 19 | Dark screen | `cpu_05` |
| `U80` | 74LS373 | Address lines 8 to 15 | Dark screen | `cpu_05` |
| `U81` | 74LS373 | Address lines 0 to 7 | Dark screen | `cpu_05` |
| `Y2` | 12 MHz | Crystal of the sound chip | No sound. The beeper still works | `cpu_06` |
| `Y4` | 12 MHz | Crystal of the processor | Dark screen | `cpu_05` |
| `K1` | Relay | Switches 5 V and 12 V on | The computer does not switch on | `cpu_06` |
| `Q3` | 2N2222 | Transistor that drives the relay | The computer does not switch on | `cpu_06` |
| `Q1` | 2N4124 | Picture for the TV output | TV dark, while composite is fine | `cpu_09` |
| `Q2` | 2N4124 | Picture for the composite output and the TV | Composite and TV dark, while RGB is fine | `cpu_09` |
| `RFM1` | UM-1285-8 | TV modulator, a metal box | TV dark or without sound, while composite is fine | `cpu_09` |

## Disk controller board

This board sits in the Expansion Unit, the upper box. **It has other chips with the same numbers as the main board.** `U24` is the floppy controller here, and something else below.

Two sheets of its drawings are missing from the set, those with the memory. So `U1`, `U9`, `U10`, `U13`–`U17`, `U21`, `U95` and `U96` are not in this table: we do not know what they are, or whether they all exist. The memory chips come from the [Service Manual](repair-guide.md#with-our-hardware-tester).

\* In a socket. That is `U24`, and the memory above `20000`.

| Chip | Type | What it does | If it fails | Drawing |
| :---: | :--- | :--- | :--- | :--- |
| `U2` | 7414 | Receives the signals of both drives: data, index, track 0, write protect | Disks cannot be read | `cpu_21`, `cpu_22` |
| `U3` | 74LS33 | Interrupt of the floppy controller and of the PC port circuit | No disk, or PC programs fail | `cpu_22` |
| `U4` | 74LS28 | Reset, and tells U24 that the transfer is over | No disk | `cpu_17`, `cpu_20` |
| `U5` | 74F08 | Read and write signals from the lower box | Expansion RAM Test Failed, no disk | `cpu_17`, `expansion_08` |
| `U6` | 74F08 | Clock and start signal from the lower box | Expansion RAM Test Failed | `cpu_17` |
| `U7` | 74LS245 | Data lines 8 to 15 from the lower box | Expansion RAM Test Failed | `cpu_19` |
| `U8` | 74LS245 | Data lines 0 to 7 from the lower box | Expansion RAM Test Failed, no disk | `cpu_19` |
| `U11` | 74F32 | Write timing of the memory | Expansion RAM Test Failed | `cpu_17` |
| `U12` | 74F32 | Row and write signals of the memory | Expansion RAM Test Failed | `cpu_17` |
| `U18` | MC4024 | Oscillator that follows the speed of the disk | Disks cannot be read | `expansion_06` |
| `U19` | MC4044 | Compares that oscillator with the data from the disk | Disks cannot be read | `expansion_06` |
| `U20` | 74LS123 | Pulses for the data from the disk | Disks cannot be read | `expansion_06` |
| `U22` | 74LS00 | Timing of the memory | Expansion RAM Test Failed | `cpu_17` |
| `U23` | 74LS112 | Timing of the memory | Expansion RAM Test Failed | `cpu_17` |
| `U24` | 8272\* | Floppy controller | No disk | `cpu_20` |
| `U25` | 74LS374 | Remembers the data for a PC port, bits 0 to 7 | PC programs fail | `expansion_04` |
| `U26` | 74LS374 | Remembers the number of a PC port, bits 0 to 7 | PC programs fail | `expansion_03` |
| `U27` | 74LS193 | Counts the bytes of a transfer | Disks cannot be read | `cpu_19` |
| `U28` | 4416\* | Memory 38000–3FFFF, bits 12 to 15 | Expansion RAM Test Failed, or too little memory | – |
| `U29` | 4416\* | Memory 30000–37FFF, bits 12 to 15 | Expansion RAM Test Failed, or too little memory | – |
| `U30` | 4416\* | Memory 28000–2FFFF, bits 12 to 15 | Expansion RAM Test Failed, or too little memory | – |
| `U31` | 4416\* | Memory 20000–27FFF, bits 12 to 15 | Expansion RAM Test Failed, or too little memory | – |
| `U32` | 4416 | Memory 18000–1FFFF, bits 12 to 15 | Expansion RAM Test Failed, or too little memory | – |
| `U33` | 4416 | Memory 10000–17FFF, bits 12 to 15 | Expansion RAM Test Failed, or too little memory | – |
| `U34` | 4416 | Memory 08000–0FFFF, bits 12 to 15 | Expansion RAM Test Failed, or too little memory | – |
| `U35` | 7406 | Write signal for drive A, and the ready signal of the PC port circuit | Drive A cannot write, or PC programs fail | `cpu_21`, `expansion_08` |
| `U36` | 74LS32 | Joins the data of both drives, timing of the memory | Disks cannot be read. Or Expansion RAM Test Failed | `cpu_17`, `cpu_22`, `expansion_06`, `expansion_08` |
| `U37` | 74LS112 | Timing of the memory: row and column | Expansion RAM Test Failed | `cpu_17` |
| `U38` | 74LS374 | Remembers the data for a PC port, bits 8 to 15 | PC programs fail | `expansion_04` |
| `U39` | 74LS374 | Remembers the number of a PC port, bits 8 to 14, and read or write | PC programs fail | `expansion_03` |
| `U40` | 74LS193 | Counts the bytes of a transfer | Disks cannot be read | `cpu_19` |
| `U41` | 4416\* | Memory 38000–3FFFF, bits 8 to 11 | Expansion RAM Test Failed, or too little memory | – |
| `U42` | 4416\* | Memory 30000–37FFF, bits 8 to 11 | Expansion RAM Test Failed, or too little memory | – |
| `U43` | 4416\* | Memory 28000–2FFFF, bits 8 to 11 | Expansion RAM Test Failed, or too little memory | – |
| `U44` | 4416\* | Memory 20000–27FFF, bits 8 to 11 | Expansion RAM Test Failed, or too little memory | – |
| `U45` | 4416 | Memory 18000–1FFFF, bits 8 to 11 | Expansion RAM Test Failed, or too little memory | – |
| `U46` | 4416 | Memory 10000–17FFF, bits 8 to 11 | Expansion RAM Test Failed, or too little memory | – |
| `U47` | 4416 | Memory 08000–0FFFF, bits 8 to 11 | Expansion RAM Test Failed, or too little memory | – |
| `U48` | 74S74 | Interrupt of the floppy controller, clock of the data from the disk | No disk | `cpu_22`, `expansion_06` |
| `U49` | 7438 | Sends direction, step, data and head to drive A | Drive A dead, while drive B works | `cpu_21` |
| `U50` | 74LS109 | Clock for the circuit that follows the disk's speed | Disks cannot be read | `expansion_06` |
| `U51` | 74LS00 | Ready signal of the PC port circuit, direction of the data lines | PC programs fail. Or Expansion RAM Test Failed | `cpu_18`, `expansion_08` |
| `U52` | 16 MHz | Oscillator of the floppy controller | No disk | `cpu_18` |
| `U53` | 74LS109 | Halves the 16 MHz, and makes the write clock | No disk | `cpu_18` |
| `U54` | 74LS08 | Step signal and track 0, data from U86 | No disk: the head does not find track 0 | `cpu_20`, `expansion_05` |
| `U55` | 74LS32 | Decodes access to floppy and memory | No disk. Or Expansion RAM Test Failed | `cpu_18`, `cpu_20` |
| `U56` | 74LS32 | Notices access to a PC port | PC programs fail | `expansion_04` |
| `U57` | 74LS32 | Gives the remembered port number and data to the processor | PC programs fail | `expansion_03`, `expansion_04`, `expansion_08` |
| `U58` | 74LS138 | Decoder of the ports 8040 to 805C | No disk, or PC programs fail | `expansion_08` |
| `U59` | 74LS193 | Counts the bytes of a transfer | Disks cannot be read | `cpu_19` |
| `U60` | 4416\* | Memory 38000–3FFFF, bits 4 to 7 | Expansion RAM Test Failed, or too little memory | – |
| `U61` | 4416\* | Memory 30000–37FFF, bits 4 to 7 | Expansion RAM Test Failed, or too little memory | – |
| `U62` | 4416\* | Memory 28000–2FFFF, bits 4 to 7 | Expansion RAM Test Failed, or too little memory | – |
| `U63` | 4416\* | Memory 20000–27FFF, bits 4 to 7 | Expansion RAM Test Failed, or too little memory | – |
| `U64` | 4416 | Memory 18000–1FFFF, bits 4 to 7 | Expansion RAM Test Failed, or too little memory | – |
| `U65` | 4416 | Memory 10000–17FFF, bits 4 to 7 | Expansion RAM Test Failed, or too little memory | – |
| `U66` | 4416 | Memory 08000–0FFFF, bits 4 to 7 | Expansion RAM Test Failed, or too little memory | – |
| `U67` | 74LS175 | Shifts the data a little when it is written | Disks cannot be written | `cpu_21` |
| `U68` | 74LS153 | Chooses how much U67 shifts | Disks cannot be written | `cpu_21` |
| `U69` | 7438 | Motor and selection of drive A, and its light | Drive A dead, while drive B works | `cpu_21` |
| `U70` | 74S74 | Data from the disk | Disks cannot be read | `expansion_06` |
| `U71` | 74LS04 | Inverters: reset, clocks, PC port circuit | No disk, or PC programs fail | `cpu_17`, `expansion_05`, `expansion_06`, `expansion_08` |
| `U72` | 74LS93 | Divides the clock of the floppy controller | No disk | `cpu_18` |
| `U73` | 74LS175 | Delays the request for the next byte | Disks cannot be read | `cpu_20` |
| `U74` | 74F138 | Tells memory and port access apart | Expansion RAM Test Failed, no disk | `cpu_18` |
| `U75` | 74LS08 | Switches the data lines on | Expansion RAM Test Failed, no disk | `cpu_18`, `expansion_06` |
| `U76` | 74LS32 | Selects the floppy controller and the PC port circuit | No disk, or PC programs fail | `expansion_04`, `expansion_08` |
| `U77` | 74LS32 | Loads and counts the transfer counter, switches motors | No disk | `cpu_19`, `expansion_07`, `expansion_08` |
| `U78` | 74LS193 | Counts the bytes of a transfer | Disks cannot be read | `cpu_19` |
| `U79` | 4416\* | Memory 38000–3FFFF, bits 0 to 3 | Expansion RAM Test Failed, or too little memory | – |
| `U80` | 4416\* | Memory 30000–37FFF, bits 0 to 3 | Expansion RAM Test Failed, or too little memory | – |
| `U81` | 4416\* | Memory 28000–2FFFF, bits 0 to 3 | Expansion RAM Test Failed, or too little memory | – |
| `U82` | 4416\* | Memory 20000–27FFF, bits 0 to 3 | Expansion RAM Test Failed, or too little memory | – |
| `U83` | 4416 | Memory 18000–1FFFF, bits 0 to 3 | Expansion RAM Test Failed, or too little memory | – |
| `U84` | 4416 | Memory 10000–17FFF, bits 0 to 3 | Expansion RAM Test Failed, or too little memory | – |
| `U85` | 4416 | Memory 08000–0FFFF, bits 0 to 3 | Expansion RAM Test Failed, or too little memory | – |
| `U86` | FDC9216 | A second, simpler circuit for the data from the disk. Two jumpers choose between it and U18 to U20 | Disks cannot be read, if the jumpers choose it | `expansion_05` |
| `U87` | 74LS08 | Order of events in the PC port circuit | PC programs fail | `expansion_06`, `expansion_07` |
| `U88` | 74LS112 | Order of events in the PC port circuit | PC programs fail | `expansion_07` |
| `U89` | 74LS112 | Order of events in the PC port circuit | PC programs fail | `expansion_07` |
| `U90` | 74LS112 | Switches the PC port circuit on and off | PC programs fail | `expansion_07` |
| `U91` | 74LS08 | Interrupt of the PC port circuit, end of a floppy transfer | PC programs fail, or no disk | `cpu_20`, `expansion_07` |
| `U92` | 74LS74 | Remembers the request for the next byte | Disks cannot be read | `cpu_20` |
| `U93` | 74LS74 | Remembers which drive and motor are on | Both drives stay off | `cpu_21` |
| `U94` | 74LS74 | End of a transfer, reset of the floppy controller | No disk | `cpu_19`, `expansion_08` |
| `U97` | 7438 | Sends step, data, write and head to drive B | Drive B dead, while drive A works | `cpu_22` |
| `U98` | 7438 | Motor, selection, direction and light of drive B | Drive B dead, while drive A works | `cpu_22` |

## Keyboard 100064-001

Drawing 100064-001. `U1`, `U3`, `U7` and `U9` are packs of resistors.

| Chip | Type | What it does | If it fails | Drawing |
| :---: | :--- | :--- | :--- | :--- |
| `U2` | 74LS37 | Sends the data to the computer | Keyboard dead | `keyboard_01` |
| `U4` | 4503 | Receives the joystick or mouse in socket J1 | That joystick or mouse dead, or wrong letters | `keyboard_01` |
| `U5` | 8749 or 80C49 | The keyboard's own processor, with its program inside | Keyboard dead, wrong letters | `keyboard_01` |
| `U6` | 4069 | Signals to both sockets | Mice and touch tablets dead | `keyboard_01` |
| `U8` | 4503 | Receives the joystick or mouse in socket J2 | That joystick or mouse dead, or wrong letters | `keyboard_01` |
| `Q1` | TIP29 | Makes 5 V out of the 12 V from the computer | Keyboard dead | `keyboard_01` |
| `Y1` | 6 MHz | Crystal of the processor | Keyboard dead | `keyboard_01` |

## Keyboard 100064-004

Drawing 100064-004. The parts have other numbers here: **the processor is `U3`, not `U5`**. `U1`, `U8`, `U9` and `U10` are packs of resistors.

| Chip | Type | What it does | If it fails | Drawing |
| :---: | :--- | :--- | :--- | :--- |
| `U2` | 74LS37 | Sends the data to the computer | Keyboard dead | `keyboard_02` |
| `U3` | 8749 or 80C49 | The keyboard's own processor, with its program inside | Keyboard dead, wrong letters | `keyboard_02` |
| `U4` | 4069 | Signals to both sockets | Mice and touch tablets dead | `keyboard_02` |
| `U5` | 4503 | Receives the joystick or mouse in socket J1 | That joystick or mouse dead, or wrong letters | `keyboard_02` |
| `U6` | 4503 | Receives the keys | Keyboard dead, wrong letters | `keyboard_02` |
| `U7` | 4503 | Receives the joystick or mouse in socket J2 | That joystick or mouse dead, or wrong letters | `keyboard_02` |
| `VR1` | 78M05 or 78L05 | Makes 5 V out of the 12 V from the computer | Keyboard dead | `keyboard_02` |
| `Y1` | 6 MHz | Crystal of the processor | Keyboard dead | `keyboard_02` |

## RS-232 module

Drawing 100107-001. The numbers start again on every module.

| Chip | Type | What it does | If it fails | Drawing |
| :---: | :--- | :--- | :--- | :--- |
| `U1` | 1488 | Sends to the cable | Sends nothing | `rs232_01` |
| `U2` | 1489 | Receives the control lines of the cable | Does not notice the other side | `rs232_01` |
| `U3` | 1489 | Receives the data of the cable | Receives nothing | `rs232_01` |
| `U4` | INS8250 | The serial port itself | Sends and receives nothing | `rs232_01` |
| `U5` | 74LS00 | Clock, reset and interrupt | Sends and receives nothing | `rs232_01` |
| `U6` | 74LS125 | The module's number, and its interrupt | Module not found | `rs232_01` |
| `U7` | 74LS138 | Tells the module's number and its registers apart | Module not found | `rs232_01` |

## Hard disk module

`U3` is a pack of resistors.

| Chip | Type | What it does | If it fails | Drawing |
| :---: | :--- | :--- | :--- | :--- |
| `U1` | 74LS244 | Three switches with the module's setting, and the state of the disk | Hard disk not found | `sasi_01` |
| `U2` | 74LS240 | Sends data to the disk's controller | Hard disk fails | `sasi_01` |
| `U4` | 7406 | Sends the control signals | Hard disk fails | `sasi_01` |
| `U5` | 74LS74 | Timing of the selection | Hard disk fails | `sasi_01` |
| `U6` | 74LS125 | Interrupt, and two signals from the disk | Hard disk not found | `sasi_01` |
| `U7` | 74LS02 | Timing of the answers | Hard disk fails | `sasi_01` |
| `U8` | 74LS74 | Interrupt | Hard disk fails | `sasi_01` |
| `U9` | 74LS240 | Receives data from the disk's controller | Hard disk fails | `sasi_01` |
| `U10` | 74LS373 | Remembers the data for the disk | Hard disk fails | `sasi_01` |
| `U11` | 74LS14 | Cleans the signals from the cable | Hard disk fails | `sasi_01` |
| `U12` | 74LS00 | Reset, and direction of the data | Hard disk fails | `sasi_01` |
| `U13` | 74LS74 | Acknowledges each byte | Hard disk fails | `sasi_01` |
| `U14` | 74LS139 | Decoder of the module's registers | Hard disk not found | `sasi_01` |
| `U15` | 74LS32 | Decoder of the module's registers | Hard disk not found | `sasi_01` |
| `U16` | 74LS164 | Limits how long the processor waits | Hard disk fails | `sasi_01` |

---

## Buying a Replacement

- **`74LS…`, `74F…`, `74S…`** are standard parts that are still sold. Stay with the same letters: `F` and `S` are faster, and the drawings ask for them where time is short.
- **`4416`** is memory of 16K × 4 bits. Mindset used `4416-20` (200 ns) as main memory and the faster `4416-15` (150 ns) as video memory. A faster one also works.
- **`8042`, `8749`, the EPROMs and the `PAL10H8`** need their contents. The programs of the first three are [preserved](resources-and-preservation.md). We know of no copy of the PAL's contents.

---

## What Has Been Checked

| Checked | How |
| :--- | :--- |
| Numbers, types and jobs | Read from all the drawings that show chips. A few letters are faint, so please look at the chip itself, too |
| The two sources agree | The memory chips in the Service Manual have exactly numbers that the drawings do not use |
| **The faults** | **Not tried.** Only for the memory chips and the BIOS did we [try faults in an emulator](repair-guide.md#what-has-been-tested) |

## See Also

- [Repair Guide](repair-guide.md)
- [Reading the Schematics](schematics.md)
- [Hardware tester](../tools/guides/bios-and-testing.md#hardware-tester)
- [Resources, ROMs & Preservation](resources-and-preservation.md)
