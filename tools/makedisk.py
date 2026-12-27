#!/usr/bin/env python3
"""Make, read, change and convert MS-DOS floppy images.

  makedisk.py create demo.img laser.com photo.com       a new 360 KB disk
  makedisk.py list dos.imd
  makedisk.py extract dos.imd -d outdir
  makedisk.py add demo.img game.com -o new.img          or --in-place
  makedisk.py delete demo.img OLD.COM --in-place
  makedisk.py convert dos.imd dos.img                   either way, by file extension
  makedisk.py check dos.imd                             what a plain image would lose

.IMG files are raw sector dumps, .IMD files come from Dave Dunfield's ImageDisk. Floppies of 160 KB
to 1.44 MB work. Disks made here hold data only: boot MS-DOS from its own disk.
"""
import argparse
import os
import struct
import time

import imd
from mindset import ToolError, run

SECTOR, CLUSTER = 512, 1024                # the 360 KB format
SIZE = 720 * SECTOR
FAT_LEN, ROOT_ENTRIES = 2 * SECTOR, 112
CLUSTERS = (SIZE - 12 * SECTOR) // CLUSTER
# Disks without a parameter block, by the first byte of the FAT: sectors per cluster, root
# entries, sectors, sectors per FAT
OLD = {0xFE: (1, 64, 320, 1), 0xFC: (1, 64, 360, 2), 0xFF: (2, 112, 640, 1), 0xFD: (2, 112, 720, 2)}
OK = set("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!#$%&'()-@^_`{}~")


def boot_sector():
    bpb = struct.pack("<HBHBHHBHHHH", SECTOR, 2, 1, 2, ROOT_ENTRIES, 720, 0xFD, 2, 9, 2, 0)
    head = b"\xEB\x1C\x90MINDSET " + bpb   # jump over the parameters to 1Eh
    code = (b"\x0E\x1F\xE8\x00\x00\x5E\x83\xC6\x17\xFC"           # ds:si = message
            b"\xAC\x84\xC0\x74\x06\xB4\x0E\xCD\x10\xEB\xF5"       # print it
            b"\x31\xC0\xCD\x16\xCD\x19"                            # key, then reboot
            b"\x90")
    text = b"Not a system disk. Insert MS-DOS and press a key.\r\n\0"
    return (head.ljust(0x1E, b"\0") + code + text).ljust(510, b"\0") + b"\x55\xAA"


def dos_name(path):
    base, _, ext = os.path.basename(path).upper().rpartition(".")
    if not base:
        base, ext = ext, ""
    if not 1 <= len(base) <= 8 or len(ext) > 3 or not set(base + ext) <= OK:
        raise ToolError(f"{os.path.basename(path)}: not a DOS 8.3 file name, rename it first")
    return base.ljust(8).encode() + ext.ljust(3).encode()


def fat_set(fat, n, value):
    i = n * 3 // 2
    if n & 1:
        fat[i] = fat[i] & 0x0F | (value << 4) & 0xF0
        fat[i + 1] = value >> 4
    else:
        fat[i] = value & 0xFF
        fat[i + 1] = fat[i + 1] & 0xF0 | value >> 8


def fat_get(fat, n):
    pair = fat[n * 3 // 2] | fat[n * 3 // 2 + 1] << 8
    return pair >> 4 if n & 1 else pair & 0xFFF


def dos_time(mtime):
    t = time.localtime(mtime)
    year = min(127, max(0, t.tm_year - 1980))
    return t.tm_hour << 11 | t.tm_min << 5 | t.tm_sec // 2, year << 9 | t.tm_mon << 5 | t.tm_mday


class Disk:
    """A FAT12 floppy in memory; image() gives it back with any changes."""

    def __init__(self, img):
        self.ninth = None
        media = img[SECTOR] if len(img) > SECTOR else 0
        if (len(img), media) in ((SIZE, 0xFF), (SIZE // 2, 0xFE)):
            # An early DOS format on tracks of 9 sectors: DOS uses only the first 8.
            track = 9 * SECTOR
            self.ninth = [img[at + 8 * SECTOR:at + track] for at in range(0, len(img), track)]
            img = b"".join(img[at:at + 8 * SECTOR] for at in range(0, len(img), track))
        self.img = img = bytearray(img)
        if len(img) < 4 * SECTOR or len(img) > 0x168000:
            raise ToolError("not a floppy disk image")
        size, per, reserved, fats, root, total, _, fat = struct.unpack_from("<HBHBHHBH", img, 11)
        if not (size == SECTOR and per in (1, 2, 4, 8) and reserved and fats in (1, 2)
                and root and root % 16 == 0 and total * SECTOR == len(img) and fat):
            per, root, total, fat = OLD.get(media, (0, 0, 0, 0))
            reserved, fats = 1, 2
            if total * SECTOR != len(img) or img[SECTOR + 1:SECTOR + 3] != b"\xFF\xFF":
                raise ToolError("no MS-DOS file system found on this disk")
        self.per, self.fats, self.fat_len = per * SECTOR, fats, fat * SECTOR
        self.fat_at = reserved * SECTOR
        self.root_at, self.root = self.fat_at + fats * self.fat_len, root
        self.data_at = self.root_at + root * 32
        self.clusters = (total * SECTOR - self.data_at) // self.per
        if self.data_at >= len(img) or (self.clusters + 2) * 3 > self.fat_len * 2 + 2:
            raise ToolError("damaged file system: the sizes on the disk do not add up")
        self.fat = bytearray(img[self.fat_at:self.fat_at + self.fat_len])

    def image(self):
        if not self.ninth:
            return bytes(self.img)
        size = 8 * SECTOR
        return b"".join(bytes(self.img[i * size:(i + 1) * size]) + last for i, last in enumerate(self.ninth))

    def where(self, cluster):
        return self.data_at + (cluster - 2) * self.per

    def chain(self, cluster, name):
        """The clusters of a file or directory."""
        out = []
        while cluster < 0xFF8:
            if not 2 <= cluster < self.clusters + 2 or len(out) > self.clusters:
                raise ToolError(f"{name}: damaged cluster chain")
            out.append(cluster)
            cluster = fat_get(self.fat, cluster)
        return out

    def slots(self, folder, name="folder"):
        """Positions of the 32-byte entries of a directory; folder 0 is the root."""
        if not folder:
            return [self.root_at + i * 32 for i in range(self.root)]
        return [self.where(c) + i for c in self.chain(folder, name) for i in range(0, self.per, 32)]

    def entries(self, folder=0, name="folder"):
        """Yield (position, name, attributes, date and time, first cluster, size)."""
        for at in self.slots(folder, name):
            e = self.img[at:at + 32]
            if e[0] == 0:
                break
            if e[0] == 0xE5 or e[0] == 0x2E or e[11] & 8:   # deleted, . and .., volume label
                continue
            base, ext = (e[a:b].decode("cp437").rstrip() for a, b in ((0, 8), (8, 11)))
            clock, date, cluster, size = struct.unpack("<HHHI", e[22:32])
            yield at, base + ("." + ext if ext else ""), e[11], (date, clock), cluster, size

    def walk(self, folder=0, path="", depth=0):
        """Yield (path, size, is_dir, data, date and time) for everything on the disk."""
        for _, name, attr, when, cluster, size in self.entries(folder, path or "folder"):
            full = path + name
            if attr & 0x10:
                if depth > 16:
                    raise ToolError(f"{full}: damaged folder")
                yield full, 0, True, b"", when
                yield from self.walk(cluster, full + "/", depth + 1)
                continue
            chain = self.chain(cluster, full) if size else []
            data = b"".join(self.img[self.where(c):self.where(c) + self.per] for c in chain)
            if len(data) < size:
                raise ToolError(f"{full}: damaged cluster chain")
            yield full, size, False, data[:size], when

    def label(self):
        for at in self.slots(0):
            if self.img[at] == 0:
                break
            if self.img[at] != 0xE5 and self.img[at + 11] & 0x1F == 8:
                return self.img[at:at + 11].decode("cp437").rstrip()
        return ""

    def free(self):
        return [c for c in range(2, self.clusters + 2) if fat_get(self.fat, c) == 0]

    def find(self, folder, name):
        return next((e for e in self.entries(folder) if e[1] == name), None)

    def folder(self, path):
        """First cluster of a directory such as GAMES/OLD, or 0 for the root."""
        at = 0
        for part in filter(None, path.upper().replace("\\", "/").split("/")):
            e = self.find(at, part)
            if not e or not e[2] & 0x10:
                raise ToolError(f"there is no folder {path} on this disk")
            at = e[4]
        return at

    def link(self, clusters, previous=None):
        for this, following in zip(clusters, clusters[1:] + [0xFFF]):
            fat_set(self.fat, this, following)
        if previous:
            fat_set(self.fat, previous, clusters[0])

    def save_fat(self):
        for i in range(self.fats):
            at = self.fat_at + i * self.fat_len
            self.img[at:at + self.fat_len] = self.fat

    def add(self, path, data, mtime, to="", replace=False):
        raw, folder = dos_name(path), self.folder(to)
        name = raw[:8].decode().rstrip() + ("." + raw[8:].decode().rstrip()).rstrip(".")
        old = self.find(folder, name)
        if old and (old[2] & 0x10 or not replace):
            raise ToolError(f"{name} is on the disk already"
                            + ("" if old[2] & 0x10 else "; use --replace to change it"))
        free = self.free() + (self.chain(old[4], name) if old and old[5] else [])
        slot = old[0] if old else next((s for s in self.slots(folder) if self.img[s] in (0, 0xE5)), None)
        need = -(-len(data) // self.per)
        if slot is None and not folder:
            raise ToolError(f"the main folder of this disk holds {self.root} files")
        if need + (slot is None) > len(free):
            raise ToolError(f"{name} does not fit; {len(free) * self.per} bytes are free")
        if old:
            self.delete((to + "/" if to else "") + name)
        if slot is None:                        # give the subdirectory another cluster
            more, *_ = self.free()
            self.link([more], self.chain(folder, to)[-1])
            slot = self.where(more)
            self.img[slot:slot + self.per] = bytes(self.per)
        if self.img[slot] == 0:                 # keep the end of the list marked
            slots = self.slots(folder)
            for after in slots[slots.index(slot) + 1:][:1]:
                self.img[after] = 0
        clusters = self.free()[:need]
        self.link(clusters)
        for i, c in enumerate(clusters):
            piece = data[i * self.per:(i + 1) * self.per]
            self.img[self.where(c):self.where(c) + len(piece)] = piece
        self.img[slot:slot + 32] = raw + struct.pack("<B10xHHHI", 0x20, *dos_time(mtime),
                                                     clusters[0] if need else 0, len(data))
        self.save_fat()

    def delete(self, path):
        to, _, name = path.upper().replace("\\", "/").strip("/").rpartition("/")
        e = self.find(self.folder(to), name)
        if not e:
            raise ToolError(f"there is no file {path} on this disk")
        if e[2] & 0x10:
            raise ToolError(f"{path} is a folder; only files can be deleted")
        for c in self.chain(e[4], name) if e[5] else []:
            fat_set(self.fat, c, 0)
        self.img[e[0]] = 0xE5
        self.save_fat()


def blank():
    """An empty 360 KB disk."""
    img = bytearray(bytes([imd.FILL]) * SIZE)
    img[:12 * SECTOR] = (boot_sector() + (b"\xFD\xFF\xFF".ljust(FAT_LEN, b"\0")) * 2).ljust(12 * SECTOR, b"\0")
    return bytes(img)


def create(files):
    """files: [(path, bytes, mtime)] -> image bytes"""
    disk = Disk(blank())
    for path, data, mtime in files:
        disk.add(path, data, mtime)
    return disk.image()


def read(img):
    """Yield (path, size, is_dir, data) from an image."""
    for path, size, is_dir, data, _ in Disk(img).walk():
        yield path, size, is_dir, data


# ---------------------------------------------------------------- files on this computer

def load(path):
    """(sector dump, notes) from an .IMG or .IMD file"""
    with open(path, "rb") as f:
        data = f.read()
    return imd.decode(data) if imd.is_imd(data) else (data, [])


def store(path, img, force, header=None):
    """Write an image in the format its name asks for; header is an .IMD file's own comment."""
    ext = os.path.splitext(path)[1].lower()
    if ext not in (".img", ".ima", ".dsk", ".imd"):
        raise ToolError(f"{path}: name the image .img or .imd")
    if ext != ".imd" and len(img) not in imd.FORMATS:
        raise ToolError(f"{len(img)} bytes is not the size of a DOS floppy")
    data = imd.encode(img, header or imd.header("Written by makedisk.py")) if ext == ".imd" else bytes(img)
    if os.path.exists(path) and not force:
        raise ToolError(f"{path} exists; use --force to replace it")
    new = path + ".new"                         # so a failure cannot leave half a disk
    with open(new, "wb") as f:
        f.write(data)
    os.replace(new, path)


def extract(disk, folder):
    """Copy everything out, checking all the names before writing anything."""
    out, seen = [], set()
    for path, size, is_dir, data, when in disk.walk():
        parts = ["".join(c if c.upper() in OK or c == "." else "_" for c in p) for p in path.split("/")]
        target = os.path.join(folder, *parts)
        if not all(p.strip(".") for p in parts) or target in seen or (
                not os.path.isdir(target) if is_dir and os.path.exists(target) else
                not is_dir and os.path.exists(target)):
            raise ToolError(f"will not write {target}: it exists or is not a usable name")
        seen.add(target)
        out.append((target, is_dir, data, when))
    os.makedirs(folder, exist_ok=True)
    for target, is_dir, data, (date, clock) in out:
        if is_dir:
            os.makedirs(target, exist_ok=True)
            continue
        with open(target, "wb") as f:
            f.write(data)
        try:
            stamp = time.mktime(((date >> 9) + 1980, date >> 5 & 15, date & 31, clock >> 11,
                                 clock >> 5 & 63, (clock & 31) * 2, 0, 0, -1))
            os.utime(target, (stamp, stamp))
        except (OverflowError, ValueError, OSError):
            pass                                # a disk without sensible dates
        print(f"wrote {target} ({len(data)} bytes)")


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("create", help="make a new 360 KB disk")
    s.add_argument("image")
    s.add_argument("files", nargs="+")
    s.add_argument("--force", action="store_true", help="replace an existing image")
    s = sub.add_parser("list", help="show the files on a disk")
    s.add_argument("image")
    s = sub.add_parser("extract", help="copy all files off a disk")
    s.add_argument("image")
    s.add_argument("-d", "--dir", default=".")
    for name, what in (("add", "copy files onto a disk"), ("delete", "remove files from a disk")):
        s = sub.add_parser(name, help=what)
        s.add_argument("image")
        s.add_argument("files", nargs="+")
        if name == "add":
            s.add_argument("--to", default="", metavar="FOLDER", help="an existing folder on the disk")
            s.add_argument("--replace", action="store_true", help="replace files of the same name")
        g = s.add_mutually_exclusive_group(required=True)
        g.add_argument("-o", "--output", help="write the changed disk to a new file")
        g.add_argument("--in-place", action="store_true", help="change the image itself")
    s = sub.add_parser("convert", help="between .img and .imd")
    s.add_argument("image")
    s.add_argument("output")
    s.add_argument("--force", action="store_true", help="replace an existing image")
    s = sub.add_parser("check", help="look for problems")
    s.add_argument("image")
    a = p.parse_args()

    if a.cmd == "create":
        files = []
        for path in a.files:
            with open(path, "rb") as f:
                files.append((path, f.read(), os.path.getmtime(path)))
        store(a.image, create(files), a.force)
        print(f"wrote {a.image} with {len(files)} file(s)")
        return
    img, notes = load(a.image)
    if a.cmd == "convert":
        if os.path.exists(a.output) and os.path.samefile(a.image, a.output):
            raise ToolError("choose an output file other than the input")
        store(a.output, img, a.force)
        print(f"wrote {a.output}, a {len(img) // 1024} KB disk")
    elif a.cmd == "check":
        print(f"{len(img) // 1024} KB disk")
        try:
            files = [e for e in Disk(img).walk() if not e[2]]
            print(f"MS-DOS file system, {len(files)} file(s)")
        except ToolError as e:
            print(e)
        print("nothing unusual" if not notes else "a plain image would lose or hide this:")
    elif a.cmd in ("add", "delete"):
        if notes:
            raise ToolError(f"{a.image} is not a plain disk, so changing it would lose data; see "
                            "makedisk.py check, or convert it to .img first")
        disk = Disk(img)
        for path in a.files:
            if a.cmd == "delete":
                disk.delete(path)
                continue
            with open(path, "rb") as f:
                disk.add(path, f.read(), os.path.getmtime(path), a.to, a.replace)
        with open(a.image, "rb") as f:
            old = f.read()
        store(a.output or a.image, disk.image(), a.in_place,
              old[:old.index(b"\x1A")] if imd.is_imd(old) else None)
        print(f"wrote {a.output or a.image}, {len(disk.free()) * disk.per} bytes free")
    else:
        disk = Disk(img)
        if a.cmd == "extract":
            extract(disk, a.dir)
        else:
            if disk.label():
                print(f"Disk name: {disk.label()}")
            for path, size, is_dir, _, (date, _) in disk.walk():
                print(f"{path:24} {'<DIR>' if is_dir else size:>8}  "
                      f"{(date >> 9) + 1980}-{date >> 5 & 15:02}-{date & 31:02}")
            print(f"{len(disk.free()) * disk.per} bytes free")
    for note in notes:
        print(f"note: {note}")


if __name__ == "__main__":
    run(main)
