# Disks and Cable

[← All tools](../README.md)

Floppy images, the file manager window, and copying files over a serial cable. Run the commands in the `tools` folder.

## Disks

```bash
./makedisk.py create demo.img ode.com card.com      # a new 360 KB disk
./makedisk.py list dos.imd
./makedisk.py extract dos.imd -d files
./makedisk.py add dos.imd ode.com -o new.imd        # or --in-place to change dos.imd itself
./makedisk.py delete new.imd ODE.COM --in-place
./makedisk.py convert dos.imd dos.img               # and back, by file extension
./makedisk.py check game.imd                        # what a plain image would lose
```

`.IMD` files come from [ImageDisk](http://dunfield.classiccmp.org/img/), which records a floppy track by track. `.IMG` files hold only the sectors, in order. Every command reads both, for MS-DOS floppies from 160 KB to 1.44 MB.

- Mindset_Rust forgets changes to `.IMD` disks when it closes. Convert the disk to `.IMG` and start it with `--save-disks` to keep them.
- Copy-protected disks lose their protection as an `.IMG`, so they may not run. `convert` lists everything it left out, and `add` and `delete` refuse such disks.
- Disks that mix sector sizes cannot become an `.IMG`, and are refused.
- `add --to FOLDER` copies into a folder that is already on the disk. It cannot make new folders.

### Disk builder in the browser

Open `diskbuilder.html` in a web browser, or choose it on the start page, `start.html`. It works offline, or [online](https://thepublicer.github.io/mindset_computer_doc/tools/diskbuilder.html), and your files stay on your computer.

1. Start with the empty 360 KB disk, or open an `.IMG` or `.IMD` file.
2. Drop files anywhere on the page. A long name becomes a DOS name, which you can change in the list. A file with the same name is replaced; Undo brings the old one back.
3. **Try it** puts a copy of the disk into the [emulated Mindset](../../docs/emulator-guide.md#in-the-browser). A disk that does not start by itself also needs your own MS-DOS disk there.
4. `Save .IMG` for an emulator or a real floppy, or `Save .IMD`. `Save files` takes everything out as one `.ZIP`.

It makes the same disks as `makedisk.py`, with the same limits: it opens folders but cannot make them, and it does not change copy-protected or damaged `.IMD` disks. The empty disk does not start by itself. To have MS-DOS and your program on one disk, open an image of your own MS-DOS disk and add the program there.

### Disk checker

```bash
./diskcheck.py check dos.imd game.img               # is the copy complete and healthy?
./diskcheck.py compare first.imd second.imd         # two copies of a disk, sector by sector
./diskcheck.py merge a.imd b.imd c.imd -o best.imd  # one good copy from several damaged ones
./diskcheck.py recover old.imd                      # what could be saved from a damaged disk
./diskcheck.py recover old.imd -d saved             # save it into a new folder
```

`check` names every sector that could not be read and the file it belongs to. It also finds broken, shared and lost clusters, file tables that differ, and images that end too early. In `.IMG` files it recognizes the mark that Greaseweazle leaves in place of a bad sector. Other programs fill such sectors with zeros or `F6h`, and nobody can see that afterwards: **use `.IMD` for old disks**.

`merge` takes each sector from the first copy that could read it. The layout of the tracks stays as it is, so copy-protected disks survive, as far as an `.IMD` can hold them. If the copies disagree about a sector that was read without errors, it writes nothing: they are different versions. A copy may also be a recording of a few tracks.

`recover` makes three folders:

- `files`: everything that is on the disk, also from damaged files, as far as it can be read
- `deleted`: deleted files whose space is still free. MS-DOS wipes the first letter of the name, which becomes `_`, and forgets where the pieces were. A file that was in one piece comes back whole. Check it before you trust it
- `lost`: pieces that belong to no file

The images are never changed; `merge` writes a new one. It reads disks of 160 KB to 1.44 MB. For copy-protected disks without MS-DOS files it checks only the sectors. The [Floppy Preservation Guide](../../docs/floppy-preservation.md) shows how to use it.

### Disk checker in the browser

Open `diskchecker.html` in a web browser, or choose it on the start page, `start.html`. It needs no Python, gives the same reports as `diskcheck.py`, and your files stay on your computer.

| Part | What it does |
| :--- | :--- |
| `Open images` | `.IMD` and `.IMG` files. You can also drop them on the page |
| The map | Every sector of the disk, one column for each cylinder. Point at one to see what is wrong with it and which file it holds |
| `Files that can be saved` | Saves files, deleted files and lost pieces, one by one or all in a `.ZIP` |
| `Several copies of one disk` | Appears when two or more images are open. `Compare` works with two of them, `Make one good copy` with two or more |
| `Copy report` | The text that `diskcheck.py check` would print |

## Mindset Commander

`commander.py` does the work of `makedisk.py`, `diskcheck.py check` and `transfer.py` in a window, without typing commands:

```bash
./commander.py
```

It opens in your web browser. The program behind the window must keep running; *Quit* ends it. Each side shows one of these:

- **A folder on your computer.** Double-click a folder to open it.
- **The inside of a floppy image.** Double-click an `.img` or `.imd` file, as if it were a folder.
- **A Mindset.** Press *Mindset*, choose the serial port and connect. `TRANSFER` must be running there. Cable, speed and Windows are as for [`transfer.py`](#serial-file-transfer).

To copy, drag files to the other side, or select them and press *Copy*. You can also drag files in from your computer's own file manager. It asks before it replaces a file, and suggests a short name when MS-DOS cannot use the long one.

| Button | What it does |
| :--- | :--- |
| New disk image | Makes an empty 360 KB floppy in this folder |
| Check disk | Looks for bad sectors and damaged files |
| Convert | Saves the image as the other kind, `.img` or `.imd`. The old one stays |
| Add TRANSFER.COM | Puts the Mindset's half of the serial transfer on this disk |
| Send TRANSFER over the cable | The same without a disk. Type `CTTY AUX` on the Mindset first. Takes about half a minute at 9600 baud |
| Delete | Deletes files from a disk image or from the Mindset's disk |

**Good to know:**

- **Disk images are changed directly.** The first time, the original is kept next to it with `.bak` at the end. If one file does not fit, none is copied.
- **On the Mindset** a deleted file is gone; there is no copy. Folders cannot be deleted, only files.
- **An older `TRANSFER`** on the Mindset works, but without folders and deleting. The window then says so.
- ***Stop* while replacing a file on the Mindset** loses the old one too.
- **Unusual disks,** such as copy-protected ones, can be read but not changed.
- **Only your own computer** can reach the window, and only through the address that the program shows.

You can say what to show at the start: `./commander.py ~/mindset demo.img`, or a port such as `tcp:2323` for an [emulator](../../docs/emulator-guide.md).

## Serial file transfer

`transfer.py` copies files both ways over the Mindset's RS-232 module, without floppies. Every block is checked and sent again if it was damaged. The other half is a small program for the Mindset:

```bash
./transfer.py com transfer.com
```

Copy it to a disk and start it on the Mindset with `TRANSFER`. Everything else happens on this computer:

```bash
./transfer.py list /dev/tty.usbserial-10 'B:*.COM'
./transfer.py send /dev/tty.usbserial-10 game.com ode.com --to B:
./transfer.py get /dev/tty.usbserial-10 'A:*.BAT' -d outdir
./transfer.py delete /dev/tty.usbserial-10 B:OLD.TXT # for good; whole names only
./transfer.py quit /dev/tty.usbserial-10             # or press Esc on the Mindset
```

`send` and `get` do not replace files unless you add `--force`. Dates are kept.

**No way to get `TRANSFER.COM` onto a disk?** Send it over the cable. On the Mindset, go to a disk with some room and type `CTTY AUX`. The Mindset now listens to the cable instead of its keyboard. Then:

```bash
./transfer.py install /dev/tty.usbserial-10 --debug A:DEBUG
```

This types the program into DOS's `DEBUG`, checks every character that comes back, and gives the keyboard back. If it goes wrong halfway, restart the Mindset.

- **Cable:** a null-modem cable. `TRANSFER` needs only the two data lines and ground. `install` also needs the handshake lines, because DOS waits for them.
- **Speed:** 9600 baud unless both ends are told otherwise: `TRANSFER 19200` there and `--baud 19200` here. The module's exact rates are 93750 divided by a whole number, so 9600 and 19200 are 2.3% off, which serial ports normally accept. 2400 is almost exact. Some USB adapters can also do 46875 or 93750.
- **Second module:** `TRANSFER 9600 2` uses port 2.
- **Windows** needs `pip install pyserial`, and ports are called `COM3` and so on.
- **Emulator:** start Mindset_Rust with `--rs232 tcp:2323` (and `--rs232-baud`) and use `tcp:2323` as the port.
