"""Shared Mindset facts and helpers: modes, palette words, pixel packing, PNG, .COM output."""
import struct
import zlib

FRAME_HZ = 59.94  # Display Interrupt rate

# mode: (width, height, bits per pixel)   -- INT EFh / AH=00h
MODES = {
    0: (320, 200, 1), 1: (320, 200, 2), 2: (320, 200, 4), 3: (640, 200, 1),
    4: (640, 200, 2), 5: (320, 400, 2), 6: (640, 400, 1),
}

# Standard RGBI monitor colors, indexed by the IRGB nibble.
RGBI = [(0, 0, 0), (0, 0, 170), (0, 170, 0), (0, 170, 170),
        (170, 0, 0), (170, 0, 170), (170, 85, 0), (170, 170, 170),
        (85, 85, 85), (85, 85, 255), (85, 255, 85), (85, 255, 255),
        (255, 85, 85), (255, 85, 255), (255, 255, 85), (255, 255, 255)]


class ToolError(Exception):
    """A problem the user can fix; printed without a traceback."""


def run(main):
    """Run a tool's main(), turning expected failures into one-line errors."""
    try:
        main()
    except (ToolError, OSError) as e:
        raise SystemExit(f"error: {e}")


# ---------------------------------------------------------------- palette

def expand3(c):
    """3-bit channel -> 8 bits, the way the VDP expands it."""
    return (c << 5) | (c << 2) | (c >> 1)


def to3(v):
    return min(7, max(0, round(v * 7 / 255)))


def nearest_rgbi(rgb):
    return min(range(16), key=lambda i: dist(RGBI[i], rgb))


def dist(a, b):
    return 3 * (a[0] - b[0]) ** 2 + 6 * (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2


def palette_word(r, g, b, irgb=None, key=0):
    """Pack 3-bit r, g, b into a dual Monitor/TV word. irgb=None picks the nearest."""
    if irgb is None:
        irgb = nearest_rgbi((expand3(r), expand3(g), expand3(b)))
    return (irgb << 12) | (key << 9) | (b << 6) | (g << 3) | r


def word_rgb(word):
    """The 8-bit TV / analog RGB color of a palette word."""
    return tuple(expand3((word >> s) & 7) for s in (0, 3, 6))


# ---------------------------------------------------------------- pixels

def pack_rows(rows, bpp, even=False):
    """Rows of color indices -> MSB-first packed bytes. even=True pads to word stride."""
    out = bytearray()
    per = 8 // bpp
    for row in rows:
        line = bytearray()
        for x in range(0, len(row), per):
            byte = 0
            for i in range(per):
                byte = (byte << bpp) | (row[x + i] if x + i < len(row) else 0)
            line.append(byte)
        if even and len(line) & 1:
            line.append(0)
        out += line
    return bytes(out)


def unpack_rows(data, width, height, bpp):
    stride = (width * bpp + 7) // 8
    mask, per = (1 << bpp) - 1, 8 // bpp
    if len(data) < stride * height:
        raise ToolError(f"need {stride * height} bytes of pixels, got {len(data)}")
    return [[(data[y * stride + x // per] >> (8 - bpp - (x % per) * bpp)) & mask
             for x in range(width)] for y in range(height)]


# ---------------------------------------------------------------- PNG

def write_png(path, rows):
    """rows: lists of (r, g, b)."""
    raw = b"".join(b"\0" + bytes(c for px in row for c in px) for row in rows)

    def chunk(tag, body):
        return (struct.pack(">I", len(body)) + tag + body
                + struct.pack(">I", zlib.crc32(tag + body)))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n"
                + chunk(b"IHDR", struct.pack(">IIBBBBB", len(rows[0]), len(rows), 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def read_png(path):
    """Return rows of (r, g, b, a). Handles every non-interlaced PNG type."""
    with open(path, "rb") as f:
        data = f.read()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ToolError(f"{path} is not a PNG (on a Mac: sips -s format png IN --out OUT.png)")
    pos, idat, plte, trns, head = 8, b"", b"", b"", None
    while pos + 8 <= len(data):
        n, tag = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + n]
        pos += n + 12
        if tag == b"IHDR":
            head = struct.unpack(">IIBBBBB", body)
        elif tag == b"PLTE":
            plte = body
        elif tag == b"tRNS":
            trns = body
        elif tag == b"IDAT":
            idat += body
    if not head:
        raise ToolError(f"{path}: damaged PNG")
    w, h, depth, ctype, _, _, interlace = head
    if interlace:
        raise ToolError(f"{path}: interlaced PNGs are not supported, re-save without interlacing")
    chans = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ctype]
    stride, bpp = (w * chans * depth + 7) // 8, max(1, chans * depth // 8)
    try:
        raw = zlib.decompress(idat)
    except zlib.error as e:
        raise ToolError(f"{path}: damaged PNG ({e})")
    if len(raw) < (stride + 1) * h:
        raise ToolError(f"{path}: truncated PNG")
    prev, rows = bytearray(stride), []
    for y in range(h):
        start = y * (stride + 1)
        filt, line = raw[start], bytearray(raw[start + 1:start + 1 + stride])
        for i in range(stride):
            a = line[i - bpp] if i >= bpp else 0
            b = prev[i]
            c = prev[i - bpp] if i >= bpp else 0
            if filt == 1:
                line[i] = (line[i] + a) & 255
            elif filt == 2:
                line[i] = (line[i] + b) & 255
            elif filt == 3:
                line[i] = (line[i] + (a + b) // 2) & 255
            elif filt == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        prev = line
        if depth == 8:
            vals = line
        elif depth == 16:
            vals = line[0::2]
        else:
            m = (1 << depth) - 1
            vals = [(line[i * depth // 8] >> (8 - depth - i * depth % 8)) & m
                    for i in range(w * chans)]
            if ctype == 0:
                vals = [v * 255 // m for v in vals]
        row = []
        for x in range(w):
            px = vals[x * chans:(x + 1) * chans]
            if ctype == 3:
                i = px[0]
                row.append((*plte[i * 3:i * 3 + 3], trns[i] if i < len(trns) else 255))
            elif chans <= 2:
                row.append((px[0], px[0], px[0], px[1] if chans == 2 else 255))
            else:
                row.append((*px[:3], px[3] if chans == 4 else 255))
        rows.append(row)
    return rows


# ---------------------------------------------------------------- .COM files

class Com:
    """Tiny two-pass machine-code writer, for DOS .COM programs unless origin says otherwise."""
    MAX = 0xFE00  # leaves room for the PSP and a stack in the 64 KB segment

    def __init__(self, origin=0x100):
        self.code, self.labels, self.fixups = bytearray(), {}, []
        self.origin = origin

    def b(self, *values):
        self.code += bytes(values)
        return self

    def data(self, blob):
        self.code += blob
        return self

    def w(self, value):
        """16-bit immediate or the address of a label."""
        if isinstance(value, str):
            self.fixups.append((len(self.code), value, 2))
            value = 0
        self.code += struct.pack("<H", value & 0xFFFF)
        return self

    def rel(self, label):
        """8-bit relative jump target."""
        self.fixups.append((len(self.code), label, 1))
        return self.b(0)

    def call(self, label):
        self.b(0xE8)
        self.fixups.append((len(self.code), label, -2))
        self.code += b"\0\0"
        return self

    def jmp(self, label):
        self.b(0xE9)
        self.fixups.append((len(self.code), label, -2))
        self.code += b"\0\0"
        return self

    def label(self, name):
        self.labels[name] = self.origin + len(self.code)
        return self

    def build(self):
        if len(self.code) > self.MAX:
            raise ToolError(f"program would be {len(self.code)} bytes; a .COM file holds "
                            f"{self.MAX}. Use less data.")
        for pos, name, kind in self.fixups:
            target = self.labels[name]
            if kind == 2:
                self.code[pos:pos + 2] = struct.pack("<H", target)
            elif kind == -2:
                self.code[pos:pos + 2] = struct.pack("<h", target - (self.origin + pos + 2))
            else:
                self.code[pos:pos + 1] = struct.pack("b", target - (self.origin + pos + 1))
        return bytes(self.code)

    # Fragments shared by the generated programs.
    def print_msg(self):
        return self.b(0xB4, 0x09, 0xBA).w("msg").b(0xCD, 0x21)    # DOS print string

    def hook_frames(self):
        """Count frames from the late VBLANK interrupt (0Dh). The BIOS's own Display
        Interrupt callback (INT EFh/0Fh) is never called in text modes."""
        self.b(0xB8, 0x0D, 0x35, 0xCD, 0x21)                       # DOS get vector
        self.b(0x89, 0x1E).w("old").b(0x8C, 0x06).w("oldseg")
        return self.b(0xBA).w("isr").b(0xB8, 0x0D, 0x25, 0xCD, 0x21)

    def unhook_frames(self):
        self.b(0x1E, 0xC5, 0x16).w("old")                          # push ds / lds dx,[old]
        return self.b(0xB8, 0x0D, 0x25, 0xCD, 0x21, 0x1F)

    def exit(self):
        return self.b(0xB8, 0x00, 0x4C, 0xCD, 0x21)

    def frame_isr(self):
        """Count the frame, then let the BIOS handle the interrupt."""
        self.label("isr").b(0x2E, 0xFF, 0x06).w("frames")
        self.b(0x2E, 0xFF, 0x2E).w("old")
        return self.label("old").w(0).label("oldseg").w(0).label("frames").w(0)

    def message(self, text):
        safe = "".join(c if " " <= c <= "~" and c != "$" else "?" for c in text)
        return self.label("msg").data(safe.encode("ascii") + b"\r\n$")


def c_array(name, data, ctype="unsigned char", per_line=12):
    size = 2 if "short" in ctype else 1
    items = [f"0x{v:0{size * 2}X}" for v in data]
    lines = [", ".join(items[i:i + per_line]) for i in range(0, len(items), per_line)]
    return f"{ctype} {name}[{len(items)}] = {{\n    " + ",\n    ".join(lines) + "\n};\n"


def c_name(text):
    name = "".join(c if c.isascii() and c.isalnum() else "_" for c in text)
    return name if name and not name[0].isdigit() else "_" + name
