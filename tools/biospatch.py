#!/usr/bin/env python3
"""Fix flaws in the Mindset BIOS, using your own ROM dump.

  biospatch.py list boot.rom                      BIOS version, checksum and patches
  biospatch.py apply boot.rom joystick -o new.rom
  biospatch.py checksum edited.rom -o new.rom     repair the checksum after your own changes
  biospatch.py split new.rom -d eproms            low (even) and high (odd) EPROM files

Works with a 38 KB or 70 KB boot.rom, or a bare 32 KB or 64 KB BIOS. The input file is never
changed. No ROMs are included here.
"""
import argparse
import os
import struct
import zlib

from disasm import bios_of
from mindset import ToolError, run

VERSIONS = {0x3D8445CE: "1.07 (M1001)", 0x82A211DB: "2.10 (Mindset II)"}


def word_sum(bios):
    """The self-test adds every 16-bit word; a good BIOS gives 0."""
    return sum(struct.unpack(f"<{len(bios) // 2}H", bios)) & 0xFFFF


def fix_checksum(bios):
    """Adjust the unused last word so the self-test passes."""
    out = bytearray(bios)
    last = struct.unpack_from("<H", out, len(out) - 2)[0]
    struct.pack_into("<H", out, len(out) - 2, (last - word_sum(out)) & 0xFFFF)
    return bytes(out)


class Code:
    """Machine code placed at a fixed offset in the BIOS segment."""

    def __init__(self, origin):
        self.origin, self.out, self.labels, self.jumps = origin, bytearray(), {}, []

    def b(self, text):
        self.out += bytes.fromhex(text)
        return self

    def call(self, target):
        self.out += b"\xE8" + struct.pack("<H", (target - self.origin - len(self.out) - 3) & 0xFFFF)
        return self

    def short(self, opcode, label):
        self.jumps.append((len(self.out) + 1, label))
        return self.b(opcode + "00")

    def label(self, name):
        self.labels[name] = len(self.out)
        return self

    def done(self):
        for pos, label in self.jumps:
            self.out[pos] = self.labels[label] - pos - 1
        return bytes(self.out)


def packets(isr, mcu_read, int09, free):
    """Keep joystick and mouse packets away from programs that take over INT 09h.

    The keyboard also sends joystick and mouse movement as a 6xh byte and four more, and the
    BIOS calls INT 09h for each byte. A PC program there takes them for keys, and the BIOS
    misses them. This hands packets straight to the BIOS; keys still go through INT 09h.
    """
    c = Code(free)
    # Replaces "int 9 / in al,dx" in the INT 0Fh handler. DS is the BIOS data segment.
    c.b("06 33C0 8EC0 26A12600 07")         # ax = segment of the INT 09h handler
    c.b("8CCA 3BC2").short("74", "key")     # still the BIOS's own? nothing to do
    c.b("803E483F00").short("75", "packet")         # in the middle of a packet?
    c.b("B08C").call(mcu_read)              # received byte -> AH
    c.b("80E4F0 80FC60").short("75", "key")         # 6xh starts a packet
    c.label("packet").b("9C 0E").call(int09).short("EB", "out")     # pushf / push cs / call
    c.label("key").b("CD09")
    c.label("out").b("BA8282 EC C3")        # al = System MCU status / ret
    code = c.done()
    # The jump that skips the keyboard part landed on that "in al,dx"; AL already holds the status.
    return [(isr + 0x0E, bytes.fromhex("7417"), bytes.fromhex("7418")),
            (isr + 0x25, bytes.fromhex("CD09EC"), Code(isr + 0x25).call(free).done()),
            (free, b"\xFF" * len(code), code)]


# name: (description, {size of the BIOS it is for: edits})
PATCHES = {
    "joystick": ("joystick and mouse movement no longer reaches PC programs as key presses",
                 {0x8000: packets(0x14D0, 0x1450, 0x0645, 0x7E70),
                  0x10000: packets(0x1450, 0x13C9, 0x0610, 0x8780)}),
}


def state(bios, name):
    """'applied', 'not applied', or 'does not fit' when the BIOS has something else there."""
    edits = PATCHES[name][1].get(len(bios), [])
    for nth, answer in ((2, "applied"), (1, "not applied")):
        if edits and all(bios[e[0]:e[0] + len(e[nth])] == e[nth] for e in edits):
            return answer
    return "does not fit"


def original(bios):
    """The BIOS with every known patch taken out again, for recognizing its version."""
    out = bytearray(bios)
    for name, (_, versions) in PATCHES.items():
        if state(bios, name) == "applied":
            for at, old, _ in versions[len(bios)]:
                out[at:at + len(old)] = old
    return fix_checksum(out)


def version(bios):
    return VERSIONS.get(zlib.crc32(original(bios)))


def apply(bios, names):
    if not version(bios):
        raise ToolError("this BIOS is not one the patches were made for (1.07 or 2.10)")
    out = bytearray(bios)
    for name in names:
        if name not in PATCHES:
            raise ToolError(f"no patch called {name}; there is: {', '.join(PATCHES)}")
        now = state(out, name)
        if now != "not applied":
            raise ToolError(f"{name}: already applied" if now == "applied" else f"{name}: {now}")
        for at, _, new in PATCHES[name][1][len(out)]:
            out[at:at + len(new)] = new
    return fix_checksum(out)


def write_new(path, data, source):
    if os.path.exists(path) and os.path.samefile(path, source):
        raise ToolError("choose an output file other than the input")
    with open(path, "wb") as f:
        f.write(data)
    print(f"wrote {path}")


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("list", "apply", "checksum", "split"):
        s = sub.add_parser(name)
        s.add_argument("rom")
        if name == "apply":
            s.add_argument("patches", nargs="+", metavar="patch")
        if name in ("apply", "checksum"):
            s.add_argument("-o", "--output", required=True)
        if name == "split":
            s.add_argument("-d", "--dir", default=".")
    a = p.parse_args()
    with open(a.rom, "rb") as f:
        rom = f.read()
    bios = bios_of(rom)
    if not bios:
        raise ToolError(f"{a.rom} is not a boot.rom or a complete 32 or 64 KB BIOS")
    if a.cmd == "list":
        print(f"BIOS:     {version(bios) or 'unknown version'}")
        print(f"checksum: {'ok' if word_sum(bios) == 0 else 'WRONG, the self-test will stop'}")
        for name, (what, _) in PATCHES.items():
            print(f"{name}: {state(bios, name) if version(bios) else 'does not fit'} - {what}")
    elif a.cmd == "split":
        if word_sum(bios):
            raise ToolError("the checksum is wrong; repair it first with: biospatch.py checksum")
        os.makedirs(a.dir, exist_ok=True)
        paths = [os.path.join(a.dir, n) for n in ("bios_lo.bin", "bios_hi.bin")]
        for path in paths:
            if os.path.exists(path):
                raise ToolError(f"{path} exists, nothing written")
        for i, path in enumerate(paths):
            write_new(path, bios[i::2], a.rom)
    else:
        new = apply(bios, a.patches) if a.cmd == "apply" else fix_checksum(bios)
        write_new(a.output, new + rom[len(bios):], a.rom)


if __name__ == "__main__":
    run(main)
