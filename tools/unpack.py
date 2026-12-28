#!/usr/bin/env python3
"""Undo EXEPACK and LZEXE, which many PC programs were packed with.

  unpack.py GAME.EXE -o GAME2.EXE

Both leave a small program in front that unpacks the rest when it starts, so a disassembler or
pccheck.py sees only that. The new file runs like the old one, but is bigger. Copies of
programs that check their own file, or keep data behind the program, may not run.
"""
import argparse
import struct

from mindset import ToolError, run

# name: some bytes that only this packer leaves behind. unpack() knows the first two.
PACKERS = [(b"Packed file is corrupt", "EXEPACK"), (b"LZ09", "LZEXE"), (b"LZ91", "LZEXE"),
           (b"PKLITE", "PKLITE"), (b"diet", "DIET")]


class Exe:
    """The parts of an .EXE file. Everything is counted in paragraphs of 16 bytes, as in the file."""

    def __init__(self, data):
        if data[:2] not in (b"MZ", b"ZM") or len(data) < 28:
            raise ToolError("not an .EXE file")
        last, pages, self.nrel, head, self.least, self.most, self.ss, self.sp, _, self.ip, self.cs, \
            self.table = struct.unpack_from("<12H", data, 2)
        size = min(len(data), pages * 512 - (512 - last if last else 0))
        self.image, self.behind = data[head * 16:size], data[size:]
        self.head = data[:head * 16]

    @property
    def memory(self):
        """How many bytes DOS must have free to start it."""
        return 256 + (len(self.image) + 15 & ~15) + self.least * 16


def packer(data):
    if data[:2] not in (b"MZ", b"ZM"):
        return next((who for mark, who in PACKERS[3:] if mark in data[:0x200]), None)
    exe = Exe(data)
    if PACKERS[0][0] in data and exe.image[exe.cs * 16 + exe.ip - 2:][:2] == b"RB":
        return "EXEPACK"                            # LINK.EXE has the text too, for its output
    return next((who for mark, who in PACKERS[1:] if mark in data[:0x400]), None)


def exepack(exe):
    at = exe.cs * 16
    if exe.ip not in (16, 18, 20):
        raise ToolError("an EXEPACK that this tool does not know")
    ip, cs, _, _, sp, ss, size = struct.unpack_from("<7H", exe.image, at)
    skip = struct.unpack_from("<H", exe.image, at + 14)[0] if exe.ip > 16 else 1
    src, out = at - (skip - 1) * 16, bytearray(size * 16)
    dst, packed = len(out), exe.image

    def take(n):
        nonlocal src
        src -= n
        if src < 0:
            raise ToolError("damaged")
        return packed[src:src + n]

    while src and packed[src - 1] == 0xFF:
        src -= 1
    while True:                                     # it is packed from the end to the start
        op = take(1)[0]
        n = struct.unpack("<H", take(2))[0]
        if op & 0xFE not in (0xB0, 0xB2) or n > dst:
            raise ToolError("damaged")
        dst -= n
        out[dst:dst + n] = take(1) * n if op & 0xFE == 0xB0 else take(n)
        if op & 1:
            break
    if dst > src:
        raise ToolError("damaged")
    out[:dst] = packed[:dst]                        # what was not worth packing
    mark = packed.find(PACKERS[0][0], at)
    pos, places = mark + len(PACKERS[0][0]), []
    for block in range(16):
        n, = struct.unpack_from("<H", packed, pos)
        places += [(block * 0x1000, off) for off in struct.unpack_from(f"<{n}H", packed, pos + 2)]
        pos += 2 + n * 2
    return bytes(out), places, (cs, ip, ss, sp)


def lzexe(exe, version):
    at, src = exe.cs * 16, exe.image
    if exe.ip != 14:
        raise ToolError("an LZEXE that this tool does not know")
    ip, cs, sp, ss, size = struct.unpack_from("<5H", src, at)
    pos, out = at - size * 16, bytearray()
    if pos < 0:
        raise ToolError("damaged")

    def word():
        nonlocal pos
        pos += 2
        return struct.unpack_from("<H", src, pos - 2)[0]

    def byte():
        nonlocal pos
        pos += 1
        return src[pos - 1]

    bits, left = word(), 16

    def bit():
        nonlocal bits, left
        b, left = bits & 1, left - 1
        bits >>= 1
        if not left:
            bits, left = word(), 16
        return b

    while True:
        if bit():
            out.append(byte())
            continue
        if bit():
            low, high = byte(), byte()
            back, n = 0x2000 - (low | (high & 0xF8) << 5), (high & 7) + 2
            if n == 2:
                n = byte() + 1
                if n == 1:
                    break
                if n == 2:                          # only a new segment for the unpacker
                    continue
        else:
            n = bit() << 1
            n = (n | bit()) + 2
            back = 256 - byte()
        if back > len(out):
            raise ToolError("damaged")
        for _ in range(n):
            out.append(out[-back])
    places = []
    if version == "09":
        pos = at + 0x19D
        for block in range(16):
            places += [(block * 0x1000, word()) for _ in range(word())]
    else:
        pos, where = at + 0x158, 0
        while True:
            n = byte() or word()
            if n == 1 and src[pos - 3:pos] == b"\0\1\0":
                break
            where += n or 0xFFF0
            places.append((where >> 4 & 0xF000, where - (where >> 4 & 0xF000) * 16)) if n else None
    return bytes(out), places, (cs, ip, ss, sp)


def unpack(data):
    """The program as it was before it was packed, as a new .EXE file."""
    exe, who = Exe(data), packer(data)
    try:
        if who == "EXEPACK":
            image, places, (cs, ip, ss, sp) = exepack(exe)
        elif who == "LZEXE":
            image, places, (cs, ip, ss, sp) = lzexe(exe, data[30:32].decode("latin1"))
        else:
            raise ToolError(f"packed with {who}, which this tool cannot undo" if who else
                            "not packed with EXEPACK or LZEXE")
    except (IndexError, struct.error):
        raise ToolError("damaged") from None
    if any(seg * 16 + off + 2 > len(image) for seg, off in places):
        raise ToolError("damaged")
    head = -(-(32 + 4 * len(places)) // 16)
    size = head * 16 + len(image)
    least = min(0xFFFF, max(0, exe.memory - 256 - len(image) + 15) // 16)
    new = struct.pack("<2s13H", b"MZ", size % 512, -(-size // 512), len(places), head, least,
                      max(least, exe.most), ss, sp, 0, ip, cs, 32, 0).ljust(32, b"\0")
    new += b"".join(struct.pack("<HH", off, seg) for seg, off in places)
    return new.ljust(head * 16, b"\0") + image + exe.behind


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("program")
    p.add_argument("-o", "--output", required=True)
    a = p.parse_args()
    with open(a.program, "rb") as f:
        data = f.read()
    try:
        new = unpack(data)
    except ToolError as e:
        raise ToolError(f"{a.program}: {e}") from None
    with open(a.output, "wb") as f:
        f.write(new)
    print(f"wrote {a.output}: {len(data)} bytes were {len(new)} before {packer(data)}")


if __name__ == "__main__":
    run(main)
