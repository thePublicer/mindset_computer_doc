# Cartridges

[← All tools](../README.md)

Programs that start without a disk, menus, speed tests and RAM cartridges. Run the commands in the `tools` folder.

```bash
./makecart.py build ode.com -o ode.bin
./makecart.py info ode.bin
./makecart.py split ode.bin -d eproms               # low and high EPROM files
```

The result starts by itself when the Mindset is switched on, in either slot. Try it with `mindset --bios boot.rom --cart1 ode.bin`. It works with the programs the other tools here write, and with your own `.COM` files up to about 63 KB.

- There is no DOS on a cartridge. The image includes a stand-in for the keyboard, text, interrupt vector, time and exit calls. `build` warns when a program seems to use others, such as opening files, but cannot spot every case.
- When the program ends, the Mindset goes on to the next cartridge or the disk. `--on-exit restart` starts the program again instead.
- `--wait-state` allows for slow EPROMs. See [below](#cartridge-speed) whether yours need it.

To build the real thing, see the [Cartridge Maker's Guide](../../docs/cartridge-guide.md).

For writing a program to put on one, see the tutorials [Your First Game](../../docs/first-game.md) and [Your Second Game](../../docs/second-game.md), or the [C Starter Kit](../../docs/c-starter-kit.md).

## Several programs on one cartridge

```bash
./makecart.py pack "Star Catcher=catch.com" "Ode to Joy=ode.com" photo.com -o games.bin
```

The Mindset then starts with a menu. Choose with the arrow keys and `Enter`, with a joystick and its button, or press the key in front of the name. When a program ends, the menu comes back. `Esc` in the menu goes on to the next cartridge or the disk.

- Write `Title=file.com` to choose the name in the menu, up to 32 characters. Without a title it is the name of the file.
- `--heading "My games"` changes the line above the menu.
- Up to 18 programs fit in the menu, and about 62 KB altogether on the cartridge. The tool picks the smallest EPROMs that are big enough.
- Every program must work [from a cartridge](#cartridges) by itself. A program that never ends keeps the machine until it is switched off.
- On a Mindset with only 32 KB of memory, programs up to about 25 KB run. For a bigger one the menu says `Needs the expansion unit's memory.`

The menu is [`examples/cartmenu.asm`](../examples/cartmenu.asm).

## The games of the tutorials

```bash
./makegames.py games
```

This builds [Star Catcher](../../docs/first-game.md), [Gem Cave](../../docs/second-game.md) and [Reef Run](../../docs/third-game.md) into a new folder: each as a `.com` and a cartridge, all three on one cartridge with a menu, and a floppy image that starts by itself. It needs Yasm or NASM. The finished files are on the [download page](https://github.com/thePublicer/mindset_computer_doc/releases/tag/games-1.0).

The floppy starts like the [test disk](bios-and-testing.md), without MS-DOS. Its menu, `PLAY.COM`, is the cartridge menu again: `cartmenu.asm` assembled with `-D DISK`.

## The cookbook disk

**[Download `cookbook.img`](https://github.com/thePublicer/mindset_computer_doc/releases/download/cookbook-1.0/cookbook.img)**, or build it yourself:

```bash
./cookdisk.py cookbook.img
mindset --bios boot.rom --floppy-a cookbook.img
```

This floppy shows the 16 examples of the [BIOS Cookbook](../../docs/bios-cookbook.md). It starts by itself, without MS-DOS. From MS-DOS, type `cook`. It needs Yasm or NASM to build.

| Key | What it does |
| :--- | :--- |
| `Up`, `Down` | Choose an example. The line below the list says what it needs and how to come back |
| `Enter` | Run it |
| `A` | Read its source in assembly |
| `C` | Read the same example in C |
| `Esc` | Back, or the end |

The disk also has each example as a `.COM`, a complete `.ASM` and a `.C` file, for a program of your own. The `.C` files need the [C Starter Kit](../../docs/c-starter-kit.md). What `Enter` runs is always the assembly version.

> **The last example erases the RAM cartridge in the right slot.** The menu asks first. `RAMCART.COM` on its own does not.

The tool takes the sources from the two cookbook pages in `docs`, so the disk always has the same examples. The menu is [`examples/cookmenu.asm`](../examples/cookmenu.asm).

## Cartridge builder in the browser

Open `cartbuilder.html` in a web browser, or choose it on the start page, `start.html`. It works offline, straight from your copy of this folder, and your files stay on your computer.

1. Add your `.COM` files. One program starts by itself. Several get a menu, and you can change the names and the order.
2. The bar shows how full the cartridge is, and the small screen shows the menu.
3. Save the `.BIN` and [try it in an emulator](#cartridges). For real chips, save the low and the high EPROM file too.

You can also open a `.BIN` to check it and split it. The files are the same as from `makecart.py` with the same settings. The page looks for DOS calls in a simpler way than `makecart.py build`, so its warnings can differ. It checks only `INT 21h`, and data can look like a call.

## Cartridge speed

```bash
./cartspeed.py cartspeed.bin        # a cartridge that tests itself, and the other slot
./cartspeed.py cartspeed.com        # or start it from MS-DOS with the cartridge plugged in
```

For each cartridge it shows, with and without the wait state:

- **read**: how fast data can be read
- **code**: how fast a program runs from it, compared with RAM (only for `cartspeed.bin`)
- **bad**: how many times the contents were read wrongly, in two seconds of reading

Wrong reads only without the wait state mean that the chips are too slow. Use faster ones, or build the cartridge with `--wait-state`. Wrong reads with it as well point to a bad contact or chip. The results and the chip speed you need are in [Cartridge Speed](../../docs/peripherals-and-storage.md#cartridge-speed).

## RAM cartridge loader

```bash
./ramcart.py ramcart.com
./makedisk.py create test.img ramcart.com game.bin
```

On the Mindset, under MS-DOS:

| Command | |
| :--- | :--- |
| `RAMCART GAME.BIN` | Copy a file from `makecart.py` into the RAM cartridge in slot 1 (left) |
| `RAMCART GAME.BIN 2` | The same for slot 2 (right) |
| `RAMCART /E` | Make it stop starting. A slot can follow here too |

- Before it changes anything, it checks the file, looks for memory it can write, checks that there is enough of it, and asks you. Whatever is in the cartridge is lost.
- It writes only whole words, because [single bytes damage their neighbors](../../docs/cartridge-guide.md#always-write-whole-words). Afterwards it compares everything. If something differs, it says so and makes sure the program does not start.
- It needs about 128 KB of memory.

The program is [`examples/ramcart.asm`](../examples/ramcart.asm). How to use it while you develop: [Trying Out a Program Without EPROMs](../../docs/cartridge-guide.md#trying-out-a-program-without-eproms).
