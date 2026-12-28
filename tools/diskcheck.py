#!/usr/bin/env python3
"""Check and repair floppy images: unreadable sectors, damaged file systems, lost files.

  diskcheck.py check dos.imd game.img             is the copy complete and healthy?
  diskcheck.py compare first.imd second.imd       two copies of a disk, sector by sector
  diskcheck.py merge a.imd b.imd -o best.imd      one good copy from several damaged ones
  diskcheck.py recover old.imd                    what could be saved
  diskcheck.py recover old.imd -d saved           save it: files, deleted files, lost pieces

It reads .IMD and raw .IMG files and never changes them: merge writes a new file. The exit code of check and compare is 0
when all is well and 1 when it is not.
"""
import argparse
import os
import struct
import sys

import imd
from makedisk import OK, OLD, SECTOR, Disk, fat_get
from mindset import ToolError, run

GW_BAD = b"-=[BAD SECTOR]=-" * 32               # what Greaseweazle writes where it could not read
OTHER = {b"SCP": "a SuperCard Pro flux image", b"HXCPICFE": "an HFE image", b"HXCHFEV3": "an HFE image",
         b"TD\0": "a Teledisk image", b"td\0": "a Teledisk image", b"CAPS": "an IPF image",
         b"\x89PNG": "a picture"}
UNREAD, ERRORS, ABSENT, CUT = ("could not be read", "read with errors", "not in the image",
                               "missing because the file ends too early")


def plural(n, word):
    return f"{n} {word}{'' if n == 1 else 's'}"


class Image:
    """An image file: sectors maps (cylinder, side, id) to (data or None, what is wrong with it)."""

    def __init__(self, path):
        self.path, self.sectors, self.notes, self.tracks = path, {}, [], []
        self.img, self.places, self.why = None, [], ""
        with open(path, "rb") as f:
            data = f.read()
        for magic, what in OTHER.items():
            if data.startswith(magic):
                raise ToolError(f"{path} is {what}; convert it to .imd first")
        (self.read_imd if imd.is_imd(data) else self.read_img)(data)

    def read_imd(self, data):
        try:
            for track in imd.records(data):
                self.tracks.append(track._replace(sectors=[
                    t._replace(kind=0, data=None) if t.data == GW_BAD else t for t in track.sectors]))
        except ToolError as e:
            if not self.tracks:
                raise
            self.notes.append(f"{e}; {plural(len(self.tracks), 'track')} before the damage")
        found = [imd.summary(t) for t in self.tracks]
        for cylinder, head, _, sectors, damaged, _ in found:
            for n, body in sectors.items():
                self.sectors[cylinder, head, n] = body, "" if n not in damaged else ERRORS if body else UNREAD
        try:
            self.img, notes, self.places = imd.layout(found)
            self.notes += [n for n in notes if "could not be read" not in n]
        except ToolError as e:
            self.why = str(e)

    def read_img(self, data):
        size = len(data)
        if size not in imd.FORMATS:             # does the disk itself say how big it should be?
            bpb = struct.unpack_from("<HBHBHH", data.ljust(SECTOR, b"\0"), 11)
            old = OLD.get(data[SECTOR], OLD[0xFD]) if data[SECTOR + 1:SECTOR + 3] == b"\xFF\xFF" else None
            size = bpb[5] * SECTOR if bpb[0] == SECTOR and bpb[5] * SECTOR in imd.FORMATS else old and old[2] * SECTOR
            if not size:
                raise ToolError(f"{self.path}: {len(data)} bytes is not the size of a DOS floppy")
            if len(data) > size:
                self.notes.append(f"{len(data) - size} extra bytes behind the {size // 1024} KB of the disk")
        cylinders, heads, count, mode = imd.FORMATS[size]
        self.places = [(c, h, n) for c in range(cylinders) for h in range(heads) for n in range(1, count + 1)]
        self.img = data[:size].ljust(size, bytes([imd.FILL]))
        for i, place in enumerate(self.places):
            body = self.img[i * SECTOR:(i + 1) * SECTOR]
            self.sectors[place] = ((None, CUT) if (i + 1) * SECTOR > len(data) else
                                   (None, UNREAD) if body == GW_BAD else (body, ""))
        for c in range(cylinders):
            for h in range(heads):
                self.tracks.append(imd.Track(mode, c, h, SECTOR, [
                    imd.Sector(n, c, h, 0 if self.wrong((c, h, n)) else 1, self.sectors[c, h, n][0])
                    for n in range(1, count + 1)]))

    def wrong(self, place):
        return self.sectors.get(place, (None, ABSENT))[1]

    def shape(self):
        if not self.places:
            return f"{len({p[:2] for p in self.sectors})} tracks of different kinds"
        c, h, n = (len({p[i] for p in self.places}) for i in range(3))
        size = len(self.img) // len(self.places)
        return f"{c} cylinders, {plural(h, 'side')}, {n} sectors of {size} bytes ({len(self.img) // 1024} KB)"


class Files:
    """The MS-DOS file system of an image, read without giving up at the first damage."""

    def __init__(self, image, copy=0):
        self.image, self.problems, self.hints, self.differ = image, [], [], False
        self.disk = disk = self.open()
        self.bad = {}                           # sector as MS-DOS counts them: what is wrong
        self.unused = 0                         # bad ones that MS-DOS does not use
        for i, place in enumerate(image.places):
            if not image.wrong(place):
                continue
            if disk.ninth:                      # DOS uses 8 of the 9 sectors on each track
                if i % 9 == 8:
                    self.unused += 1
                    continue
                i -= i // 9
            self.bad[i] = image.wrong(place)
        self.tables(copy)
        self.owner, self.files, self.deleted = {}, [], []
        self.walk(0, "", set())
        self.lost = self.pieces()
        self.damage()
        if self.differ and not copy:            # which copy of the file table makes more sense?
            other = Files(image, 1)
            if len(other.problems) < len(self.problems):
                self.__dict__ = other.__dict__

    def open(self):
        img = self.image.img
        try:
            return Disk(img)
        except ToolError as e:
            # The first sectors are the ones that wear out: try the second copy of the file table.
            for media, (_, _, total, fat) in OLD.items():
                at = (1 + fat) * SECTOR
                if total * SECTOR == len(img) and img[at:at + 3] == bytes((media, 0xFF, 0xFF)):
                    fixed = bytes(SECTOR) + img[at:at + fat * SECTOR] + img[at:]
                    try:
                        disk = Disk(fixed)
                    except ToolError:
                        break
                    self.problems.append("the start of the disk is damaged; using the second copy of the file table")
                    return disk
            raise e

    def tables(self, copy):
        d = self.disk
        size = d.fat_len
        copies = [d.img[d.fat_at + i * size:d.fat_at + (i + 1) * size] for i in range(d.fats)]
        if len(copies) < 2:
            return
        for i in range(0, size, SECTOR):        # take each sector from a copy that was read properly
            first, second = ((d.fat_at + c * size + i) // SECTOR in self.bad for c in (0, 1))
            if first and not second:
                d.fat[i:i + SECTOR] = copies[1][i:i + SECTOR]
            elif not first and not second and copies[0][i:i + SECTOR] != copies[1][i:i + SECTOR]:
                if copy:
                    d.fat[i:i + SECTOR] = copies[1][i:i + SECTOR]
                self.differ = True
        if self.differ:
            self.problems.append(f"the two copies of the file table differ; using the {('first', 'second')[copy]}")

    def chain(self, cluster):
        """(clusters, what is wrong with the end)"""
        out, seen = [], set()
        while cluster < 0xFF8:
            if cluster in seen:
                return out, "runs in a circle"
            if not 2 <= cluster < self.disk.clusters + 2:
                return out, "is cut off" if cluster in (0, 1) else "leads to a place that does not exist"
            seen.add(cluster)
            out.append(cluster)
            cluster = fat_get(self.disk.fat, cluster)
        return out, ""

    def claim(self, clusters, path):
        """Remember whose clusters these are; returns another file that has some of them too."""
        other = next((self.owner[c] for c in clusters if c in self.owner), None)
        for c in clusters:
            self.owner.setdefault(c, path)
        return other

    def walk(self, folder, path, above):
        d = self.disk
        slots = d.slots(0) if not folder else [d.where(c) + i for c in self.chain(folder)[0]
                                               for i in range(0, d.per, 32)]
        names = set()
        for at in slots:
            e = bytes(d.img[at:at + 32])
            if e[0] == 0:
                break
            attr, (clock, date, first, size) = e[11], struct.unpack("<HHHI", e[22:])
            if at // SECTOR in self.bad and self.bad[at // SECTOR] != ERRORS:
                continue                        # filler, not a list of names
            if e[0] == 0xE5:
                self.erased(e, path)
                continue
            if e[0] == 0x2E or attr & 8:
                continue
            base, ext = (e[a:b].decode("cp437").rstrip() for a, b in ((0, 8), (8, 11)))
            full = path + base + ("." + ext if ext else "")
            if attr & 0xC0 or min(e[:11]) < 32:
                self.problems.append(f"{path or 'main folder'}: an entry that is not a file name; "
                                     "the list may be overwritten")
                continue
            if full in names:
                self.problems.append(f"{full} is there twice")
            names.add(full)
            clusters, end = self.chain(first) if first or size else ([], "")
            other = self.claim(clusters, full)
            if other:
                self.problems.append(f"{full} shares space with {other}; at least one of them is damaged")
            if end:
                self.problems.append(f"{full}: its chain of clusters {end}")
            if attr & 0x10:
                self.files.append((full, 0, True, clusters, (date, clock)))
                if first in above or len(above) > 16 or not clusters:
                    self.problems.append(f"{full}: damaged folder")
                elif not other:
                    self.walk(first, full + "/", above | {first})
                continue
            need = -(-size // d.per)
            if len(clusters) < need and not end:
                self.problems.append(f"{full}: {size} bytes long, but only {len(clusters) * d.per} are on the disk")
            elif len(clusters) > need and not end:
                self.hints.append(f"{full}: more space is set aside than its {size} bytes need")
            self.files.append((full, size, False, clusters, (date, clock)))

    def erased(self, e, path):
        """Note a deleted file, if the entry still looks like one."""
        attr, (clock, date, first, size) = e[11], struct.unpack("<HHHI", e[22:])
        name = e[1:11].decode("cp437")
        if (attr & 0xD8 or not set(name) <= OK | {" "} or not name.strip() or not size
                or not 2 <= first < self.disk.clusters + 2 or size > self.disk.clusters * self.disk.per):
            return
        base, ext = "_" + name[:7].rstrip(), name[7:].rstrip()
        self.deleted.append((path + base + ("." + ext if ext else ""), size, first, (date, clock)))

    def pieces(self):
        """Chains of clusters that are in use but belong to no file."""
        fat = self.disk.fat
        left = {c for c in range(2, self.disk.clusters + 2)
                if fat_get(fat, c) not in (0, 0xFF7) and c not in self.owner}
        starts = sorted(left - {fat_get(fat, c) for c in left})
        out = []
        while left:
            c, piece = starts.pop(0) if starts else min(left), []
            while c in left:
                left.remove(c)
                piece.append(c)
                c = fat_get(fat, c)
            if piece:
                out.append(piece)
        return out

    def place(self, sector):
        """What MS-DOS keeps in a sector."""
        d, at = self.disk, sector * SECTOR
        if at < d.fat_at:
            return "start sector"
        if at < d.root_at:
            return f"file table, copy {(at - d.fat_at) // d.fat_len + 1}"
        if at < d.data_at:
            return "main folder"
        cluster = (at - d.data_at) // d.per + 2
        if cluster >= d.clusters + 2:
            return "unused end"
        name = self.owner.get(cluster)
        for full, size, is_dir, clusters, _ in self.files:
            if full == name and not is_dir and cluster in clusters:
                if clusters.index(cluster) * d.per + (at - d.where(cluster)) >= size:
                    return "behind the end of a file, so nothing is lost"
        return name or ("lost space" if fat_get(d.fat, cluster) else "free space")

    def hits(self, clusters):
        """Bad sectors in these clusters."""
        first = [self.disk.where(c) // SECTOR for c in clusters]
        return [s + i for s in first for i in range(self.disk.per // SECTOR) if s + i in self.bad]

    def damage(self):
        d = self.disk
        marked = sum(fat_get(d.fat, c) == 0xFF7 for c in range(2, d.clusters + 2))
        if marked:
            self.hints.append(f"MS-DOS marked {marked * d.per} bytes as bad when the disk was formatted")
        if self.lost:
            self.problems.append(f"{sum(map(len, self.lost)) * d.per} bytes in {plural(len(self.lost), 'piece')} "
                                 "belong to no file")
        for full, size, is_dir, clusters, _ in self.files:
            data = self.data(clusters, size)
            filler = sum(data[i:i + SECTOR] == bytes([imd.FILL]) * SECTOR and
                         d.where(clusters[i // d.per]) // SECTOR + i % d.per // SECTOR not in self.bad
                         for i in range(0, len(data), SECTOR))
            if filler and not is_dir:
                self.hints.append(f"{full}: {plural(filler, 'sector')} of it hold only F6h, like a new disk or "
                                  "a sector that some program could not read")

    def data(self, clusters, size):
        return b"".join(self.disk.img[self.disk.where(c):self.disk.where(c) + self.disk.per] for c in clusters)[:size]

    def undelete(self, first, size):
        """(clusters, what is doubtful): MS-DOS forgets the chain, so take the next free ones."""
        d = self.disk
        free = set(d.free())
        if first not in free:
            return [], "overwritten by a newer file"
        need = -(-size // d.per)
        found = [c for c in range(first, d.clusters + 2) if c in free][:need]
        if len(found) < need:
            return [], "partly overwritten by newer files"
        return found, "" if found[-1] - first == need - 1 else "a guess, other files lie in between"


def cylinders(places, image):
    """Lines such as 'cylinder 3 side 1: sector 5, 6' for a list of sectors."""
    tracks, whole = {}, {}
    for c, h, n in sorted(places):
        tracks.setdefault((c, h), []).append(n)
    for c, h, _ in set(image.places) | set(image.sectors):
        whole[c, h] = whole.get((c, h), 0) + 1
    out, order, i = [], sorted(whole), 0
    full = [len(tracks.get(t, ())) == whole[t] for t in order]
    while i < len(order):
        (c, h), last = order[i], i
        if full[i]:
            while last + 1 < len(order) and full[last + 1]:
                last += 1
            to = f" to cylinder {order[last][0]} side {order[last][1]}" if last > i else ""
            out.append(f"cylinder {c} side {h}{to}: all sectors")
        elif (c, h) in tracks:
            out.append(f"cylinder {c} side {h}: sector {', '.join(map(str, tracks[c, h]))}")
        i = last + 1
    return out


def show(title, lines, most=12, margin="  "):
    if lines:
        print(margin + title)
        for line in lines[:most]:
            print(f"{margin}  {line}")
        if len(lines) > most:
            print(f"{margin}  and {len(lines) - most} more")


def check(path):
    """Print a report; True when the image is healthy."""
    image = Image(path)
    print(path)
    print(f"  {image.shape()}")
    places = sorted(set(image.places) | set(image.sectors))
    ordinary = set(image.places) or set(image.sectors)
    bad = [p for p in places if image.wrong(p)]
    recorded = {p[:2] for p in image.sectors}
    if not bad:
        print(f"  All {len(places)} sectors were read without errors.")
    for reason in dict.fromkeys(image.wrong(p) for p in bad):
        some = [p for p in bad if image.wrong(p) == reason]
        show(f"{plural(len(some), 'sector')} {reason}:", cylinders(some, image))
    if any(image.wrong(p) == ABSENT for p in bad):
        print("  Missing sectors can belong to a copy protection, or the copy is not complete.")
    if set(image.sectors) - ordinary or image.why or any(
            image.wrong(p) == ABSENT and p[:2] in recorded for p in bad):
        print("  This disk has an unusual layout. Keep it as .imd, or better as flux: an .img loses part of it.")
    show("Notes about the layout:", image.notes)
    if image.img is None:
        print(f"  Files were not checked: {image.why}")
        print("  No problems found." if not bad else "  This image has problems.")
        return not bad
    if image.img and len(image.img) // 1024 > 360:
        print("  A Mindset cannot read this kind of disk. Its drives take 160 to 360 KB.")
    try:
        files = Files(image)
    except ToolError as e:
        print(f"  Files were not checked: {e}")
        print("  No problems found." if not bad else "  This image has problems.")
        return not bad
    d = files.disk
    count = sum(not f[2] for f in files.files)
    label = "" if d.label() == "" else f' "{d.label()}"'
    print(f"  MS-DOS disk{label}: {plural(count, 'file')}, {len(d.free()) * d.per} bytes free")
    where = {}
    for s in files.bad:
        name = files.place(s)
        where[name] = where.get(name, 0) + 1
    if files.unused:
        where["not used by MS-DOS"] = files.unused
    show("What the bad sectors hit:", [f"{name}: {plural(n, 'sector')}" for name, n in where.items()])
    show("Problems with the files:", files.problems)
    show("Worth a look:", files.hints)
    saved = [f for f in files.deleted if files.undelete(f[2], f[1])[0]]
    if saved:
        print(f"  {plural(len(saved), 'deleted file')} could perhaps be saved, see: recover")
    good = not bad and not files.problems
    print("  No problems found." if good else "  This image has problems.")
    return good


def compare(one, two):
    """Print the differences; True when there are none."""
    a, b = Image(one), Image(two)
    try:
        files = Files(a) if a.img else None
    except ToolError:
        files = None
    index = {p: i for i, p in enumerate(a.places)}

    def inside(place):
        if files and place in index:
            i = index[place]
            if files.disk.ninth:
                if i % 9 == 8:
                    return "not used by MS-DOS"
                i -= i // 9
            return files.place(i)
        return "ordinary sectors" if place in index else "sectors outside the usual layout"

    both = set(a.sectors) & set(b.sectors)
    readable = [p for p in both if not a.wrong(p) and not b.wrong(p)]
    differ = sorted(p for p in readable if a.sectors[p][0] != b.sectors[p][0])
    print(f"{len(readable) - len(differ)} sectors are the same")
    parts = {}
    for p in differ:
        parts.setdefault(inside(p), []).append(p)
    lines = {name: cylinders(places, a) for name, places in parts.items()}
    show(f"{plural(len(differ), 'sector')} differ:" if len(differ) > 1 else "1 sector differs:",
         [f"{name}: {'; '.join(ls[:3])}{' ...' if len(ls) > 3 else ''}" for name, ls in lines.items()], 20, "")
    for x, y in ((a, b), (b, a)):
        only = [p for p in x.sectors if not x.wrong(p) and y.wrong(p)]
        if only:
            show(f"{plural(len(only), 'sector')} good only in {x.path}:", cylinders(only, x), 10, "")
    neither = [p for p in set(a.sectors) | set(b.sectors) if a.wrong(p) and b.wrong(p)]
    if neither:
        show(f"{plural(len(neither), 'sector')} good in neither:", cylinders(neither, a), 10, "")
    same = len(readable) == len(set(a.sectors) | set(b.sectors)) and not differ
    print("The two copies are the same." if same else "The two copies are not the same.")
    return same


def merge(paths, output, force):
    """Take each sector from the first copy that has it without errors."""
    if not output.lower().endswith(".imd"):
        raise ToolError(f"{output}: name the new image .imd, which can also say what is still missing")
    for path in paths:
        if os.path.exists(output) and os.path.samefile(path, output):
            raise ToolError("choose a new name for the result")
    if os.path.exists(output) and not force:
        raise ToolError(f"{output} exists; use --force to replace it")
    copies = [Image(path) for path in paths]
    best, source, differ, shared = {}, {}, set(), [0] * len(copies)
    for i, copy in enumerate(copies):
        for track in copy.tracks:
            for s in track.sectors:
                if not 1 <= s.kind <= 4:
                    continue
                key = track.cylinder, track.head, s.id
                if key not in best:
                    best[key], source[key] = s, i
                elif source[key] != i:
                    shared[i] += 1
                    if best[key].data != s.data:
                        differ.add(key)
    if differ:
        show(f"{plural(len(differ), 'sector')} can be read in several copies, but not with the same contents:",
             cylinders(differ, copies[0]), 10, "")
        blank = sum(any(len(set(c.sectors[k][0])) == 1 for c in copies if c.sectors.get(k, (0, 0))[0]) for k in differ)
        if blank == len(differ):
            print("One copy has only a filler there. Perhaps a program hid sectors that it could not read.")
        raise ToolError("these are different disks or versions, so nothing was written")
    for copy, n in zip(copies[1:], shared[1:]):
        if not n:
            raise ToolError(f"{copy.path} has no readable sector in common with the others; is it the same disk?")
    out = []
    for place in sorted({(t.cylinder, t.head) for c in copies for t in c.tracks}):
        same = [t for c in copies for t in c.tracks if (t.cylinder, t.head) == place]
        track = max(same, key=lambda t: len(t.sectors))         # the first of the most complete ones
        if any(t.size != track.size for t in same if t.sectors):
            raise ToolError(f"cylinder {place[0]} side {place[1]} has sectors of different sizes in the copies")
        sectors = list(track.sectors)
        for t in same:
            sectors += [s for s in t.sectors if s.id not in {x.id for x in sectors}]
        errors = {s.id: s for t in same for s in t.sectors if s.kind > 4}
        for i, s in enumerate(sectors):
            if not 1 <= s.kind <= 4:
                better = best.get(place + (s.id,)) or errors.get(s.id, s)
                sectors[i] = s._replace(kind=better.kind, data=better.data)
        out.append(track._replace(sectors=sectors))
    names = ", ".join(os.path.basename(p) for p in paths)
    data = imd.header(f"Merged by diskcheck.py from {names}") + b"\x1A" + b"".join(map(imd.pack, out))
    with open(output + ".new", "wb") as f:      # so a failure cannot leave half a disk
        f.write(data)
    os.replace(output + ".new", output)
    for i, path in enumerate(paths):
        mine = [k for k in source if source[k] == i]
        if i:
            show(f"{plural(len(mine), 'sector')} from {path}:", cylinders(mine, copies[i]), 10, "")
        if not i or not mine:
            print(f"{plural(len(mine), 'sector')} from {path}")
    result = Image(output)
    bad = [p for p in set(result.places) | set(result.sectors) if result.wrong(p)]
    show(f"{plural(len(bad), 'sector')} still missing:", cylinders(bad, result), 10, "")
    print(f"wrote {output}" + ("" if bad else ", with every sector"))


def recover(path, folder):
    image = Image(path)
    if image.img is None:
        raise ToolError(f"{path}: {image.why}")
    files = Files(image)
    out = []                                    # (target, data, remark)
    for full, size, is_dir, clusters, _ in files.files:
        if is_dir:
            continue
        data = files.data(clusters, size)
        hit = files.hits(clusters)
        remark = f"{plural(len(hit), 'bad sector')} inside" if hit else ""
        if len(data) < size:
            remark = f"only {len(data)} of {size} bytes" + (", " + remark if remark else "")
        out.append(("files/" + full, data, remark))
    for full, size, first, _ in files.deleted:
        clusters, remark = files.undelete(first, size)
        if not clusters:
            print(f"cannot save deleted/{full}: {remark}")
            continue
        data = files.data(clusters, size)
        if not data.strip(bytes([imd.FILL])):
            print(f"cannot save deleted/{full}: its space is empty")
            continue
        if files.hits(clusters):
            remark = (remark + ", " if remark else "") + "bad sectors inside"
        out.append(("deleted/" + full, data, remark))
    for i, piece in enumerate(files.lost, 1):
        out.append((f"lost/LOST{i:03}.BIN", files.data(piece, len(piece) * files.disk.per), ""))
    targets, ready = set(), []
    for name, data, remark in out:
        parts = ["".join(c if c.upper() in OK or c == "." else "_" for c in p) for p in name.split("/")]
        if not all(p.strip(".") for p in parts):
            parts[-1] = "_"
        base, n = parts[-1], 1
        while "/".join(parts) in targets:       # deleted files lose their first letter, so names repeat
            n += 1
            stem, dot, ext = base.partition(".")
            parts[-1] = f"{stem}~{n}{dot}{ext}"
        targets.add("/".join(parts))
        ready.append(("/".join(parts), data, remark))
    if folder:
        if os.path.exists(folder) and os.listdir(folder):
            raise ToolError(f"{folder} is not empty; choose a new folder")
        for name, data, _ in ready:
            target = os.path.join(folder, *name.split("/"))
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, "wb") as f:
                f.write(data)
    for name, data, remark in ready:
        print(f"{name:32} {len(data):>8}  {remark}".rstrip())
    print(f"{plural(len(ready), 'file')} saved in {folder}" if folder else
          f"{plural(len(ready), 'file')} could be saved; add -d FOLDER to do it")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("check", help="look for bad sectors and damaged files")
    s.add_argument("images", nargs="+")
    s = sub.add_parser("compare", help="compare two copies of a disk")
    s.add_argument("first")
    s.add_argument("second")
    s = sub.add_parser("merge", help="make one good copy from several damaged ones")
    s.add_argument("images", nargs="+")
    s.add_argument("-o", "--output", required=True, help="the new .imd file")
    s.add_argument("--force", action="store_true", help="replace an existing file")
    s = sub.add_parser("recover", help="save files from a damaged disk, and deleted ones")
    s.add_argument("image")
    s.add_argument("-d", "--dir", help="a new folder for the files; without it they are only listed")
    a = p.parse_args()
    if a.cmd == "recover":
        recover(a.image, a.dir)
        return
    if a.cmd == "merge":
        if len(a.images) < 2:
            p.error("merge needs at least two images")
        merge(a.images, a.output, a.force)
        return
    if a.cmd == "compare":
        good = compare(a.first, a.second)
    else:
        good = True
        for path in a.images:
            try:
                good &= check(path)
            except (ToolError, OSError) as e:
                print(f"{path}\n  {e}")
                good = False
    sys.exit(0 if good else 1)


if __name__ == "__main__":
    run(main)
