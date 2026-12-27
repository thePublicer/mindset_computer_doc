"""Read and write animated GIFs."""
import struct

from mindset import ToolError


def unlzw(data, min_bits, want):
    """GIF's LZW -> color indices."""
    clear, end = 1 << min_bits, (1 << min_bits) + 1
    base = [bytes([i]) for i in range(clear)] + [b"", b""]
    table, bits, last = list(base), min_bits + 1, None
    out, acc, have = bytearray(), 0, 0
    for byte in data:
        acc |= byte << have
        have += 8
        while have >= bits:
            code = acc & (1 << bits) - 1
            acc >>= bits
            have -= bits
            if code == clear:
                table, bits, last = list(base), min_bits + 1, None
                continue
            if code == end or len(out) >= want:
                return bytes(out[:want])
            if last is None:
                entry = table[code] if code < clear else None
            elif code < len(table):
                entry = table[code]
            else:
                entry = last + last[:1] if code == len(table) else None
            if not entry:
                raise ToolError("damaged GIF")
            out += entry
            if last is not None and len(table) < 4096:
                table.append(last + entry[:1])
                if len(table) == 1 << bits and bits < 12:
                    bits += 1
            last = entry
    return bytes(out[:want])


def lzw(indices, min_bits):
    clear, end = 1 << min_bits, (1 << min_bits) + 1
    out, acc, have = bytearray(), 0, 0
    codes, bits, word = {}, min_bits + 1, None
    size = end + 1                          # next free code

    def put(code):
        nonlocal acc, have
        acc |= code << have
        have += bits
        while have >= 8:
            out.append(acc & 255)
            acc >>= 8
            have -= 8
    put(clear)
    for i in indices:
        if word is None:
            word = i
        elif (word, i) in codes:
            word = codes[word, i]
        else:
            put(word)
            if size < 4096:
                codes[word, i] = size
                if size == 1 << bits:
                    bits += 1
                size += 1
            else:
                put(clear)
                codes, bits, size = {}, min_bits + 1, end + 1
            word = i
    if word is not None:
        put(word)
    put(end)
    if have:
        out.append(acc & 255)
    return bytes(out)


def read(path):
    """Yield (rows of (r, g, b, a), delay in 1/100 s) for every frame."""
    with open(path, "rb") as f:
        data = f.read()
    if data[:6] not in (b"GIF87a", b"GIF89a"):
        raise ToolError(f"{path} is not a GIF")
    try:
        yield from frames(data)
    except (IndexError, struct.error):
        raise ToolError(f"{path}: damaged GIF") from None


def frames(data):
    def palette(flags, pos):
        n = 2 << (flags & 7) if flags & 0x80 else 0
        return [(*data[pos + i * 3:pos + i * 3 + 3], 255) for i in range(n)], pos + n * 3

    def blocks(pos):
        out = bytearray()
        while data[pos]:
            out += data[pos + 1:pos + 1 + data[pos]]
            pos += 1 + data[pos]
        return bytes(out), pos + 1
    width, height, flags = struct.unpack_from("<HHB", data, 6)
    shared, pos = palette(flags, 13)
    empty = (0, 0, 0, 0)
    canvas = [[empty] * width for _ in range(height)]
    clear, delay, dispose = None, 0, 0
    while data[pos] != 0x3B:
        if data[pos] == 0x21:
            kind = data[pos + 1]
            body, pos = blocks(pos + 2)
            if kind == 0xF9:
                delay, dispose = struct.unpack_from("<H", body, 1)[0], body[0] >> 2 & 7
                clear = body[3] if body[0] & 1 else None
            continue
        if data[pos] != 0x2C:
            raise ToolError("damaged GIF")
        left, top, w, h, flags = struct.unpack_from("<HHHHB", data, pos + 1)
        colors, pos = palette(flags, pos + 10)
        colors = colors or shared
        bits = data[pos]
        if not 1 <= bits <= 11:
            raise ToolError("damaged GIF")
        body, pos = blocks(pos + 1)
        pixels = unlzw(body, bits, w * h)
        order = range(h)
        if flags & 0x40:                    # interlaced
            order = [*range(0, h, 8), *range(4, h, 8), *range(2, h, 4), *range(1, h, 2)]
        before = [row[:] for row in canvas] if dispose == 3 else None
        for n, y in enumerate(order):
            if top + y < height:
                row = canvas[top + y]
                for x, i in enumerate(pixels[n * w:(n + 1) * w][:max(0, width - left)], left):
                    if i != clear:
                        row[x] = colors[i]
        yield [row[:] for row in canvas], delay
        if dispose == 2:
            for row in canvas[top:top + h]:
                span = len(row[left:left + w])
                row[left:left + w] = [empty] * span
        elif dispose == 3:
            canvas = before
        clear, delay, dispose = None, 0, 0


def write(path, width, height, colors, images):
    """images: (left, top, rows of indices, delay in 1/100 s). They paint over each other."""
    bits = max(2, (len(colors) - 1).bit_length())
    table = b"".join(bytes(c) for c in colors).ljust(3 << bits, b"\0")
    with open(path, "wb") as f:
        f.write(b"GIF89a" + struct.pack("<HHBBB", width, height, 0xF0 | bits - 1, 0, 0) + table
                + b"\x21\xFF\x0BNETSCAPE2.0\x03\x01\x00\x00\x00")
        for left, top, rows, delay in images:
            f.write(b"\x21\xF9\x04\x04" + struct.pack("<HBB", delay, 0, 0) + b"\x2C"
                    + struct.pack("<HHHHB", left, top, len(rows[0]), len(rows), 0) + bytes([bits]))
            body = lzw(bytes(i for row in rows for i in row), bits)
            for i in range(0, len(body), 255):
                f.write(bytes([len(body[i:i + 255])]) + body[i:i + 255])
            f.write(b"\0")
        f.write(b";")
