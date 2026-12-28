"""ImageDisk (.IMD) files: read them as plain sector dumps, and write them."""
import collections
import time

from mindset import ToolError

FILL = 0xF6                     # what DOS FORMAT leaves in unused sectors
# size: (cylinders, heads, sectors per track, IMD recording mode)
FORMATS = {163840: (40, 1, 8, 5), 184320: (40, 1, 9, 5), 327680: (40, 2, 8, 5), 368640: (40, 2, 9, 5),
           737280: (80, 2, 9, 5), 1228800: (80, 2, 15, 3), 1474560: (80, 2, 18, 3)}


def is_imd(data):
    return data[:4] == b"IMD "


# One track as it is in the file. head is only the side; sectors: [Sector]
Track = collections.namedtuple("Track", "mode cylinder head size sectors")
# cylinder and head are the numbers written in front of the sector, which protected disks falsify.
# kind: 0 = no data, 1 = good, +1 = one repeated byte, +2 = marked as deleted, +4 = wrong checksum
Sector = collections.namedtuple("Sector", "id cylinder head kind data")


def records(data):
    """Yield each Track of an ImageDisk file."""
    end = data.find(b"\x1A")
    if not is_imd(data) or end < 0:
        raise ToolError("not an ImageDisk file")
    pos = end + 1

    def take(n):
        nonlocal pos
        if pos + n > len(data):
            raise ToolError("damaged ImageDisk file: it ends too early")
        pos += n
        return data[pos - n:pos]
    while pos < len(data):
        mode, cylinder, head, count, code = take(5)
        if code > 6:
            raise ToolError("damaged ImageDisk file: impossible sector size")
        size, ids = 128 << code, take(count)
        side = head & 1
        cylinders = take(count) if head & 0x80 else bytes([cylinder]) * count
        heads = take(count) if head & 0x40 else bytes([side]) * count
        sectors = []
        for n, c, h in zip(ids, cylinders, heads):
            kind = take(1)[0]
            if kind > 8:
                raise ToolError("damaged ImageDisk file: unknown sector type")
            body = None if kind == 0 else take(1) * size if kind % 2 == 0 else take(size)
            sectors.append(Sector(n, c, h, kind, body))
        yield Track(mode, cylinder, side, size, sectors)


def pack(track):
    """The bytes of a Track in an ImageDisk file."""
    ids, cylinders, heads = (bytes(s[i] for s in track.sectors) for i in range(3))
    odd_c = any(c != track.cylinder for c in cylinders)
    odd_h = any(h != track.head for h in heads)
    out = bytearray((track.mode, track.cylinder, track.head | odd_c << 7 | odd_h << 6, len(ids),
                     (track.size // 128).bit_length() - 1)) + ids
    out += (cylinders if odd_c else b"") + (heads if odd_h else b"")
    for s in track.sectors:
        if not s.kind:
            out += b"\0"
            continue
        same = s.data == s.data[:1] * track.size
        out += bytes([(s.kind - 1 & ~1) + 1 + same]) + (s.data[:1] if same else s.data)
    return bytes(out)


def tracks(data):
    """Yield (cylinder, head, sector size, {sector id: data or None}, damaged ids, copies)."""
    for track in records(data):
        yield summary(track)


def summary(track):
    sectors, damaged, copies = {}, [], 0
    for n, _, _, kind, body in track.sectors:
        if kind == 0 or kind > 4:
            damaged.append(n)
        copies += n in sectors
        if sectors.get(n) is None:
            sectors[n] = body
    return track.cylinder, track.head, track.size, sectors, damaged, copies


def decode(data):
    """(sector dump, notes about everything the dump cannot hold)"""
    return layout(list(tracks(data)))[:2]


def layout(found):
    """(sector dump, notes, the cylinder, head and id of each sector in the dump) from tracks()"""
    shapes = collections.Counter()
    for _, _, size, sectors, _, _ in found:
        if len(sectors) > 1:
            shapes[min(sectors), len(sectors), size] += 1
    if not shapes:
        raise ToolError("this ImageDisk file holds no ordinary tracks")
    first, count, size = shapes.most_common(1)[0][0]
    wanted = range(first, first + count)
    good, notes = {}, []
    for cylinder, head, tsize, sectors, damaged, copies in found:
        name = f"cylinder {cylinder} side {head}"
        if (cylinder, head) in good:
            raise ToolError(f"{name} is recorded twice")
        usual = [n for n in wanted if n in sectors] if tsize == size else []
        if len(usual) < 2 and count > 1:
            if len(sectors) > 1:
                raise ToolError(f"{name} has {len(sectors)} sectors of {tsize} bytes where the rest of "
                                f"the disk has {count} of {size}; a plain image cannot hold that")
            if sectors:
                notes.append(f"{name}: an odd single sector was left out")
            continue
        extra = len(sectors) - len(usual) + copies
        if extra:
            notes.append(f"{name}: {extra} extra sector(s) left out, probably copy protection")
        if len(usual) < count:
            notes.append(f"{name}: {count - len(usual)} sector(s) missing, probably copy protection")
        bad = [n for n in damaged if n in usual]
        if bad:
            notes.append(f"{name}: sector(s) {', '.join(map(str, bad))} could not be read properly")
        good[cylinder, head] = sectors
    last, heads = max(c for c, _ in good), 1 + max(h for _, h in good)
    cylinders = next((n for n in (40, 80) if last < n), last + 1)
    empty = [c for c in range(cylinders) for h in range(heads) if (c, h) not in good]
    if empty:
        notes.append(f"{len(empty)} track(s) were not recorded, from cylinder {empty[0]}")
    blank = bytes([FILL]) * size
    places = [(c, h, n) for c in range(cylinders) for h in range(heads) for n in wanted]
    return b"".join(good.get((c, h), {}).get(n) or blank for c, h, n in places), notes, places


def header(comment, when=None):
    """The text at the start of an ImageDisk file: version, date and comment."""
    text = time.strftime("IMD 1.18: %d/%m/%Y %H:%M:%S\r\n", when or time.localtime()) + comment + "\r\n"
    return text.encode("ascii", "replace").replace(b"\x1A", b"?")


def encode(image, head):
    """A sector dump of a standard DOS format -> an ImageDisk file."""
    if len(image) not in FORMATS:
        raise ToolError(f"{len(image)} bytes is not the size of a DOS floppy "
                        f"({', '.join(str(n // 1024) for n in sorted(FORMATS))} KB)")
    cylinders, heads, count, mode = FORMATS[len(image)]
    out, pos = bytearray(head + b"\x1A"), 0
    for cylinder in range(cylinders):
        for head in range(heads):
            out += bytes((mode, cylinder, head, count, 2)) + bytes(range(1, count + 1))
            for _ in range(count):
                sector = image[pos:pos + 512]
                same = sector == sector[:1] * 512
                out += b"\x02" + sector[:1] if same else b"\x01" + sector
                pos += 512
    return bytes(out)
