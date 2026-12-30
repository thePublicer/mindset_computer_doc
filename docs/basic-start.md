# Start Here: BASIC on the Mindset

[← Back to README](../README.md)

The Mindset has its own BASIC, with commands for sprites, collisions and four-voice music. It is the easiest way to write a program for this computer. There are many pages about it here. This one tells you which to read, and in which order.

---

## What You Need

| | |
| :--- | :--- |
| **A Mindset, or an emulator** | The [Mindset Emulator](https://thepublicer.github.io/mindset_computer_doc/tools/emulator.html) runs in your browser. It needs a ROM file ([which one](emulator-guide.md#the-roms)) |
| **MS-DOS and the Mindset's BASIC disk** | We cannot give you these. BASIC starts only from its original disk, or from an `.IMD` image of it with all 41 tracks ([why](basic-guide.md#starting)) |
| **The [BASIC Editor](https://thepublicer.github.io/mindset_computer_doc/tools/basiceditor.html)** | Write programs in your browser. It finds many mistakes while you type, and puts your program on a disk image |

No BASIC disk? You can still write programs and let the editor check them, but not run them.

---

## Learn It

| Step | Page | You learn |
| :---: | :--- | :--- |
| 1 | [Your First BASIC Game: Wallball](basic-game.md) | The editor, a moving ball, a paddle, score and sound |
| 2 | [Mindset BASIC Guide](basic-guide.md) | What this BASIC can do that others cannot. Read what you need, and come back later |
| 3 | [Your Second BASIC Game: Dragon](second-basic-game.md) | Several enemies, music, a best score on the disk, and keeping BASIC fast |
| 4 | [Your Third BASIC Game: Swarm](third-basic-game.md) | Ten fast sprites at once |
| 5 | [Scrolling Levels in BASIC](basic-scrolling.md) | A level that is larger than the screen |
| 6 | [Your Fourth BASIC Game: Reef](fourth-basic-game.md) | A whole game that scrolls: a cave, pearls, and places to start again |

Never written a program at all? Start with step 1 all the same, and type it in piece by piece. Every step already runs.

---

## I Want to …

| … | Go to |
| :--- | :--- |
| play first | [The BASIC games disk](../tools/guides/programming.md#the-basic-games-disk): five games with a menu |
| copy a short piece of program | [BASIC Cookbook](basic-cookbook.md): a menu, big letters, a countdown, a high-score table and more. [Its disk](../tools/guides/programming.md#the-basic-cookbook-disk) has them all |
| show a photo or a drawing | [Pictures from a File](basic-guide.md#pictures-from-a-file), with the [Picture Converter](https://thepublicer.github.io/mindset_computer_doc/tools/pictures.html) |
| draw sprites | [Sprite Editor](https://thepublicer.github.io/mindset_computer_doc/tools/spriteeditor.html), then `For BASIC` |
| draw a level | [Level Editor](https://thepublicer.github.io/mindset_computer_doc/tools/leveleditor.html), then `For BASIC` |
| make music | [Music Guide](music-guide.md), with the [Sound Playground](https://thepublicer.github.io/mindset_computer_doc/tools/playground.html) |
| know why my program does not work | [Mistakes the editor finds](../tools/guides/programming.md#mistakes-it-finds), and *When It Goes Wrong* in each tutorial |
| read an old BASIC program | [BASIC programs](../tools/guides/programming.md#basic-programs): turn a `.BAS` file into text and back |
| start a program without BASIC | You need assembly or C for that: [Your First Game](first-game.md), or the [C Starter Kit](c-starter-kit.md) |

---

## Which Way to Move Things?

BASIC on the Mindset has four ways, and the right one saves a lot of trouble:

| Way | Good for | Not so good |
| :--- | :--- | :--- |
| [`OBJECT`](basic-guide.md) | One or two things that move by themselves, such as a ball. Nothing to load | Two or more make the program slow on a Mindset II |
| `PUT` | A thing that moves now and then, such as a piece on a board | It flickers when it moves fast |
| [Fast sprites](basic-guide.md#many-sprites-at-once) | Up to 32 things over a picture that stands still | Needs a file from the Sprite Editor |
| [A scrolling level](basic-scrolling.md) | Flying or walking through a large world | Needs a file from the Level Editor, and is the slowest |

---

All of this was tried in the emulator Mindset_Rust. The programs have not yet run on a real Mindset. If you have one, please [tell us](https://github.com/thePublicer/mindset_computer_doc/issues) how it goes.
