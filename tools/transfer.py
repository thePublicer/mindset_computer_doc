#!/usr/bin/env python3
"""Send files between this computer and a Mindset over its RS-232 module, both ways.

  transfer.py com transfer.com                      the Mindset's end; run it there: TRANSFER
  transfer.py install PORT                          or send it over the cable: first type
                                                    CTTY AUX on the Mindset
  transfer.py list PORT [B:*.COM]
  transfer.py send PORT game.com pic.com --to B:
  transfer.py get PORT B:NOTES.TXT A:*.BAT -d outdir
  transfer.py delete PORT B:OLD.TXT                 from the Mindset's disk, for good
  transfer.py quit PORT                             end TRANSFER on the Mindset

PORT is a serial port, such as /dev/tty.usbserial-10 or COM3, or tcp:2323 for an emulator that was
started with --rs232 tcp:2323. Both ends must use the same --baud, 9600 unless you change it.
"""
import argparse
import base64
import binascii
import os
import random
import re
import select
import socket
import struct
import sys
import time
import zlib

import makedisk
from mindset import ToolError, run

# examples/transfer.asm, compressed; tests assemble it to check that this is current
PROGRAM = zlib.decompress(base64.b64decode(
    "eNpFU11wE1UUvvvTu+lum0TRKChhM5aCCjWBERVCf4ACjhhKCrSUKdqfAOWnYTa7MMz4kLp2pmuKDzrqo9DaGcSO04c4kyxO"
    "mnSZ0M6YwfYBRHyAFpkt26ZCoUkosN5NUffh3jPf+b7znTP37ONfuhepe8kAlAvg5AUQeW25/BORckRKlstfoVv+2BJeknKo"
    "GKmKuLwTBojJTiCfgmqSVLM4dyBY/hACofkszXxeyjDBx9t5uB6SFP9WD0ldTGDBCsAXvruCZ0SF0O4PYK4RjdDrsJ4CSjJD"
    "KkZSYoJU44RExjAqhBAxUah+gQfLH0DAf6cxsSyMFgL1E1z7Uk1g6i5cvg7VHWQE7EAtbSEjGLq338G2FuLbSNxjw3dW4t4z"
    "+OYevO4hXv0isWUzUf8BsauZAKqIJaGJwsKLUw6yqqeQCjtTjl6aipLAGVeizwGNiGJANjNhz6CJ0grQEd6ZcnDWmGCJ2sDs"
    "9x36ffrklGZyP+Hr3ARfK+U6Jk0U0qqvY7IC1XMEEkfARqR5p/celJQIqEPxm5LZREk2mnKNuMYi+CYEvdxbhBDzAgIMBEZN"
    "RheuESVkvwejgJSRewVKTEsJw+EyiFmYQaslWoMaSVbrIFhuZoCwRLZaFhxpSQmXpxwDNdpFN87j2s9yBMasFtVCIIprJOxG"
    "nKWoqySchZgzrn1t+ITMRYwxcGXKEcC1TzfAImbgqTDnjE8KupEPls+iR3g+ZDYzIZuViWBoHqMAMKwuw3tQ17lhxN6mq6Wo"
    "/ckKXbUD+VeofoMbZauQ5w8IXqkn4QPDddKeLyvO6/zS/0ssuBTlC6NmDZkiXoL1+/c1HPiocRm1R/or6IFYY3g32skn4Io9"
    "ZNfg6MSRymWhl5aJjzBuo2Sbgd6QTYORCZB6oUEcggNiOoTAc9MwvWlT1820OEQOEHlIHMKnejLQGU8bNCKdVRZQ2jUydb7y"
    "1vwzztkMTP9XET3KDDxTR0+dZ/n5fumP9Pj9f6HoMJg6jwmO8dyRSqr03BJQugG+CuwUP+G8nbK5XxFuJOFDiGUVeaU+XVN0"
    "UyyfhgUBvCg3k4RzEKAK6lHAed19QkZtBtz77j4+424Q7uazgzSDtlM9BDiX8VQdOUCeWlFVpe4FHKu+gXYAcYTFMZoxssZv"
    "dBpsIAVTkgRZRaVBlAaqGQSyOeVAvRf5zzTod3YZY2JCwXhuX04psZuQjXiXnkLz78sqrrl8ziMgSdelZ/iF4G27qXQOjt/K"
    "KoPdFteNrj+dcbSuozcDxNsO63jmx6eKoCmusX7n312KUx+d6LrqHFv7bbdlfFr6TYl1APVDNFjnmEB2xvkKSZFGZQxE1rV3"
    "jgiLxXmcK5Ouj05iw+IYyMwiRkHvNNTgZTgNMaAuApwFYYXbxSwRKOjVYFbJob/Epfe70VO4i/kSdDtWOd10wOG8XSMNX6RB"
    "ZkJKHNVp7Fo9lhCvgX7td480LD0ylDEzo1pB/2dx3tQ1FMZTDm1WvgrDhWjj9gSaDvnWs7u9VZ7ardVedn9zk9DKck28r5Hd"
    "f8LP8axr9drGYrqujT/sF3iWP+w7vp59b53TyRrMVewCp5gu8fhZb+3qNWvXsMf9rcIxH3vQL7S3opNDorZAnliGeF5fU+vp"
    "MtbjP8UG+CYk5rmm9sBBH1d24jTrbzccimk/Ojm2xX/8hMCjDFsdaGF97a2BhQItvraTbe2H2JJahOWDLb5jPj4fIcLuZwUN"
    "ha/VkABAAwB0HRhfX18DQFHLFRT8A3pifZk="))

BLOCK = 1024
LEAD = 0.015                        # seconds of A5 first: the Mindset may be busy with its screen
UNKNOWN, EXISTS, DISK_FAIL, DISK_FULL, DAMAGED = 1, 80, 0xFD, 0xFE, 0xFF
ERRORS = {UNKNOWN: "TRANSFER.COM does not know this command; update it", 2: "no such file",
          3: "no such folder", 4: "too many open files", 5: "access denied (read-only or no room "
          "in the main folder)", 15: "no such drive", 19: "the disk is write-protected",
          EXISTS: "exists already; use --force to replace it",
          DISK_FAIL: "the disk cannot be used: missing, damaged or write-protected",
          DISK_FULL: "the disk is full"}
CLOCK = 93750                       # the module's 1.5 MHz / 16


class SerialPort:
    """A serial port on macOS or Linux, or a TCP connection to an emulator."""

    def __init__(self, name, baud):
        self.baud, self.sock, self.fd = baud, None, None
        if name.lower().startswith("tcp:"):
            host, _, port = name[4:].rpartition(":")
            if not port.isdigit():
                raise ToolError(f"{name}: write tcp:2323 or tcp:host:2323")
            self.sock = socket.create_connection((host or "127.0.0.1", int(port)), 10)
            self.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            self.sock.settimeout(60)
            self.fd = self.sock.fileno()
        elif os.name == "nt":
            self.open_windows(name)
        else:
            self.open_unix(name)

    def open_windows(self, name):
        try:
            import serial
            self.serial = serial.Serial(name, self.baud, timeout=0, write_timeout=60)
        except ImportError:
            raise ToolError("on Windows this needs pyserial: pip install pyserial")
        except serial.SerialException as e:
            raise ToolError(str(e))

    def open_unix(self, name):
        import array
        import fcntl
        import termios
        self.fd = os.open(name, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
        try:
            a = termios.tcgetattr(self.fd)
        except termios.error:
            os.close(self.fd)
            raise ToolError(f"{name} is not a serial port")
        a[0], a[1], a[3] = termios.IGNBRK, 0, 0                 # raw: no translation, no echo
        a[2] = termios.CS8 | termios.CREAD | termios.CLOCAL     # 8N1, no handshake lines
        a[6][termios.VMIN], a[6][termios.VTIME] = 0, 0
        speed = getattr(termios, f"B{self.baud}", None)
        a[4] = a[5] = speed or termios.B9600
        termios.tcsetattr(self.fd, termios.TCSANOW, a)
        if speed is None:                                       # a rate that is not standard
            try:
                if sys.platform == "darwin":
                    fcntl.ioctl(self.fd, 0x80085402, array.array("L", [self.baud]))
                else:                                           # Linux: termios2 with BOTHER
                    t = array.array("i", [0] * 64)
                    fcntl.ioctl(self.fd, 0x802C542A, t)
                    t[2] = t[2] & ~0o10017 | 0o10000
                    t[9] = t[10] = self.baud
                    fcntl.ioctl(self.fd, 0x402C542B, t)
            except OSError:
                raise ToolError(f"{name} cannot do {self.baud} baud")
        termios.tcflush(self.fd, termios.TCIOFLUSH)

    def write(self, data):
        if self.sock:
            self.sock.sendall(data)
        elif self.fd is None:
            self.serial.write(data)
        else:
            while data:
                select.select([], [self.fd], [], 60)
                data = data[os.write(self.fd, data):]

    def read(self, seconds):
        """What has arrived, or nothing after this time."""
        if self.fd is None:
            self.serial.timeout = seconds
            return self.serial.read(1) + self.serial.read(self.serial.in_waiting)
        if not select.select([self.fd], [], [], seconds)[0]:
            return b""
        data = os.read(self.fd, 4096)
        if not data:
            raise ToolError("the connection was closed")
        return data

    def close(self):
        if self.sock:
            # Reset the connection: Mindset_Rust waits on one that was closed politely.
            try:
                self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
            except OSError:
                pass                                    # it is gone already
            self.sock.close()
        elif self.fd is None:
            self.serial.close()
        else:
            os.close(self.fd)


class MindsetError(ToolError):
    def __init__(self, code, what, errors=ERRORS):
        self.code = code
        super().__init__(f"{what}: {errors.get(code, f'DOS error {code}')}")


class Link:
    """Requests to TRANSFER.COM, repeated until a good answer arrives."""
    TRIES = 20
    PROGRAM, ERRORS = "TRANSFER", ERRORS

    def __init__(self, port, patience=30):
        self.port, self.patience = port, patience       # seconds the disk may take
        self.number, self.buffer, self.repeats = random.randrange(256), b"", 0
        self.old = False                                # the Mindset's half lacks folders and deleting

    def frame(self, command, data):
        body = struct.pack("<BcH", self.number, command, len(data)) + data
        lead = max(8, int(self.port.baud / 10 * LEAD))
        return b"\xA5" * lead + b"\x5A" + body + struct.pack("<H", binascii.crc_hqx(body, 0))

    def answer(self, limit):
        """(number, status, data) of the next good answer; None if damaged or too late."""
        while True:
            at = self.buffer.find(b"\xA5\x5A")
            if at >= 0:
                body = self.buffer[at + 2:]
                if len(body) >= 4:
                    size = struct.unpack_from("<H", body, 2)[0]
                    if size > BLOCK:
                        return None
                    if len(body) >= size + 6:
                        self.buffer = body[size + 6:]
                        crc, = struct.unpack_from("<H", body, size + 4)
                        if binascii.crc_hqx(body[:size + 4], 0) != crc:
                            return None
                        return body[0], body[1], body[4:size + 4]
            left = limit - time.monotonic()
            # Once an answer has started, a gap means that part of it is lost.
            new = self.port.read(max(0, min(left, 1.5) if at >= 0 else left))
            if not new:
                return None
            self.buffer += new

    def ask(self, command, data=b"", what="Mindset", tries=None, patience=None):
        self.number = (self.number + 1) % 256
        for attempt in range(tries or self.TRIES):
            if attempt:
                self.repeats += 1
                while self.port.read(0.3):              # let the line go quiet
                    pass
            self.buffer = b""
            frame = self.frame(command, data)
            self.port.write(frame)
            travel = (len(frame) + BLOCK + 20) * 10 / self.port.baud
            limit = time.monotonic() + travel + (patience or self.patience)
            while True:
                got = self.answer(limit)
                if got is None or got[1] == DAMAGED:
                    break                               # send it again
                if got[0] == self.number:
                    if got[1]:
                        raise MindsetError(got[1], what, self.ERRORS)
                    return got[2]
        raise ToolError(f"no answer from the Mindset. Is {self.PROGRAM} running there, at the same "
                        "baud rate, and is the cable a null-modem one?")

    def hello(self):
        # A first try can get lost while the Mindset is still starting.
        data = self.ask(b"H", tries=5, patience=2)
        if len(data) < 4 or data[0] != 1:
            raise ToolError("TRANSFER on the Mindset is another version; update it")

    # -- files

    def list(self, pattern):
        """[(name, size, time, date)] of files."""
        return [f[:4] for f in self.search(b"F", pattern)]

    def list_all(self, pattern):
        """The same with folders among them, each with True for a folder at the end."""
        try:
            files = self.search(b"G", pattern)
            if not files and not self.dots and re.search(r"[^:\\/][\\/][^\\/]*$", pattern):
                raise MindsetError(3, pattern)          # DOS 2 itself does not say so
            return files
        except MindsetError as e:
            if e.code != UNKNOWN:                       # an older TRANSFER.COM
                raise
            self.old = True
            return self.search(b"F", pattern)

    def search(self, command, pattern):
        self.dots = False                               # DOS lists . and .. in all folders but the main one
        files, data = [], self.ask(command, dos_path(pattern), pattern)
        while data:
            for i in range(0, len(data) - 21, 22):
                attribute, t, d, size, name = struct.unpack_from("<BHHI13s", data, i)
                name = name.split(b"\0")[0].decode("cp437")
                if name in (".", ".."):
                    self.dots = True
                else:
                    files.append((name, size, t, d, bool(attribute & 0x10)))
            data = self.ask(b"N", what=pattern)
        return files

    def delete(self, name):
        self.ask(b"X", dos_path(name), name)

    def send(self, data, name, stamp, force=False, progress=lambda done: None):
        self.ask(b"C", bytes([force]) + dos_path(name), name)
        try:
            for i in range(0, len(data), BLOCK):
                self.ask(b"W", data[i:i + BLOCK], name)
                progress(min(i + BLOCK, len(data)))
            self.ask(b"E", struct.pack("<HH", *stamp), name)
        except MindsetError:
            self.ask(b"D")                              # delete the unfinished file
            raise

    def get(self, name, progress=lambda done, size: None):
        t, d, size = struct.unpack("<HHI", self.ask(b"O", dos_path(name), name))
        data = bytearray()
        while part := self.ask(b"R", what=name):
            data += part
            progress(len(data), size)
        self.ask(b"E", what=name)
        if len(data) != size:
            raise ToolError(f"{name}: got {len(data)} of {size} bytes; is the disk damaged?")
        return bytes(data), t, d


def dos_path(text):
    try:
        raw = text.upper().replace("/", "\\").encode("cp437")
    except UnicodeEncodeError:
        raw = b""
    if not raw or len(raw) > 78 or min(raw) <= 32:
        raise ToolError(f"{text}: not a DOS file name")
    return raw


def folder_of(name):
    """The drive and folder part of a DOS name."""
    return name[:max(name.rfind(c) for c in ":\\/") + 1]


def local_name(name):
    """A name from the Mindset that is safe to use here."""
    if not re.fullmatch(r"[^\\/:*?\"<>|\x00-\x20.]{1,8}(\.[^\\/:*?\"<>|\x00-\x20.]{1,3})?", name):
        raise ToolError(f"the Mindset sent a strange file name: {name!r}")
    return name


def unix_time(t, d):
    try:
        return time.mktime((1980 + (d >> 9), d >> 5 & 15, d & 31, t >> 11, t >> 5 & 63,
                            (t & 31) * 2, 0, 0, -1))
    except (ValueError, OverflowError):
        return None


def script(program):
    """DEBUG commands that make TRANSFER.COM."""
    return [f"E {0x100 + i:X} " + " ".join(f"{b:X}" for b in program[i:i + 16])
            for i in range(0, len(program), 16)] + [
            "R CX", f"{len(program):X}", "N TRANSFER.COM", "W"]


class Prompt:
    """DOS after CTTY AUX: type commands and check every character that comes back."""

    def __init__(self, port):
        self.port = port

    def until(self, end, seconds):
        """Everything up to a text, or what there is after this time."""
        got, limit = b"", time.monotonic() + seconds
        while not got.endswith(end) and (left := limit - time.monotonic()) > 0:
            got += self.port.read(left)
        return got

    def type(self, line, end, seconds=20):
        """Type a line and wait for the next prompt; returns what DOS printed."""
        for _ in range(5):
            for char in line.encode():
                self.port.write(bytes([char]))
                if self.until(bytes([char]), 2) != bytes([char]):
                    break
            else:
                self.port.write(b"\r")
                got = self.until(end, seconds)
                if not got.endswith(end):
                    raise ToolError(f"no answer to {line!r}; DOS printed "
                                    f"{got.decode('cp437').strip()!r}")
                return got
            self.port.write(b"\x1B")                    # Esc: start this line again
            self.until(b"\0", 0.5)
        raise ToolError("no answer. Did you type CTTY AUX, and is the cable a null-modem one with "
                        "the handshake lines?")


def show(text, end=False):
    if sys.stdout.isatty():
        print("\r" + text.ljust(60), end="\n" if end else "", flush=True)
    elif end:
        print(text)


def send(link, a):
    if a.to and folder_of(a.to) != a.to:
        a.to += "\\"
    jobs = []
    for path in a.files:
        packed = makedisk.dos_name(path).decode()
        name = packed[:8].rstrip() + ("." + packed[8:].rstrip()).rstrip(".")
        if name in (n for _, n in jobs):
            raise ToolError(f"two files would be called {name}")
        jobs.append((path, name))
        if not os.path.isfile(path):
            raise ToolError(f"{path}: no such file")
    link.hello()
    for path, name in jobs:
        with open(path, "rb") as f:
            data = f.read()
        name, start = a.to + name, time.monotonic()
        link.send(data, name, makedisk.dos_time(os.path.getmtime(path)), a.force,
                  lambda done: show(f"{name}  {done} of {len(data)}"))
        finish(f"sent {name}", len(data), start)


def finish(text, size, start):
    rate = size / max(time.monotonic() - start, 0.001)
    show(f"{text}  {size} bytes, {rate:.0f} bytes/s", True)


def get(link, a):
    link.hello()
    os.makedirs(a.dir, exist_ok=True)
    names = []
    for name in a.names:
        found = [folder_of(name) + f[0] for f in link.list(name)]
        if not found:
            raise ToolError(f"{name}: no such file on the Mindset")
        names += found
    targets = [os.path.join(a.dir, local_name(n[len(folder_of(n)):])) for n in names]
    if len(set(targets)) < len(targets):
        raise ToolError("two of these files have the same name; get them into separate folders")
    for path in targets:
        if os.path.exists(path) and not a.force:
            raise ToolError(f"{path} exists; use --force to replace it")
    for name, path in zip(names, targets):
        start = time.monotonic()
        data, t, d = link.get(name, lambda done, size: show(f"{name}  {done} of {size}"))
        with open(path, "wb") as f:
            f.write(data)
        when = unix_time(t, d)
        if when is not None:
            os.utime(path, (when, when))
        finish(f"got {path}", len(data), start)


def show_line(done, count):
    show(f"line {done} of {count}")


def install(port, debug, progress=show_line):
    dos = Prompt(port)
    dos.until(b"\0", 0.5)                               # the prompt from CTTY itself
    dos.type("", b">")
    try:
        dos.type(debug, b"-")
    except ToolError as e:
        dos.type("CTTY CON", b"\n", 2)
        raise ToolError(f"{e}. Is DEBUG.COM on this disk? See --debug")
    lines = script(PROGRAM)
    for i, line in enumerate(lines):
        got = dos.type(line, b":" if line == "R CX" else b"-")
        if b"rror" in got or b"nsufficient" in got:
            raise ToolError(f"DEBUG said {got.decode('cp437').strip()!r}")
        progress(i + 1, len(lines))
    dos.type("Q", b">")
    for char in b"CTTY CON\r":                          # its answer goes to the screen
        port.write(bytes([char]))
        port.read(0.5)


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)

    def add(name, text, port=True):
        s = sub.add_parser(name, help=text)
        if port:
            s.add_argument("port")
            s.add_argument("--baud", type=int, default=9600, help="default 9600")
        return s
    s = add("com", "write the program for the Mindset", port=False)
    s.add_argument("output")
    s.add_argument("--force", action="store_true", help="replace an existing file")
    s = add("install", "send that program over the cable")
    s.add_argument("--debug", default="DEBUG", help="where DEBUG is, such as A:DEBUG")
    s = add("list", "show files on the Mindset")
    s.add_argument("pattern", nargs="?", default="*.*")
    s = add("send", "copy files to the Mindset")
    s.add_argument("files", nargs="+")
    s.add_argument("--to", default="", help="drive or folder, such as B:")
    s.add_argument("--force", action="store_true", help="replace files on the Mindset")
    s = add("get", "copy files from the Mindset")
    s.add_argument("names", nargs="+", help="DOS names; * and ? work")
    s.add_argument("-d", "--dir", default=".", help="folder to put them in")
    s.add_argument("--force", action="store_true", help="replace files here")
    s = add("delete", "delete files on the Mindset")
    s.add_argument("names", nargs="+", help="full DOS names, without * or ?")
    add("quit", "end TRANSFER on the Mindset")
    a = p.parse_args()

    if a.command == "com":
        if os.path.exists(a.output) and not a.force:
            raise ToolError(f"{a.output} exists; use --force to replace it")
        with open(a.output, "wb") as f:
            f.write(PROGRAM)
        print(f"wrote {a.output} ({len(PROGRAM)} bytes)")
        return
    real = check_baud(a.baud)
    if real:
        print(f"note: the Mindset's nearest rate to {a.baud} baud is {real:.0f}")
    port = SerialPort(a.port, a.baud)
    try:
        link = Link(port)
        if a.command == "install":
            install(port, a.debug)
            show("TRANSFER.COM is on the Mindset. Type TRANSFER there.", True)
        elif a.command == "send":
            send(link, a)
        elif a.command == "get":
            get(link, a)
        elif a.command == "list":
            link.hello()
            files = link.list_all(a.pattern)
            for name, size, t, d, is_dir in files:
                print(f"{name:12} {'<DIR>' if is_dir else size:>8}  {1980 + (d >> 9)}-{d >> 5 & 15:02}-{d & 31:02} "
                      f"{t >> 11:02}:{t >> 5 & 63:02}")
            print(f"{sum(not f[4] for f in files)} files")
        elif a.command == "delete":
            for name in a.names:
                if re.search(r"[*?]", name):
                    raise ToolError(f"{name}: write the whole name; * and ? do not work here")
            link.hello()
            for name in a.names:
                link.delete(name)
                print(f"deleted {name.upper()}")
        else:
            link.ask(b"Q")
            print("TRANSFER has ended")
        if link.repeats:
            print(f"{link.repeats} blocks had to be sent again")
    finally:
        port.close()


def check_baud(baud):
    """Refuse a rate that the Mindset cannot do. Its real rate if that is over 1% off."""
    if not 50 <= baud <= CLOCK:
        raise ToolError(f"the Mindset can do 50 to {CLOCK} baud")
    real = CLOCK / max(1, (CLOCK + baud // 2) // baud)
    if abs(real / baud - 1) > 0.03:
        raise ToolError(f"the Mindset cannot do {baud} baud; its nearest rate is {real:.0f}")
    return real if abs(real / baud - 1) > 0.01 else None


if __name__ == "__main__":
    run(main)
