#!/usr/bin/env python3
"""Make and read 360 KB MS-DOS floppy images, to carry programs to a Mindset.

  makedisk.py create demo.img laser.com photo.com
  makedisk.py list demo.img
  makedisk.py extract demo.img -d outdir

Images are raw sector dumps (368,640 bytes). They hold data only: boot MS-DOS
from its own disk. Subdirectories are listed but not extracted.
"""
import argparse
import os
import struct
import time

from mindset import ToolError, run

SECTOR, CLUSTER = 512, 1024                # 2 sectors per cluster
SIZE = 720 * SECTOR
FAT_AT, FAT_LEN = SECTOR, 2 * SECTOR       # two copies follow each other
ROOT_AT, ROOT_ENTRIES = 5 * SECTOR, 112
DATA_AT = 12 * SECTOR
CLUSTERS = (SIZE - DATA_AT) // CLUSTER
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


def create(files):
    """files: [(path, bytes, mtime)] -> image bytes"""
    if len(files) > ROOT_ENTRIES:
        raise ToolError(f"a disk holds {ROOT_ENTRIES} files")
    img, fat = bytearray(b"\xF6" * SIZE), bytearray(FAT_LEN)
    fat[:3] = b"\xFD\xFF\xFF"
    root, seen, nxt = bytearray(), set(), 2
    for path, data, mtime in files:
        name = dos_name(path)
        if name in seen:
            raise ToolError(f"two files are both named {os.path.basename(path)}")
        seen.add(name)
        need = -(-len(data) // CLUSTER)
        if nxt + need > CLUSTERS + 2:
            raise ToolError(f"{os.path.basename(path)} does not fit; "
                            f"{(CLUSTERS + 2 - nxt) * CLUSTER} bytes are free")
        for i in range(need):
            fat_set(fat, nxt + i, 0xFFF if i == need - 1 else nxt + i + 1)
        at = DATA_AT + (nxt - 2) * CLUSTER
        img[at:at + len(data)] = data
        t = time.localtime(mtime)
        year = min(127, max(0, t.tm_year - 1980))
        root += name + struct.pack("<B10xHHHI", 0x20, t.tm_hour << 11 | t.tm_min << 5 | t.tm_sec // 2,
                                   year << 9 | t.tm_mon << 5 | t.tm_mday,
                                   nxt if need else 0, len(data))
        nxt += need
    img[:SECTOR] = boot_sector()
    img[FAT_AT:FAT_AT + 2 * FAT_LEN] = fat * 2
    img[ROOT_AT:DATA_AT] = root.ljust(DATA_AT - ROOT_AT, b"\0")
    return bytes(img)


def read(img):
    """Yield (name, size, is_dir, data) from a 360 KB image."""
    if len(img) != SIZE or img[FAT_AT] != 0xFD:
        raise ToolError("not a plain 360 KB MS-DOS image")
    fat = img[FAT_AT:FAT_AT + FAT_LEN]
    for i in range(ROOT_ENTRIES):
        e = img[ROOT_AT + i * 32:ROOT_AT + i * 32 + 32]
        if e[0] == 0:
            break
        if e[0] == 0xE5 or e[11] & 8:      # deleted, or the volume label
            continue
        base, ext = (e[a:b].decode("cp437").rstrip() for a, b in ((0, 8), (8, 11)))
        name = base + ("." + ext if ext else "")
        cluster, size = struct.unpack("<HI", e[26:32])
        if e[11] & 0x10:
            yield name, 0, True, b""
            continue
        data, hops = b"", 0
        while len(data) < size:
            if not 2 <= cluster < CLUSTERS + 2 or hops > CLUSTERS:
                raise ToolError(f"{name}: damaged cluster chain")
            data += img[DATA_AT + (cluster - 2) * CLUSTER:DATA_AT + (cluster - 1) * CLUSTER]
            cluster, hops = fat_get(fat, cluster), hops + 1
        yield name, size, False, data[:size]


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("create")
    s.add_argument("image")
    s.add_argument("files", nargs="+")
    s.add_argument("--force", action="store_true", help="replace an existing image")
    s = sub.add_parser("list")
    s.add_argument("image")
    s = sub.add_parser("extract")
    s.add_argument("image")
    s.add_argument("-d", "--dir", default=".")
    a = p.parse_args()

    if a.cmd == "create":
        files = []
        for path in a.files:
            with open(path, "rb") as f:
                files.append((path, f.read(), os.path.getmtime(path)))
        img = create(files)
        if os.path.exists(a.image) and not a.force:
            raise ToolError(f"{a.image} exists; use --force to replace it")
        with open(a.image, "wb") as f:
            f.write(img)
        print(f"wrote {a.image} with {len(files)} file(s)")
        return
    with open(a.image, "rb") as f:
        entries = list(read(f.read()))
    if a.cmd == "extract":
        os.makedirs(a.dir, exist_ok=True)
    for name, size, is_dir, data in entries:
        if a.cmd == "list" or is_dir:
            print(f"{name:12} {'<DIR>' if is_dir else size:>8}"
                  + (" (skipped)" if a.cmd == "extract" else ""))
            continue
        safe = "".join(c if c.upper() in OK or c == "." else "_" for c in name)
        path = os.path.join(a.dir, safe)
        if os.path.exists(path) or not safe.strip("."):
            raise ToolError(f"will not write {path}: it exists or is not a usable name")
        with open(path, "wb") as f:
            f.write(data)
        print(f"wrote {path} ({size} bytes)")


if __name__ == "__main__":
    run(main)
