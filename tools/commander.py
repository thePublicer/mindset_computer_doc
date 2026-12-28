#!/usr/bin/env python3
"""Mindset Commander: move files between this computer, disk images and a Mindset, in a window.

  commander.py                              opens in your web browser
  commander.py ~/mindset demo.img           what the left and the right side show at first
  commander.py ~/mindset tcp:2323           a serial port, or an emulator's, on the right

A side shows a folder, the inside of an .img or .imd floppy image, or the drives of a Mindset that
runs TRANSFER (see transfer.py). Only this computer can use the window. Press Ctrl+C here, or Quit
in the window, to end it.
"""
import argparse
import contextlib
import glob
import hmac
import io
import json
import os
import re
import secrets
import shutil
import signal
import sys
import threading
import time
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import diskcheck
import imd
import makedisk
import transfer
from mindset import ToolError, run

HERE = os.path.dirname(os.path.abspath(__file__))
IMAGES = (".img", ".ima", ".dsk", ".imd")
LARGEST = 32 << 20                          # of a file dropped into the window


class Cancelled(ToolError):
    def __init__(self):
        super().__init__("stopped")


class Watched:
    """A serial port that knows when the line is dead, and whose waiting can be stopped."""

    def __init__(self, port, stop):
        self.port, self.baud, self.stop, self.dead = port, port.baud, stop, False

    @contextlib.contextmanager
    def watching(self):
        try:
            yield
        except (ToolError, OSError):
            self.dead = True
            raise

    def write(self, data):
        with self.watching():
            self.port.write(data)

    def read(self, seconds):
        limit = time.monotonic() + seconds
        while True:
            if self.stop.is_set():
                raise Cancelled()
            left = limit - time.monotonic()
            with self.watching():
                data = self.port.read(max(0, min(left, 0.25)))
            if data or left <= 0.25:
                return data

    def close(self):
        self.port.close()


def date_text(seconds):
    try:
        return time.strftime("%Y-%m-%d %H:%M", time.localtime(seconds))
    except (ValueError, OverflowError, OSError, TypeError):
        return ""


def shorten(name, used):
    """A DOS name for a file with a longer one, such as MYLETTER.TXT for "My letter to Ann.txt"."""
    base, dot, ext = name.upper().rpartition(".")
    if not base:
        base, ext = ext, ""
    base, ext = ("".join(c for c in part if c in makedisk.OK) for part in (base, ext))
    base, ext = base or "FILE", "." + ext[:3] if ext else ""
    for tail in [""] + [f"~{i}" for i in range(1, 100)]:
        if (short := base[:8 - len(tail)] + tail + ext) not in used:
            return short
    raise ToolError(f"{name}: not a DOS 8.3 file name, rename it first")


def short_name(name):
    """The name that a file gets on a DOS disk."""
    raw = makedisk.dos_name(name).decode()
    return raw[:8].rstrip() + ("." + raw[8:].rstrip()).rstrip(".")


# ---------------------------------------------------------------- the three kinds of place
# Each has: names(names) as they will be there, list(), read(name) -> (data, seconds),
# and "with place.writing() as put: put(name, data, seconds, replace, progress)".

class Folder:
    """A folder of this computer."""

    def __init__(self, path):
        self.path = os.path.abspath(os.path.expanduser(path or "~"))
        if not os.path.isdir(self.path):
            raise ToolError(f"{self.path}: there is no such folder")
        self.key = ("folder", os.path.realpath(self.path))

    def list(self):
        entries = []
        with os.scandir(self.path) as found:
            for e in found:
                if e.name.startswith("."):
                    continue
                try:
                    is_dir, info = e.is_dir(), e.stat()
                except OSError:                         # a link that leads nowhere
                    continue
                entries.append({"name": e.name, "size": info.st_size, "date": date_text(info.st_mtime),
                                "dir": is_dir, "image": not is_dir and e.name.lower().endswith(IMAGES)})
        up = os.path.dirname(self.path)
        return {"title": self.path, "entries": entries,
                "up": None if up == self.path else {"kind": "folder", "path": up}}

    def names(self, names):
        for name in names:
            if not name.strip(". ") or re.search(r'[\\/\x00-\x1f]', name) or os.name == "nt" and \
                    re.search(r'[:*?"<>|]', name):
                raise ToolError(f"{name!r} cannot be a file name here")
        return list(names)

    def taken(self, names):
        return [n for n in names if os.path.lexists(os.path.join(self.path, n))]

    def read(self, name, progress):
        path = os.path.join(self.path, *self.names([name]))
        if not os.path.isfile(path):
            raise ToolError(f"{name}: no such file")
        if os.path.getsize(path) > LARGEST:
            raise ToolError(f"{name} is too large for a Mindset")
        with open(path, "rb") as f:
            return f.read(), os.path.getmtime(path)

    @contextlib.contextmanager
    def writing(self):
        yield self.put

    def put(self, name, data, seconds, replace, progress):
        path = os.path.join(self.path, name)
        if os.path.isdir(path):
            raise ToolError(f"{name} is a folder here")
        if os.path.lexists(path) and not replace:
            raise ToolError(f"{name} exists already")
        new = f"{path}.{secrets.token_hex(4)}.new"      # so a failure cannot leave half a file
        try:
            with open(new, "xb") as f:
                f.write(data)
            if seconds is not None:
                with contextlib.suppress(OSError, OverflowError, ValueError):
                    os.utime(new, (seconds, seconds))
            os.replace(new, path)
        finally:
            with contextlib.suppress(FileNotFoundError):
                os.remove(new)


class Floppy:
    """A folder inside a floppy image. It is read again each time, so nothing here can be out of date."""

    def __init__(self, path, folder=""):
        self.path = os.path.abspath(os.path.expanduser(path))
        self.folder = folder.replace("\\", "/").strip("/").upper()
        self.real = os.path.realpath(self.path)         # where a link leads to
        with open(self.real, "rb") as f:
            self.raw = f.read(LARGEST + 1)
        if imd.is_imd(self.raw):
            self.img, self.notes = imd.decode(self.raw)
        else:
            self.img, self.notes = self.raw, []
        self.disk = makedisk.Disk(self.img)
        self.at = self.disk.folder(self.folder)
        self.key = ("disk", self.real, self.folder)

    def list(self):
        entries = []
        for _, name, attr, (date, clock), _, size in self.disk.entries(self.at):
            entries.append({"name": name, "size": size, "dir": bool(attr & 0x10), "image": False,
                            "date": date_text(transfer.unix_time(clock, date))})
        up = {"kind": "disk", "path": self.path, "folder": self.folder.rpartition("/")[0]} \
            if self.folder else {"kind": "folder", "path": os.path.dirname(self.path)}
        note = "Unusual disk: it can be read but not changed. Convert it to change a copy." if self.notes else ""
        return {"title": self.path + (" : " + self.folder if self.folder else ""), "entries": entries,
                "up": up, "free": len(self.disk.free()) * self.disk.per, "label": self.disk.label(),
                "note": note, "fixed": bool(self.notes), "size": len(self.img)}

    def names(self, names):
        out = [short_name(n) for n in names]
        for name in out:
            if out.count(name) > 1:
                raise ToolError(f"two files would be called {name}")
        return out

    def taken(self, names):
        return [n for n in names if self.disk.find(self.at, n)]

    def read(self, name, progress):
        e = self.disk.find(self.at, name)
        if not e or e[2] & 0x10:
            raise ToolError(f"{name}: no such file on this disk")
        _, _, _, (date, clock), cluster, size = e
        data = b"".join(self.disk.img[self.disk.where(c):self.disk.where(c) + self.disk.per]
                        for c in (self.disk.chain(cluster, name) if size else []))
        if len(data) < size:
            raise ToolError(f"{name}: damaged cluster chain")
        return bytes(data[:size]), transfer.unix_time(clock, date)

    @contextlib.contextmanager
    def writing(self):
        """The image is only written at the end, when everything has worked."""
        if self.notes:
            raise ToolError("this is not a plain disk, so changing it would lose data; convert it first")
        yield self.put
        self.save()

    def put(self, name, data, seconds, replace, progress):
        self.disk.add(name, data, time.time() if seconds is None else seconds, self.folder, replace)

    def save(self):
        with open(self.real, "rb") as f:
            if f.read() != self.raw:
                raise ToolError("another program has changed this image; look at it again first")
        if not os.path.lexists(self.real + ".bak"):     # the disk as it was before the first change
            shutil.copy2(self.real, self.real + ".bak")
        head = self.raw[:self.raw.index(b"\x1A")] if imd.is_imd(self.raw) else None
        makedisk.store(self.real, self.disk.image(), True, head)

    def delete(self, names):
        with self.writing():
            for name in names:
                self.disk.delete((self.folder + "/" if self.folder else "") + name)


class Mindset:
    """A drive or folder of the Mindset at the other end of the cable."""

    def __init__(self, link, path):
        if not link:
            raise ToolError("not connected to a Mindset")
        self.link, self.path = link, path.strip().upper().replace("/", "\\") or "A:"
        if self.path[-1] == ":":                        # DOS would take the folder it was last in
            self.path += "\\"
        if not re.fullmatch(r"[A-Z]:\\?([^\\:*?]+\\)*[^\\:*?]*", self.path):
            raise ToolError(f"{path}: write a drive or folder, such as B: or A:\\GAMES")
        self.prefix = self.path if self.path[-1] == "\\" else self.path + "\\"
        self.key = ("mindset", self.prefix)

    def list(self):
        entries = [{"name": name, "size": size, "dir": is_dir, "image": False,
                    "date": date_text(transfer.unix_time(t, d))}
                   for name, size, t, d, is_dir in self.link.list_all(self.prefix + "*.*")]
        up = {"kind": "mindset", "path": self.prefix[:-1].rpartition("\\")[0]} if self.prefix[3:] else None
        return {"title": self.path, "entries": entries, "up": up, "old": self.link.old,
                "note": "This is an older TRANSFER. Put the new one on the Mindset to see folders and "
                        "delete files." if self.link.old else "" if entries else
                "An empty disk looks the same as a drive that does not exist."
                if len(self.prefix) == 3 else ""}

    def delete(self, names):
        for name in names:
            self.link.delete(self.prefix + transfer.local_name(name))

    names = Floppy.names

    def taken(self, names):
        there = {f[0]: f[4] for f in self.link.list_all(self.prefix + "*.*")}
        for name in names:
            if there.get(name):
                raise ToolError(f"{name} is a folder there")
        return [n for n in names if n in there]

    def read(self, name, progress):
        try:
            data, t, d = self.link.get(self.prefix + transfer.local_name(name), lambda done, size: progress(done))
        except Cancelled:
            self.start_again()
            raise
        return data, transfer.unix_time(t, d)

    @contextlib.contextmanager
    def writing(self):
        yield self.put

    def put(self, name, data, seconds, replace, progress):
        stamp = makedisk.dos_time(time.time() if seconds is None else seconds)
        try:
            self.link.send(data, self.prefix + name, stamp, replace, progress)
        except Cancelled:
            self.start_again()
            raise

    def start_again(self):
        """TRANSFER closes its file then, and deletes one that is not finished."""
        self.link.port.stop.clear()
        self.link.hello()


# ---------------------------------------------------------------- what the window can ask for

class Commander:

    def __init__(self, sides=()):
        self.sides = list(sides)
        self.line = threading.RLock()                   # one user of the serial port at a time
        self.link = self.port_name = None
        self.baud = 9600
        self.job, self.job_lock = {"running": False}, threading.Lock()
        self.stop = threading.Event()

    def place(self, spec):
        kind = spec.get("kind")
        if kind == "folder":
            return Folder(spec.get("path", ""))
        if kind == "disk":
            return Floppy(spec["path"], spec.get("folder", ""))
        if kind == "mindset":
            return Mindset(self.link, spec.get("path", ""))
        raise ToolError("unknown place")

    @contextlib.contextmanager
    def using(self, *specs):
        """Keep others off the serial port while a Mindset is involved. Forget a line that is dead."""
        if not any(s.get("kind") == "mindset" for s in specs):
            yield
            return
        if not self.line.acquire(blocking=False):
            raise ToolError("the Mindset is busy; wait until the copying has ended")
        try:
            yield
        except (ToolError, OSError) as e:
            if self.link and self.link.port.dead:
                self.disconnect()
                raise ToolError(f"the line to the Mindset is gone ({e})")
            raise
        finally:
            self.line.release()

    @staticmethod
    def fit(place, names, renames):
        """(the names there, None), or (None, a question) about the first name that DOS cannot have."""
        out = []
        for name in names:
            try:
                out += place.names([str(renames.get(name, name))])
            except ToolError:
                if isinstance(place, Folder):
                    raise
                used = set(out) | {n.upper() for n in names}
                while place.taken([short := shorten(name, used)]):
                    used.add(short)
                return None, {"rename": name, "suggest": short}
        return place.names(out), None

    # -- one method for each request; the names are those in the window's code

    def do_start(self, q):
        return {"sides": self.sides, "home": os.path.expanduser("~"), "connected": self.port_name,
                "baud": self.baud, "job": self.job}

    def do_list(self, q):
        with self.using(q["place"]):
            out = self.place(q["place"]).list()
        out["entries"].sort(key=lambda e: (not e["dir"], e["name"].lower()))
        return out

    def do_ports(self, q):
        if os.name == "nt":
            try:
                from serial.tools import list_ports
            except ImportError:
                return {"ports": [], "note": "Serial ports on Windows need pyserial: pip install pyserial"}
            return {"ports": sorted(p.device for p in list_ports.comports())}
        names = "/dev/cu.*" if sys.platform == "darwin" else "/dev/tty[UA][SC][BM]*"
        return {"ports": sorted(p for p in glob.glob(names)
                                if not re.search("(?i)bluetooth|debug-console|wlan", p))}

    def do_connect(self, q):
        name, baud = str(q["port"]).strip(), int(q.get("baud") or 9600)
        if not name:
            raise ToolError("choose a port first")
        transfer.check_baud(baud)
        with self.using({"kind": "mindset"}):
            self.disconnect()
            port = Watched(transfer.SerialPort(name, baud), self.stop)
            try:
                link = transfer.Link(port)
                link.hello()
            except BaseException:
                port.close()
                raise
            self.link, self.port_name, self.baud = link, name, baud
        return {"connected": name}

    def do_disconnect(self, q):
        with self.using({"kind": "mindset"}):
            self.disconnect()
        return {}

    def disconnect(self):
        if self.link:
            with contextlib.suppress(OSError):
                self.link.port.close()
        self.link = self.port_name = None

    def do_copy(self, q):
        """Start copying; or say which files would be replaced, and do nothing."""
        source, target, names = q["from"], q["to"], [str(n) for n in q["names"]]
        with self.using(source, target):
            a, b = self.place(source), self.place(target)
            if a.key == b.key:
                raise ToolError("both sides show the same place")
            new, question = self.fit(b, names, q.get("renames", {}))
            if question:
                return question
            taken = b.taken(new)                        # this also refuses names of folders
            if taken and not q.get("replace"):
                return {"taken": taken}

        def work(note):
            count = 0
            with b.writing() as put:
                for name, there in zip(names, new):
                    slow = isinstance(a, Mindset)
                    note(name=name, count=count, of=len(names), done=0,
                         size=q.get("sizes", {}).get(name, 0) if slow else 0)
                    data, seconds = a.read(name, lambda done: note(done=done))
                    note(done=0, size=len(data))
                    put(there, data, seconds, bool(q.get("replace")), lambda done: note(done=done))
                    count += 1
            return f"Copied {diskcheck.plural(count, 'file')}."
        self.begin(work, source, target, stopped={
            "folder": "Stopped. Files that were finished are there.",
            "disk": "Stopped. The disk image was not changed.",
            "mindset": "Stopped. Files that were finished are there; the unfinished one was deleted."}[target["kind"]])
        return {"started": True}

    def do_install(self, q):
        name, baud = str(q["port"]).strip(), int(q.get("baud") or 9600)
        debug = str(q.get("debug") or "DEBUG")
        transfer.check_baud(baud)

        def work(note):
            note(name="TRANSFER.COM", count=0, of=1, done=0, size=0)
            self.disconnect()
            port = Watched(transfer.SerialPort(name, baud), self.stop)
            try:
                transfer.install(port, debug, lambda done, lines: note(
                    done=len(transfer.PROGRAM) * done // lines, size=len(transfer.PROGRAM)))
            finally:
                port.close()
            return "TRANSFER.COM is on the Mindset. Type TRANSFER there, then connect."
        self.begin(work, {"kind": "mindset"}, stopped="Stopped. The Mindset's keyboard may still be off; restart it.")
        return {"started": True}

    def begin(self, work, *specs, stopped):
        with self.job_lock:
            if self.job["running"]:
                raise ToolError("something is being copied already")
            self.job = job = {"running": True}
            self.stop.clear()

        def note(**news):
            job.update(news)
            if self.stop.is_set():
                raise Cancelled()

        def body():
            try:
                with self.using(*specs):
                    job["text"] = work(note)
            except Cancelled:
                job["error"] = stopped
            except (ToolError, OSError) as e:
                job["error"] = str(e)
            except Exception as e:                      # a mistake in here must not look like success
                job["error"] = f"unexpected problem: {type(e).__name__}: {e}"
            finally:
                with self.job_lock:
                    self.stop.clear()
                    job["running"] = False
        threading.Thread(target=body, daemon=True).start()

    def do_job(self, q):
        return dict(self.job)

    def do_cancel(self, q):
        with self.job_lock:
            if self.job["running"]:
                self.stop.set()
        return {}

    def do_delete(self, q):
        with self.using(q["place"]):
            place = self.place(q["place"])
            if isinstance(place, Folder):
                raise ToolError("delete files of this computer in its own file manager")
            place.delete([str(n) for n in q["names"]])
        return {}

    def image_path(self, q):
        folder = Folder(q["folder"])
        file, = folder.names([str(q["name"]).strip()])
        if not file.lower().endswith(IMAGES):
            file += ".img"
        return os.path.join(folder.path, file)

    def do_new(self, q):
        path = self.image_path(q)
        makedisk.store(path, makedisk.blank(), False)
        return {"place": {"kind": "disk", "path": path, "folder": ""}}

    def do_convert(self, q):
        path = self.image_path(q)
        img, notes = makedisk.load(q["path"])
        makedisk.store(path, img, False)
        return {"place": {"kind": "disk", "path": path, "folder": ""}, "notes": notes}

    def do_check(self, q):
        with REPORT, contextlib.redirect_stdout(io.StringIO()) as out:
            good = diskcheck.check(q["path"])
        return {"good": good, "report": out.getvalue()}

    def do_program(self, q):
        """TRANSFER.COM itself, for a disk."""
        return self.drop(q["place"], "TRANSFER.COM", transfer.PROGRAM, True)

    def drop(self, spec, name, data, replace, renames={}):
        if spec.get("kind") == "mindset":
            raise ToolError("copy files to the Mindset from a folder or a disk")
        place = self.place(spec)
        new, question = self.fit(place, [name], renames)
        if question:
            return question
        there, = new
        if not replace and place.taken([there]):
            return {"taken": [there]}
        with place.writing() as put:
            put(there, data, None, replace, None)
        return {}


REPORT = threading.Lock()                               # diskcheck prints; one report at a time


def handler(commander, token):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        timeout = 60

        def log_message(self, *args):
            pass

        def answer(self, code, data, kind="application/json"):
            if not isinstance(data, bytes):
                data = json.dumps(data).encode()
            self.send_response(code)
            for name, value in (("Content-Type", kind + "; charset=utf-8"), ("Content-Length", len(data)),
                                ("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff"),
                                ("Referrer-Policy", "no-referrer"), ("Content-Security-Policy",
                                 "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
                                 "connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")):
                self.send_header(name, str(value))
            self.end_headers()
            self.wfile.write(data)

        def ours(self):
            """Other web pages must not reach this, also not through a name that leads here."""
            port = self.server.server_address[1]
            return self.headers.get("Host") in (f"127.0.0.1:{port}", f"localhost:{port}")

        def do_GET(self):
            if not self.ours():
                self.answer(403, {"error": "not allowed"})
            elif self.path == "/":
                with open(os.path.join(HERE, "commander.html"), "rb") as f:
                    self.answer(200, f.read(), "text/html")
            else:
                self.answer(404, {"error": "not found"})

        def do_POST(self):
            size = self.headers.get("Content-Length", "")
            if not self.ours() or not hmac.compare_digest(self.headers.get("X-Token", "").encode(), token.encode()):
                self.close_connection = True
                self.answer(403, {"error": "this window belongs to an earlier start of commander.py; "
                                           "use the address that it shows now"})
                return
            if not size.isdigit() or int(size) > LARGEST:
                self.close_connection = True
                self.answer(400, {"error": "this file is too large"})
                return
            body, name = self.rfile.read(int(size)), self.path[1:]
            try:
                if name == "drop":
                    q = json.loads(urllib.parse.unquote(self.headers.get("X-Drop", "")))
                    out = commander.drop(q["place"], str(q["name"]), body, bool(q.get("replace")),
                                         q.get("renames", {}))
                elif name == "quit":
                    out = {}
                else:
                    work = getattr(commander, "do_" + name, None) if name.isalpha() else None
                    if not work:
                        self.answer(404, {"error": "not found"})
                        return
                    out = work(json.loads(body or b"{}"))
                self.answer(200, out)
                if name == "quit":
                    threading.Thread(target=self.server.shutdown, daemon=True).start()
            except (ToolError, OSError) as e:
                self.answer(400, {"error": str(e)})
            except (KeyError, TypeError, ValueError, AttributeError) as e:
                self.answer(400, {"error": f"bad request: {type(e).__name__}: {e}"})
    return Handler


def server(commander, token, port=0):
    s = ThreadingHTTPServer(("127.0.0.1", port), handler(commander, token))
    s.daemon_threads = True
    return s


def side(text):
    """What a word of the command line stands for."""
    if os.path.isdir(text):
        return {"kind": "folder", "path": os.path.abspath(text)}
    if os.path.isfile(text) and text.lower().endswith(IMAGES):
        return {"kind": "disk", "path": os.path.abspath(text), "folder": ""}
    if text.lower().startswith("tcp:") or re.fullmatch(r"(?i)COM\d+", text) or text.startswith("/dev/"):
        return {"kind": "mindset", "path": "A:", "port": text}
    raise ToolError(f"{text}: not a folder, a floppy image or a serial port")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("places", nargs="*", help="a folder, an image or a serial port for each side")
    p.add_argument("--baud", type=int, default=9600, help="for the serial port, default 9600")
    p.add_argument("--port", type=int, default=0, help="number in the address of the window; default: a free one")
    p.add_argument("--no-browser", action="store_true", help="only show the address")
    a = p.parse_args()
    if len(a.places) > 2:
        p.error("there are only two sides")
    transfer.check_baud(a.baud)
    commander = Commander([side(t) for t in a.places])
    commander.baud = a.baud
    token = secrets.token_urlsafe(24)
    s = server(commander, token, a.port)
    address = f"http://127.0.0.1:{s.server_address[1]}/#{token}"
    print(f"Mindset Commander: {address}\nKeep this running. Ctrl+C ends it.", flush=True)
    if not a.no_browser:
        webbrowser.open(address)
    # End properly, also when the terminal is closed: the Mindset must not keep half a file.
    for name in ("SIGTERM", "SIGHUP"):
        if hasattr(signal, name):
            signal.signal(getattr(signal, name), signal.default_int_handler)
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        print()
    finally:
        s.server_close()
        commander.stop.set()                            # do not leave half a file on the Mindset
        limit = time.monotonic() + 10
        while commander.job["running"] and time.monotonic() < limit:
            time.sleep(0.1)
        commander.disconnect()


if __name__ == "__main__":
    run(main)
