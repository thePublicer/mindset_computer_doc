#!/usr/bin/env python3
"""Show and change the settings that a Mindset keeps while it is switched off.

  nvram.py show my.nvram                               an emulator's 32-byte file
  nvram.py show 346D                                   the four digits SETNVRAM.COM prints
  nvram.py create my.nvram --display monitor           a new file; the rest is standard
  nvram.py set my.nvram --position 7,7 --beeper on --in-place
  nvram.py set my.nvram --boot disk,cart1,cart2 -o new.nvram
  nvram.py com setnvram.com --position 7,7             a program for a real Mindset
  nvram.py com settings.com                            only show the settings there
  nvram.py com undo.com --raw 346D                     puts old settings back

Use the file with: mindset --bios boot.rom --nvram my.nvram
"""
import argparse
import os

from mindset import ToolError, run

SIZE, CONFIG, POSITION = 32, 0x1D, 0x1E
BEEPER, VALID, TV = 0x40, 0x20, 0x10       # bits of the configuration byte
STANDARD = 0x34                             # what the BIOS stores after a power failure
DAYS = "Sunday Monday Tuesday Wednesday Thursday Friday Saturday".split()
# examples/setnvram.asm; tests assemble it to check that this is current
PROGRAM = bytes.fromhex(
    "eb05ff00000000fcb09de8ab00727e88e3b09ee8a200727588e7bf1702e87e00ba0d02b409cd21f6c3207503bb34"
    "6d221e02010a1e0301803e04010074048a3e0501803e0601007450bf2902e84f00b09d88dce867007235b09e88fc"
    "e85e00722cb09de85200722538dc7526b09ee84700721a38fc751b88f8b403cdee88d8c0e8062401b436cdeeba1e"
    "02eb08ba5e02eb03ba9102b409cd21b8004ccd2188d8e8020088f8d41086e0e8020088e004303c3976020407aac3"
    "53b308eb0353b30a515288c789c1ba2affed50b80100efba82825131c9eca802e0fb752088f8ee31c9ec84d8e0fb"
    "751459ba808280fb087505ec88c5eb0388e8eef8eb0259f99c5b58ba2affef88ec539d5a595bc353657474696e67"
    "733a20303030300d0a244368616e67656420746f20303030302e20446973706c617920616e6420626f6f74206f72"
    "646572206368616e676520616674657220416c742b52657365742e245468652053797374656d204d435520646f65"
    "73206e6f7420616e737765722e20497320746869732061204d696e647365743f245468652073657474696e677320"
    "646964206e6f7420737461792e20436865636b207468656d207769746820416c742b53797320436f6e6669672e24")


def boot_order(config):
    """The devices in the order the BIOS tries them. It starts the disk wherever no cartridge is due."""
    if not config & VALID:
        config = 4
    ranks = config & 3, config >> 2 & 3
    order = ["cart1" if rank == ranks[0] else "cart2" if rank == ranks[1] else "disk" for rank in range(3)]
    return list(dict.fromkeys(order))


def boot_bits(text):
    order = [part.strip() for part in text.lower().split(",")]
    if len(set(order)) != len(order) or not set(order) <= {"cart1", "cart2", "disk"} or "disk" not in order:
        raise ToolError("--boot takes disk, cart1 and cart2 in the order to try them, such as cart1,disk; "
                        "a cartridge you leave out is never started, but the disk has to be there")
    rank = {name: order.index(name) if name in order else 3 for name in ("cart1", "cart2")}
    return rank["cart1"] | rank["cart2"] << 2


def position_byte(text):
    try:
        x, y = (int(part) for part in text.split(","))
    except ValueError:
        x = y = -1
    if not (0 <= x <= 15 and 0 <= y <= 15):
        raise ToolError("--position takes X,Y from 0 to 15, such as 7,7")
    return y << 4 | x


def raw_bytes(text):
    try:
        data = bytes.fromhex(text)
    except ValueError:
        data = b""
    if len(data) != 2:
        raise ToolError(f"{text}: expected four digits as printed by SETNVRAM.COM, such as 346D")
    return data


def changes(a):
    """The options -> (bits of the configuration to keep, bits to set, new position or None)"""
    if a.raw:
        if a.display or a.beeper or a.boot or a.position:
            raise ToolError("--raw replaces all the settings, so it cannot be used with the others")
        config, position = raw_bytes(a.raw)
        return 0, config, position
    keep, bits = 0xFF, VALID
    for value, mask, new in ((a.display, TV, TV if a.display == "tv" else 0),
                             (a.beeper, BEEPER, BEEPER if a.beeper == "on" else 0),
                             (a.boot, 15, boot_bits(a.boot) if a.boot else 0)):
        if value:
            keep, bits = keep & ~mask, bits | new
    return keep, bits, position_byte(a.position) if a.position else None


def apply(data, change):
    keep, bits, position = change
    out = bytearray(data)
    if not out[CONFIG] & VALID:             # as the BIOS does after a power failure
        out[CONFIG], out[POSITION] = STANDARD, 0x6D
    out[CONFIG] = out[CONFIG] & keep | bits
    if position is not None:
        out[POSITION] = position
    return bytes(out)


def standard():
    """A file as Mindset_Rust makes it: noon on Sunday, April 1, 1984, screen in the middle."""
    data = bytearray(SIZE)
    data[2:9] = 0, 0, 12, 1, 1, 4, 84
    data[CONFIG], data[POSITION] = STANDARD, 0x77
    return bytes(data)


def describe(config, position):
    lines = [f"Settings      {config:02X}{position:02X}"]
    if not config & VALID:
        return lines + ["Not valid: the power was lost. The Mindset will start with its System",
                        "Configuration screen and the standard settings."]
    return lines + [f"Display       {'TV' if config & TV else 'monitor'}",
                    f"Beeper        {'on' if config & BEEPER else 'off'}",
                    f"Boot order    {', '.join(boot_order(config))}",
                    f"Position      {position & 15},{position >> 4}  (across, down; 0 to 15)"]


def describe_clock(data):
    second, minute, hour, day, date, month, year = data[2:9]
    if not (second < 60 and minute < 60 and hour < 24 and 1 <= day <= 7 and 1 <= date <= 31
            and 1 <= month <= 12 and year < 100):
        return ["Clock         not set"]
    return [f"Clock         {DAYS[day - 1]} {1900 + year}-{month:02}-{date:02} {hour:02}:{minute:02}:{second:02}"
            + (" (marked as not set)" if data[1] & 1 else "")]


def read(path):
    with open(path, "rb") as f:
        data = f.read(SIZE + 1)
    if len(data) != SIZE:
        raise ToolError(f"{path}: the settings file has {SIZE} bytes. (Cartridge memory files are larger.)")
    return data


def write(path, data, force):
    if os.path.exists(path) and not force:
        raise ToolError(f"{path} exists; use --force to replace it")
    new = path + ".new"                     # so a failure cannot leave half a file
    with open(new, "wb") as f:
        f.write(data)
    os.replace(new, path)


def program(change):
    keep, bits, position = change
    out = bytearray(PROGRAM)
    out[2:7] = keep, bits, position is not None, position or 0, 1
    return bytes(out)


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("show", help="explain a file or the digits from SETNVRAM.COM")
    s.add_argument("file")
    s = sub.add_parser("create", help="make a new settings file for an emulator")
    s.add_argument("output")
    s.add_argument("--force", action="store_true", help="replace an existing file")
    s = sub.add_parser("set", help="change a settings file")
    s.add_argument("file")
    g = s.add_mutually_exclusive_group(required=True)
    g.add_argument("-o", "--output", help="write to a new file")
    g.add_argument("--in-place", action="store_true", help="change the file itself")
    s = sub.add_parser("com", help="make a program that shows or changes the settings of a real Mindset")
    s.add_argument("output")
    s.add_argument("--force", action="store_true", help="replace an existing file")
    for name in ("create", "set", "com"):
        s = sub.choices[name]
        s.add_argument("--display", choices=("tv", "monitor"), help="BIOS 2.10 has only tv")
        s.add_argument("--beeper", choices=("on", "off"))
        s.add_argument("--boot", metavar="ORDER", help="such as cart1,cart2,disk")
        s.add_argument("--position", metavar="X,Y", help="0 to 15 each; 0,0 is top left")
        s.add_argument("--raw", metavar="HEX", help="both setting bytes, such as 346D")
    a = p.parse_args()

    if a.cmd == "show":
        if os.path.exists(a.file) or len(a.file) != 4:
            data = read(a.file)
            print("\n".join(describe(data[CONFIG], data[POSITION]) + describe_clock(data)))
        else:
            print("\n".join(describe(*raw_bytes(a.file))))
        return
    change = changes(a)
    if a.cmd == "com":
        if not a.output.lower().endswith(".com"):
            raise ToolError("output must end in .com")
        if change == (0xFF, VALID, None):       # as assembled it only prints the settings
            write(a.output, PROGRAM, a.force)
            print(f"wrote {a.output}. It shows the settings and changes nothing.")
            return
        write(a.output, program(change), a.force)
        print(f"wrote {a.output}. It prints the old settings first: note them down to be able to go back.")
        return
    data = apply(standard() if a.cmd == "create" else read(a.file), change)
    path = a.output or a.file
    write(path, data, a.force if a.cmd == "create" else a.in_place)
    print("\n".join([f"wrote {path}"] + describe(data[CONFIG], data[POSITION])))


if __name__ == "__main__":
    run(main)
