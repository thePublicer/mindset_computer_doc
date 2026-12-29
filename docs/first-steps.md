# First Steps: Play a Game, Then Make Something

[← Back to README](../README.md)

This page is for beginners. You play three small games on an emulated Mindset. Then you draw a face, add a tune, and put both on a cartridge of your own. You type no commands and write no program.

You need a computer with a web browser, and about half an hour.

---

## 1. Set Up the Emulator

An emulator is a program that pretends to be the old computer. We use [Mindset_Rust](https://github.com/thePublicer/Mindset_Rust/releases).

1. Download the package for your system: Mac, Windows or Linux.
2. Start it. The Mac and Windows warn you the first time, because the program is not signed. The `README.txt` in the package says what to do.
3. It asks for the **system ROM**, a file named `boot.rom`. That is the software inside a Mindset. Nobody can give it to you here, because it belongs to its makers. [The emulator guide](emulator-guide.md#the-roms) explains which files you need and how to join them.

When you see the Mindset's logo, it works.

> **In a hurry?** The [Mindset Emulator](https://thepublicer.github.io/mindset_computer_doc/tools/emulator.html) runs in your browser, and there is nothing to install. It needs the same ROM. Click **Open** next to *Cartridge 1* where this page says **Machine > Cartridge 1 > ROM**.

## 2. Play

1. Download [`games.bin`](https://github.com/thePublicer/mindset_computer_doc/releases/download/games-1.0/games.bin). It is a cartridge with three games.
2. In the emulator's menu, choose **Machine > Cartridge 1 > ROM** and pick the file. On Linux, click the right mouse button to get the menu, then choose *Machine, hard disk, cartridges*.
3. Let the emulator restart the Mindset. A list of games appears.

Press `1`, `2` or `3`, then the space bar to start.

| Game | What to do | Keys |
| :--- | :--- | :--- |
| **Star Catcher** | Catch the stars in your basket | Left and right arrow |
| **Gem Cave** | Collect ten gems, then leave through the door | Left and right arrow, space bar to jump |
| **Reef Run** | Swim home. Collect pearls and avoid the animals | All four arrows |

Press an arrow **once** to start moving. Any other key stops. That feels strange at first, but the Mindset's keyboard only tells a program that a key went down, not that it came up. A joystick or game controller works better.

`Esc` goes back to the list.

> **Do you have a real Mindset?** The [download page](https://github.com/thePublicer/mindset_computer_doc/releases/tag/games-1.0) also has the games as a floppy image that starts by itself. [Here is how to write one to a floppy](real-mindset-testing.md#2-make-the-test-disk). Nobody has tried them on a real machine yet, so please [tell us](https://github.com/thePublicer/mindset_computer_doc/issues) what happens.

## 3. Draw a Face

Open the [Sprite Editor](https://thepublicer.github.io/mindset_computer_doc/tools/spriteeditor.html). A *sprite* is a small picture that a program moves around.

![The Sprite Editor with a winking face](images/first-steps.png)

1. Click **New**, then **Make it**. You get an empty sprite of 16 by 16 dots.
2. Pick **yellow** under *Color*, choose **Rectangle**, and drag from near the top left to near the bottom right. That is the head.
3. Pick **black**, the first color of the second row. Drag two small rectangles for the eyes.
4. Choose **Line** and drag the mouth. With **Draw**, click a dot at each end, one row higher. Now it smiles.

If something goes wrong, click **Undo**.

### Make it wink

5. Click **Copy**. Now there are two pictures, and you are drawing on the second.
6. Pick **yellow** and **Rectangle** again, and cover the upper part of one eye.
7. Set *Pictures per second* to **2**, and *Movement* to **Bounces**.

The small screen at the right shows what it will look like. To keep it, write `face` as the *Name* and click **Save .COM**. A `.COM` file is a program for the Mindset. The editor has written it for you.

To see it on a Mindset at once, click **Try it**. The emulator opens in another tab. Click **Choose ROM** the first time, later only **Switch on**. Your drawing appears after the logo.

## 4. Add a Tune

Open the [Sound Playground](https://thepublicer.github.io/mindset_computer_doc/tools/playground.html).

1. Click **Song**. There is already one: the start of "Ode to Joy".
2. Click **Play** to hear it.
3. Change some notes, or click the piano keys to add your own. `C4` is a note, and `C4/2` is the same note twice as long.
4. Write `tune` as the *Name* and click **Save .COM**. **Try it** works here too.

## 5. Make Your Cartridge

Open the [Cartridge Builder](https://thepublicer.github.io/mindset_computer_doc/tools/cartbuilder.html).

1. Click **Add programs** and choose `face.com` and `tune.com`. They are where your browser puts its downloads.
2. The small screen shows your menu. You can change the names, and give the menu a title.
3. Click **Save .BIN**.
4. In the emulator, put `cart.bin` in Cartridge 1, as you did with the games. Or click **Try it** instead.

Press `1` for your face and `2` for your tune. Any key brings the menu back.

You have made something for a computer from 1984.

---

## If It Does Not Work

| What you see | What to do |
| :--- | :--- |
| The emulator asks for a ROM again | The file must have 38 KB (Mindset) or 70 KB (Mindset II). See [the ROMs](emulator-guide.md#the-roms) |
| The Mindset starts, but no menu appears | Choose **Machine > Restart to Apply Changes**. Then check that the file is still in Cartridge 1 |
| Only one program starts, without a menu | The cartridge has only one program. Add the other one and save again |
| The keys do nothing | Click in the emulator's window first |
| Your drawing is gone | The editor keeps it in the browser you drew it in. *Save project* makes a file you can open anywhere |

More: [Troubleshooting](troubleshooting.md).

---

## What Next?

| You want to | Go to |
| :--- | :--- |
| Change a photo into a Mindset picture | [Picture Converter](https://thepublicer.github.io/mindset_computer_doc/tools/pictures.html) |
| Use a floppy instead of a cartridge | [Disk Builder](https://thepublicer.github.io/mindset_computer_doc/tools/diskbuilder.html). You also need an MS-DOS disk: put it in drive A and yours in drive B, and type `B:FACE` |
| See all browser tools | [Start page](https://thepublicer.github.io/mindset_computer_doc/tools/start.html) |
| Write a program in an easy language | [Mindset BASIC Guide](basic-guide.md) |
| Write a small game in BASIC | [Your First BASIC Game](basic-game.md), in your web browser |
| Write a real game | [Your First Game](first-game.md), which makes Star Catcher. You learn some assembly language |
| Run old PC programs | [Running PC Software](running-pc-software.md) |

---

## What Has Been Tested

The **Try it** buttons were used in Chromium on a Mac ([details](emulator-guide.md#what-has-been-tested)). We went through steps 3 to 5 with the web pages in Chromium on a Mac. The files were handed from page to page by a script, not picked in a file window. The finished cartridge ran in Mindset_Rust on BIOS 1.07 and 2.10, and the face also started from a floppy with MS-DOS.

All three games were started from the cartridge and from the floppy image, on both BIOS versions, and `Esc` went back to the list. The names of the emulator's menus come from its source code. Windows, Linux, other browsers and a real Mindset were not tried.
