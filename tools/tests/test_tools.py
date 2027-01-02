"""Run from the repository root:  python3 -m unittest discover tools/tests"""
import base64
import binascii
import bisect
import contextlib
import copy
import html
import io
import itertools
import json
import os
import random
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import zipfile
from unittest import mock
import urllib.error
import urllib.request
import zlib

TOOLS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, TOOLS)
import accuracy, animate, basic, biospatch, blitinfo, bootrom, cartspeed, commander, cookdisk, cpuspeed, debugger, disasm, diskcheck, gameloader, gfxspeed, gif, hangfind, hwtest, imd, logo, makecart, makedisk, makefont, makegames, makeimage, makelevel, makesound, midi, nvram, palette, pccheck, ramcart, testdisk, transfer, unpack  # noqa: E401,E402
from mindset import (MODES, ToolError, pack_rows, palette_word, read_png, to3,  # noqa: E402
                     unpack_rows, word_rgb, write_png)
ASSEMBLER = shutil.which("yasm") or shutil.which("nasm")


def page_core(name):
    """The part of a web page that does not need a browser."""
    with open(os.path.join(TOOLS, name), encoding="utf-8") as f:
        return re.search(r'<script id="core">(.*?)</script>', f.read(), re.S).group(1)


def run_js(case, core, body):
    """Run JavaScript after a page's core and return its JSON result."""
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "t.js")
        if shutil.which("node"):
            cmd, wrap = ["node", path], "console.log(JSON.stringify(go()));"
        elif shutil.which("osascript"):        # part of macOS
            cmd, wrap = ["osascript", "-l", "JavaScript", path], "JSON.stringify(go());"
        else:
            case.skipTest("needs node or macOS to run JavaScript")
        with open(path, "w", encoding="utf-8") as f:
            f.write(core + "\nfunction go() {" + body + "}\n" + wrap)
        return json.loads(subprocess.run(cmd, check=True, capture_output=True, text=True).stdout)


def crossings_hz(samples):
    ups = [i for i in range(1, len(samples)) if samples[i - 1] <= 0 < samples[i]]
    return (len(ups) - 1) * makesound.RATE / (ups[-1] - ups[0])


class Sound(unittest.TestCase):
    def test_pitch(self):
        self.assertAlmostEqual(makesound.pitch("A4"), 440)
        self.assertAlmostEqual(makesound.pitch("C4"), 261.63, places=2)
        self.assertAlmostEqual(makesound.pitch("Bb3"), makesound.pitch("A#3"))
        self.assertEqual(makesound.count_for(100, 1), 664)
        with self.assertRaises(ToolError):
            makesound.count_for(5001, 1)
        for bad in ("H4", "C", "", "nan", "-5"):
            with self.assertRaises(ToolError):
                makesound.count_for(makesound.pitch(bad), 1)

    def test_preview_is_in_tune(self):
        self.assertAlmostEqual(crossings_hz(makesound.render(makesound.tone(440, 1, 200))),
                               440, delta=1)

    def test_effects_make_sound_and_fit_16_bits(self):
        for name, (_, make) in makesound.SFX.items():
            out = makesound.render(make())
            self.assertGreater(max(out), 500, name)
            self.assertLess(max(map(abs, out)), 32768, name)

    def test_song_events(self):
        s = makesound.parse_song("tempo 60\n1: A4 R A4/2\n2: C4/4")
        self.assertEqual(s.frames, 240)
        frame, mask, table = s.events[0]
        self.assertEqual((frame, mask), (0, 0xFFFF))
        self.assertEqual(struct.unpack_from("<H", table, 2)[0], round(440 * 65536 * 81 / 800000))
        self.assertEqual(s.events[-1][2][10:14], bytes(4))     # ends silent

    def test_song_errors(self):
        for bad in ("", "1: H4", "5: C4", "mode 4\n1: C4", "speed 3", "1: C4/x", "1: C4/nan"):
            with self.assertRaises(ToolError, msg=bad):
                makesound.parse_song(bad)


    def test_mode_3_swells_instead_of_popping(self):
        s = makesound.parse_song("mode 3\n6: A4")
        levels = [t[10] for _, _, t in s.events]
        self.assertEqual((levels[0], max(levels), levels[-1]), (0, 200, 0))
        self.assertLess(max(abs(a - b) for a, b in zip(levels, levels[1:])), 20)

    def test_com_events_rebuild_the_tables(self):
        s = makesound.parse_song("decay 1 2\n1: A4 B4 C5\n2: C4/3")
        table = bytearray(26)
        for (frame, mask, want), blob in zip(s.events, makesound.pack_events(s)):
            self.assertEqual(struct.unpack_from("<HH", blob), (frame, mask))
            for i in range(5, 5 + 2 * blob[4], 2):
                table[blob[i]] = blob[i + 1]
            self.assertEqual(bytes(table), want)

    def test_text_mode_timing(self):
        """The BIOS never calls INT EFh/0Fh handlers in text mode; use INT 0Dh."""
        code = makesound.sound_com(makesound.tone(440, 1, 200), "t")
        self.assertIn(b"\xB8\x0D\x25\xCD\x21", code)
        self.assertNotIn(b"\xB4\x0F\xCD\xEF", code)


def smf(*tracks, division=96, fmt=1):
    out = b"MThd" + struct.pack(">IHHH", 6, fmt, len(tracks), division)
    for t in tracks:
        t += b"\x00\xFF\x2F\x00"
        out += b"MTrk" + struct.pack(">I", len(t)) + t
    return out


class Midi(unittest.TestCase):
    def notes(self, *tracks, **kw):
        return [(round(a, 3), round(b, 3), p) for a, b, p, *_ in midi.read_notes(smf(*tracks, **kw))[0]]

    def test_running_status_and_tempo_from_another_track(self):
        # 60 bpm for one beat, then 120. Second note is ended by velocity 0.
        tempo = b"\x00\xFF\x51\x03\x0F\x42\x40" + b"\x60\xFF\x51\x03\x07\xA1\x20"
        tune = b"\x00\x90\x45\x40" + b"\x60\x45\x00" + b"\x00\x47\x40" + b"\x60\x47\x00"
        self.assertEqual(self.notes(tempo, tune), [(0, 1, 69), (1, 1.5, 71)])

    def test_pedal_smpte_and_drums(self):
        pedal = b"\x00\xB0\x40\x7F" + b"\x00\x90\x45\x40" + b"\x30\x80\x45\x00" + b"\x30\xB0\x40\x00"
        self.assertEqual(self.notes(pedal), [(0, 0.5, 69)])
        note = b"\x00\x90\x45\x40" + b"\x64\x80\x45\x00"
        self.assertEqual(self.notes(note, division=0xE728), [(0, 0.1, 69)])     # 25 fps x 40
        drum = smf(b"\x00\x99\x24\x40" + b"\x60\x89\x24\x00")
        self.assertEqual(midi.read_notes(drum), ([], 1))
        self.assertEqual(len(midi.read_notes(drum, {10})[0]), 1)

    def test_voices_never_overlap_and_outer_notes_win(self):
        chord = [(0, 60, p, 1) for p in (40, 50, 55, 60, 64, 80)]
        fitted, dropped, _ = midi.fit_voices(chord, (1, 2, 3, 4))
        self.assertEqual(dropped, 2)
        self.assertLessEqual({40, 80}, {n[3] for n in fitted})
        import random
        rng = random.Random(1)
        notes = [(s, s + rng.randrange(2, 90), rng.randrange(30, 90), 1)
                 for s in (rng.randrange(2000) for _ in range(800))]
        fitted, dropped, _ = midi.fit_voices(notes, (1, 2, 3, 4))
        for voice in range(1, 5):
            mine = sorted(n[1:3] for n in fitted if n[0] == voice)
            self.assertTrue(all(a[1] <= b[0] and a[0] < b[0] for a, b in zip(mine, mine[1:])))

    def test_damaged_files(self):
        good = smf(b"\x00\x90\x45\x40" + b"\x60\x80\x45\x00")
        for bad in (b"", b"RIFF", good[:10], good[:-6], smf(b"\x00\x45\x40"), smf(b"\xFF" * 9)):
            with self.assertRaises(ToolError):
                midi.read_notes(bad)
        with self.assertRaises(ToolError):
            makesound.midi_song(smf(b""))

    def test_song(self):
        sound, report = makesound.midi_song(smf(b"\x00\x90\x45\x40" + b"\x60\x80\x45\x00"))
        self.assertEqual(report, "1 notes on 4 voices")
        self.assertAlmostEqual(crossings_hz(makesound.render(sound)[:20000]), 440, delta=2)
        self.assertEqual(sound.events[-1][2][10:14], bytes(4))


class Playground(unittest.TestCase):
    """playground.html has its own copy of the sound engine; it must match makesound.py."""
    SONGS = [open(os.path.join(TOOLS, "examples", "ode_to_joy.txt"), encoding="utf-8").read(),
             "mode 3\ntempo 97.5\nvolume 180\n1: C4 Bb3/.5 R f#5/.1\n6: 100 A2/2.5",
             "mode 2\ntempo 150\ndecay 2 1.5\n1: C4 E4/.5 | R/.5 G4\n2: C3/2 G2\n3: E3/3",
             "tempo 240\ndecay 3 0.5\ndecay 1 2.5\n3: C4/9 | D4/.01 E4\n1: A4/3 ; end"]
    BAD = ["", "1: H4", "5: C4", "mode 4\n1: C4", "speed 3", "1: C4/x", "1: C4/nan", "x: C4",
           "tempo", "tempo 0\n1: C4", "1: 9999", "1: C4/9999"]

    @classmethod
    def setUpClass(cls):
        cls.core = page_core("playground.html")

    def js(self, body):
        return run_js(self, self.core, body)

    def test_program_template_is_current(self):
        want = makesound.sound_com(makesound.Sound(1, [], 0), "Mindset sound")[:-4]
        self.assertIn(want.hex(), self.core)

    def test_same_files(self):
        got = self.js("""const hex = b => Array.from(b, v => v.toString(16).padStart(2, "0")).join("");
            const all = Object.values(Mindset.PRESETS).map(Mindset.effect).concat(%s.map(Mindset.parseSong));
            return {names: Object.keys(Mindset.PRESETS),
                    out: all.map(s => [hex(Mindset.toCom(s)), Mindset.toHeader(s, "t"), Mindset.toAsm(s, "t")])};""" % json.dumps(self.SONGS))
        self.assertEqual(got["names"], list(makesound.SFX))
        sounds = [make() for _, make in makesound.SFX.values()] + list(map(makesound.parse_song, self.SONGS))
        for i, (sound, (com, header, asm)) in enumerate(zip(sounds, got["out"])):
            self.assertEqual(bytes.fromhex(com), makesound.sound_com(sound, "Mindset sound"), i)
            self.assertEqual(header, makesound.sound_header(sound, "t"), i)
            self.assertEqual(asm, makesound.sound_asm(sound, "t"), i)

    def test_same_preview(self):
        got = self.js("""const P = Mindset.PRESETS, song = Mindset.parseSong(%s);
            return ["laser", "coin", "siren", "warble"].map(n => Mindset.effect(P[n])).concat([song])
                .map(s => Array.from(Mindset.render(s)));""" % json.dumps(self.SONGS[1]))
        want = [makesound.SFX[n][1]() for n in ("laser", "coin", "siren", "warble")]
        for sound, samples in zip(want + [makesound.parse_song(self.SONGS[1])], got):
            self.assertEqual(samples, makesound.render(sound))

    def midi_files(self):
        """Random and damaged MIDI files, each with options for midi_song()."""
        r, out = random.Random(7), []
        for i in range(90):
            tracks = []
            for _ in range(r.randint(1, 4)):
                track = b""
                for _ in range(r.randint(5, 150)):
                    ch, kind = r.choice((0, 0, 1, 9, 5)), r.random()
                    track += r.choice((b"\x00", b"\x00", b"\x07", b"\x1E", b"\x60", b"\x81\x48"))
                    if kind < .75:
                        track += bytes((0x90 | ch, r.randint(20, 110), r.randint(0, 127) if kind < .45 else 0))
                    elif kind < .9:
                        track += bytes((0xB0 | ch, r.choice((64, 64, 7, 11, 10, 123, 120)), r.randint(0, 127)))
                    else:
                        track += r.choice((b"\xC0\x05", b"\xF0\x02\x01\xF7", b"\xFF\x51\x03\x05\x00\x00"))
                tracks.append(track)
            data = bytearray(smf(*tracks, division=r.choice((96, 480, 0xE728))))
            if i % 3 == 2:
                data[r.randrange(len(data))] = r.randrange(256)
                del data[r.randrange(8, len(data) * 2):]
            out.append((bytes(data), ({}, {"mode": 3, "transpose": 30}, {"channels": [1, 6]}, {"fade": 0})[i % 4]))
        return out

    def test_same_midi(self):
        files = self.midi_files()
        got = self.js("""const hex = b => Array.from(b, v => v.toString(16).padStart(2, "0")).join("");
            return %s.map(([d, o]) => { try { const s = Mindset.midiSong(new Uint8Array(d), o);
                return [hex(Mindset.toCom(s)), s.report, s.text]; } catch (e) { return [e.message]; } });"""
                      % json.dumps([[list(d), o] for d, o in files]))
        good = 0
        for i, ((data, opts), result) in enumerate(zip(files, got)):
            opts = dict(opts, channels=set(opts["channels"])) if "channels" in opts else opts
            try:
                sound, report = makesound.midi_song(data, **opts)
                com = makesound.sound_com(sound, "Mindset sound").hex()
            except ToolError as e:
                self.assertEqual(result, [str(e)], i)
                continue
            self.assertEqual(result[:2], [com, report], i)
            # The song text has the same notes at the same times; only the volumes are evened out.
            song, good = makesound.parse_song(result[2]), good + 1
            self.assertEqual(song.frames, sound.frames, i)
            pitches = [[[e[2][2:10] + e[2][16:20] for e in s.events if e[1] & 0xC3C and e[0] <= f][-1]
                        for f in range(0, min(s.frames, 3000), 7)] for s in (song, sound)]
            self.assertEqual(*pitches, i)
        self.assertGreater(good, 50)

    def play(self, program):
        """Read a program from "For BASIC" back: [[start, end, MIDI note, voice]] in seconds, and its length."""
        self.assertEqual(basic.to_program(program.encode())[1], [])
        self.assertLess(max(map(len, program.splitlines())), 250)
        texts, used = re.findall(r'DATA "(.*)"', program), re.search(r"READ (A\$[B-D$,]*)", program)
        voices, at, notes = len(used[1].split(",")) if used else 1, 0, []
        state = [{"T": 120, "L": 4} for _ in range(voices)]
        self.assertEqual(len(texts) % voices, 0)
        for i, text in enumerate(texts):
            v, mine, queue = i % voices, state[i % voices], 0
            now = at if v else 0
            if not v:
                at = now = end if i else 0
            for m in re.finditer(r"(MB)|([TVLO])(\d+)|([<>])|([A-GP])(#?)(\d*)(\.?)|(.)", text):
                self.assertIsNone(m[9], text)
                if m[2]:
                    mine[m[2]] = int(m[3])
                elif m[4]:
                    mine["O"] += 1 if m[4] == ">" else -1
                elif m[5]:
                    length, queue = 240 / mine["T"] / int(m[7] or mine["L"]) * (1.5 if m[8] else 1), queue + 1
                    if m[5] != "P":
                        self.assertIn(mine["O"], range(7))
                        notes.append([now, now + length, 36 + 12 * mine["O"] + "C D EF G A B".index(m[5]) + len(m[6]), v])
                    now += length
            self.assertTrue(mine["T"] in range(32, 256) and mine["V"] in range(256))
            if not v:
                end = now
            self.assertLessEqual(now, end + 1e-6)                        # voice 1 is as long as any
            if not used:
                self.assertLessEqual(queue, 34)
                self.assertRegex(text, "P(64|48)$")                       # BASIC drops this one
        return sorted(notes), end

    def test_basic(self):
        """The PLAY texts have the notes of the file, at the right time."""
        r, files = random.Random(3), []
        for i in range(12):
            tracks, want = [], []
            for ch in range(1 + i % 4):
                track, at = b"", 0
                for _ in range(60):
                    key, beats = r.randint(40 + ch * 12, 51 + ch * 12), r.choice((24, 48, 48, 96, 144) if i % 2 else (32, 32, 96))
                    track += bytes((0, 0x90 | ch, key, 100, beats - 8, 0x80 | ch, key, 0)) if beats < 128 else \
                        bytes((0, 0x90 | ch, key, 100, 0x81, beats - 8 - 128, 0x80 | ch, key, 0))
                    track += b"\x08\xB0\x01\x00"
                    want.append((at, key))
                    at += beats
                tracks.append(track)
            files.append((smf(*tracks, division=96), sorted(want)))
        got = self.js("return %s.map(d => ['', '1'].map(b => Mindset.toBasic({midi: new Uint8Array(d)}, 'T', b).text));"
                      % json.dumps([list(d) for d, _ in files]))
        for (_, want), (every, melody) in zip(files, got):
            notes, _ = self.play(every)
            heard = {(round(a * 192), key) for a, _, key, _ in notes}   # 96 ticks are half a second
            self.assertLessEqual(set(want), heard)
            tune, _ = self.play(melody)
            self.assertLessEqual({(round(a * 192), key) for a, _, key, _ in tune}, set(want) | heard)

    def test_basic_from_a_song(self):
        got = self.js("""return %s.map(t => { try { return Mindset.toBasic({song: t}, "T", "").text; } catch (e) { return e.message; } });"""
                      % json.dumps(self.SONGS + ["1: R/4", "tempo 999\n1: C4/.01 C4", "tempo 5\n1: C4 C8", "1: C0 C4"]))
        notes, end = self.play(got[0])
        self.assertEqual([n[2] for n in notes if n[3] == 0][:8], [64, 64, 65, 67, 67, 65, 64, 62])
        self.assertAlmostEqual(end, 60 / 132 * 32, delta=.1)
        self.assertEqual(got[4], "no notes to play")
        for program in got[1:4] + got[5:]:
            self.play(program)

    def test_basic_damaged(self):
        """Whatever a file holds, there is a program that works or a message."""
        got = self.js("""return %s.map(([d, o]) => ["", "1"].map(b => { try { return Mindset.toBasic({midi: new Uint8Array(d), ...o}, "T", b).text; }
                                      catch (e) { return e.message; } }));""" % json.dumps([[list(d), o] for d, o in self.midi_files()]))
        good = 0
        for text in sum(got, []):
            if text.startswith("10 "):
                self.play(text)
                good += 1
            else:
                self.assertRegex(text, "MIDI|no notes|too long|out of range")
        self.assertGreater(good, 100)

    def listen(self, *programs):
        """What fromBasic() finds: [{part: [(start, end, MIDI note, channel, 0-127)]}] or error messages."""
        got = self.js("""return %s.map(d => { try {
            return Mindset.fromBasic(new Uint8Array(d)).parts.map(p => [p.name, Array.from(p.midi)]); } catch (e) { return e.message; } });"""
                      % json.dumps([list(p if isinstance(p, bytes) else p.encode("latin-1")) for p in programs]))
        return [r if isinstance(r, str) else {name: sorted((round(a, 3), round(b, 3), key, ch, loud // 12700) for a, b, key, loud, ch, _ in
                                                           midi.read_notes(bytes(m))[0]) for name, m in r} for r in got]

    def test_basic_to_midi(self):
        """The notes of a program that "For BASIC" wrote come back, from text and from a saved program."""
        r, files = random.Random(4), []
        for voices in (1, 3, 4):
            files.append(smf(*(b"".join(bytes((0, 0x90 | ch, 40 + 12 * ch + r.randint(0, 11), 90 + 9 * ch, r.choice((24, 48, 96)), 0xB0 | ch, 123, 0))
                                        for _ in range(70)) for ch in range(voices)), division=96))
        texts = self.js("""const files = %s; return files.flatMap(f => ["", "1"].map(b => Mindset.toBasic({midi: new Uint8Array(f)}, "TUNE", b).text));"""
                        % json.dumps([list(f) for f in files]))
        got = self.listen(*texts, *(basic.to_program(t.encode())[0] for t in texts))
        self.assertEqual(got[:len(texts)], got[len(texts):])
        for text, parts in zip(texts, got):
            want = sorted((round(a, 2), key, v + 1) for a, _, key, v in self.play(text)[0])
            have = sorted((round(a, 2), key, ch) for a, _, key, ch, _ in parts["From the start"])
            self.assertEqual(list(parts), ["From the start"])
            first = want[0][0]                                            # a MIDI file may begin with a rest
            self.assertEqual(len(want), len(have))
            for (a, key, v), (b, key2, v2) in zip(sorted(want, key=lambda n: n[2:] + n[:2]), sorted(have, key=lambda n: n[2:] + n[:2])):
                self.assertEqual((key, v), (key2, v2))
                self.assertAlmostEqual(a, b, delta=.011, msg=first)

    def test_basic_runs(self):
        """Loops, DATA, variables, subroutines and the tune of ON PLAY. The lengths were compared with an emulated Mindset."""
        keys = lambda program: {name: [n[2] for n in notes] for name, notes in self.listen(program)[0].items()}
        self.assertEqual(keys("""10 FOR I%=1 TO 2:READ A$,N:PLAY A$:NEXT:RESTORE 100:READ B$:IF B$="C" AND N=5 THEN PLAY "L"+STR$(N+3)+"G" ELSE PLAY "A"
            20 IF N=0 THEN 40 ELSE GOSUB 200
            30 X=0:WHILE X<2:X=X+1:PLAY MID$("DEF",X,1):WEND:END
            40 PLAY "B"
            90 DATA "O3 C",4
            100 DATA C,5
            200 PLAY "O2E":ON X+1 GOTO 40,210:RETURN
            210 RETURN"""), {"From the start": [72, 72, 79, 64, 71]})
        # A tune that repeats is written down once, whatever the program does meanwhile
        self.assertEqual(keys("""10 GOSUB 100:ON PLAY(1) GOSUB 100:PLAY ON
            20 N=N+1:PRINT N:IF INKEY$="" THEN 20
            100 T=T+1:IF T>3 THEN T=1
            110 PLAY "MB "+CHR$(66+T):RETURN"""), {"From the start": [84, 86, 88]})
        self.assertEqual(keys("10 PLAY \"CDE\":GOTO 10"), {"From the start": [84, 86, 88]})
        # Waits for a key, then a menu: its effects are parts of their own. Lines need not be in order
        self.assertEqual(keys("""30 GOTO 20
            10 PLAY "C":IF INKEY$="" THEN 10
            20 K$=INKEY$:ON VAL(K$) GOSUB 100,200:GOTO 20
            200 SOUND 440,18.2,128,2:RETURN
            100 FOR F=200 TO 400 STEP 100:SOUND F,1:NEXT:RETURN"""), {"From the start": [84], "Line 100": [55, 62, 67], "Line 200": [69]})
        got = self.listen('10 PLAY "T60 L4 MLC MNC MSC C.. P2. N25 O6B","V128 O0C","","O5>L=N;C"',
                          '10 SOUND 1000,18.2:SOUND 500,18.2,255,3:PLAY "T60MLC"',        # PLAY cuts the last SOUND off
                          '10 SOUND 440,18.2,0:SOUND 440,18.2')
        self.assertEqual(got[0]["From the start"], sorted([
            (0, 1, 84, 1, 127), (1, 1.875, 84, 1, 127), (2, 2.75, 84, 1, 127), (3, 4.312, 84, 1, 127), (7.75, 8.5, 60, 1, 127),
            (8.75, 9.5, 111, 1, 127), (0, .438, 36, 2, 64), (0, .438, 108, 4, 127)]))
        self.assertEqual(got[1]["From the start"], [(0, 1, 83, 1, 127), (1, 2, 84, 1, 127)])
        self.assertEqual(got[2]["From the start"], [(1, 2, 69, 1, 127)])

    def test_basic_not_found(self):
        got = self.listen('10 PRINT "PLAY"', "hello", b"\xFE123", basic.to_program(b'10 PLAY "C"\n')[0][:9], '10 END\n20 PLAY "C"',
                          '10 PLAY "C":X=USR(3):Y=PEEK(4)+FNA(2):PLAY "D"')
        self.assertEqual([g if isinstance(g, str) else len(g["From the start"]) for g in got], [
            "this program has no PLAY or SOUND lines", "not a BASIC program", "this program was saved with ,P (protected). Save it without P",
            "damaged program: it ends too early", "its PLAY and SOUND lines need something that only happens on a Mindset", 2])

    def test_basic_words(self):
        """The page and basic.py know the same words."""
        got = self.js("return Object.entries(Mindset.TOKENS);")
        self.assertEqual({w: int(n) for n, w in got}, {w: int.from_bytes(t, "big") for w, t in basic.TOKENS.items()})

    def test_song_to_midi(self):
        """Songs become MIDI files with their beats, and come back the same."""
        got = self.js("""return ["tempo 90\\nvolume 255\\n1: C4/.5 R E4/1.5\\n4: G2/.3333 A2/.6667", "mode 3\\ntempo 400\\nvolume 128\\n6: C6 D6"].map(t =>
            Array.from(Mindset.songMidi(Mindset.parseSong(t))));""")
        notes = lambda m: [(round(a * m[1] / 60, 2), round(b * m[1] / 60, 2), key, loud // 12700, ch) for a, b, key, loud, ch, _ in sorted(midi.read_notes(bytes(m[0]))[0])]
        self.assertEqual(notes((got[0], 90)), [(0, .33, 43, 127, 4), (0, .5, 60, 127, 1), (.33, 1, 45, 127, 4), (1.5, 3, 64, 127, 1)])
        self.assertEqual(notes((got[1], 400)), [(0, 1, 84, 64, 6), (1, 2, 86, 64, 6)])
        both = self.js("""return %s.flatMap(d => { let s; try { s = Mindset.midiSong(new Uint8Array(d)); } catch (e) { return []; }
                return [[s.notes.map(([v, a, b, n]) => [a / 59.94, b / 59.94, Math.round(69 + 12 * Math.log2(n / Mindset.DIVISOR[1] / 440)), v]),
                         Array.from(Mindset.songMidi(s))]]; });""" % json.dumps([list(d) for d, _ in self.midi_files()]))
        self.assertGreater(len(both), 50)
        for i, (want, data) in enumerate(both):
            have = sorted((ch, a, b, key) for a, b, key, _, ch, _ in midi.read_notes(bytes(data))[0])
            want = sorted((v, a, b, key) for a, b, key, v in want)
            self.assertEqual([(n[0], n[3]) for n in want], [(n[0], n[3]) for n in have], i)
            for old, new in zip(want, have):
                self.assertAlmostEqual(old[1], new[1], delta=.002, msg=i)
                self.assertAlmostEqual(old[2], new[2], delta=.002, msg=i)

    def test_midi_channels(self):
        note = b"\x00%c\x45\x40\x60%c\x45\x00"
        data = smf(note % (0x90, 0x80), note % (0x99, 0x89) * 2, note % (0x92, 0x82))
        self.assertEqual(self.js("return Mindset.midiChannels(new Uint8Array(%s));" % list(data)), [[1, 1], [3, 1], [10, 2]])

    def test_same_errors(self):
        got = self.js("""return %s.map(t => { try { Mindset.parseSong(t); return ""; }
                                             catch (e) { return e.message; } });""" % json.dumps(self.BAD))
        for text, message in zip(self.BAD, got):
            with self.assertRaises(ToolError) as caught:
                makesound.parse_song(text)
            self.assertEqual(message.replace('"', "'"), str(caught.exception).replace('"', "'"), text)


class Graphics(unittest.TestCase):
    def test_guide_layout(self):
        self.assertEqual(pack_rows([[2, 1, 1, 2]], 4), b"\x21\x12")
        self.assertEqual(pack_rows([[3, 0, 0, 1]], 2), b"\xC1")

    def test_every_mode_round_trips(self):
        for mode, (w, h, bpp) in MODES.items():
            rows = makeimage.testcard(mode)
            self.assertEqual(unpack_rows(pack_rows(rows, bpp), w, h, bpp), rows)

    def test_palette_words(self):
        self.assertEqual(palette_word(7, 7, 0), 0xE03F)
        self.assertEqual(palette_word(7, 7, 7), 0xF1FF)
        self.assertEqual(word_rgb(0x01FF), (255, 255, 255))
        self.assertEqual(palette.parse_color("ff0000"), [7, 0, 0])

    def test_png_and_sprite(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "a.png")
            rows = [[(x * 9, y * 20, 77) for x in range(20)] for y in range(9)]
            write_png(path, rows)
            self.assertEqual([[p[:3] for p in r] for r in read_png(path)], rows)
        words, index = makeimage.make_sprite([[(0, 0, 0, 255), (9, 9, 9, 0), (255, 0, 0, 255)]], 4)
        self.assertEqual(index[0][1], 0)
        self.assertTrue(index[0][0] and index[0][2])           # opaque black stays opaque
        self.assertEqual(len(pack_rows(index, 4, even=True)), 2)


class Pictures(unittest.TestCase):
    """pictures.html has its own copy of the converter; it must match makeimage.py."""
    @classmethod
    def setUpClass(cls):
        cls.core = page_core("pictures.html")
        r = random.Random(5)
        spots = [(r.randrange(90), r.randrange(70), r.randrange(5, 25), [r.randrange(256) for _ in range(3)]) for _ in range(9)]
        cls.rows = [[(x * 255 // 89, y * 255 // 69, (x * y) % 256, 255) for x in range(90)] for y in range(70)]
        for cx, cy, size, color in spots:
            for y in range(70):
                for x in range(90):
                    if (x - cx) ** 2 + (y - cy) ** 2 < size ** 2:
                        cls.rows[y][x] = (*color, r.choice((255, 255, 130, 127, 0)))
        cls.source = "const src = {data: %s, width: 90, height: 70};" % json.dumps([v for row in cls.rows for p in row for v in p])

    def js(self, body):
        return run_js(self, self.core, self.source + body)

    def test_same_screens(self):
        got = self.js("""const out = [];
            for (let m = 0; m < 7; m++) {
              const v = Mindset.screen(src, m, {fit: m % 2 ? "stretch" : "whole", dither: m === 1 || m === 4 ? "none" : "spread"});
              out.push([Array.from(Mindset.toCom(v)), m === 0 ? Mindset.toHeader(v, "a_b") : "", m === 0 ? Mindset.toAsm(v, "a_b") : ""]);
            }
            return out;""")
        for mode, (com, header, asm) in enumerate(got):
            w, h, bpp = MODES[mode]
            rows = makeimage.resize(self.rows, w, h, mode % 2)
            choose = makeimage.mixing_palette if mode == 5 else makeimage.choose_palette     # 1 and 4 have no mixing
            words = makeimage.default_palette(1) if bpp == 1 else choose([p for r in rows for p in r], 1 << bpp)
            index = makeimage.quantize(rows, words, mode not in (1, 4))
            with tempfile.TemporaryDirectory() as d:
                for kind, page in (("com", bytes(com)), ("h", header), ("asm", asm)):
                    if not page:
                        continue
                    path = os.path.join(d, "a_b." + kind)
                    makeimage.write_screen(path, mode, words, index)
                    with open(path, "rb") as f:
                        self.assertEqual(f.read(), page if kind == "com" else page.encode(), (mode, kind))

    def test_four_colors_that_mix(self):
        """A mostly gray picture with a red, a yellow and a green spot keeps all three."""
        gray = [[(v, v, v, 255) for v in range(60, 220)] for _ in range(100)]
        for left, color in ((20, (200, 30, 20)), (70, (250, 200, 10)), (120, (90, 140, 30))):
            for y in range(30, 60):
                gray[y][left:left + 15] = [(*color, 255)] * 15
        flat = [p for row in gray for p in row]
        words = makeimage.mixing_palette(flat)
        index = makeimage.quantize([[p[:3] for p in row] for row in gray], words, True)
        shown = [word_rgb(w) for w in words]

        def mean(left):
            spot = [shown[i] for row in index[33:57] for i in row[left + 3:left + 12]]
            return [sum(c[k] for c in spot) / len(spot) for k in range(3)]
        red, yellow, green = mean(20), mean(70), mean(120)
        self.assertGreater(red[0], 2 * red[1])
        self.assertGreater(min(yellow[:2]), 1.5 * yellow[2])
        self.assertGreater(yellow[0], green[0] + 60)
        self.assertGreater(green[1], green[2] + 20)
        got = self.js("""const four = {data: %s, width: 160, height: 100};
            return ["mixed", "common"].map(choose => Mindset.screen(four, 1, {fit: "stretch", choose}).words);"""
                      % json.dumps([v for p in flat for v in p]))
        rows = makeimage.resize(gray, 320, 200, True)
        flat = [p for row in rows for p in row]
        self.assertEqual(got, [makeimage.mixing_palette(flat), makeimage.choose_palette(flat, 4)])
        few = [(0, 0, 0), (255, 0, 0), (255, 255, 255)] * 9
        self.assertEqual(makeimage.mixing_palette(few), makeimage.choose_palette(few, 4))

    def test_same_sprites(self):
        got = self.js("""return [1, 2, 4].map(bpp => { const v = Mindset.sprite(src, bpp, 90, 70);
            return [Mindset.toHeader(v, "ship"), Mindset.toAsm(v, "ship")]; });""")
        for bpp, (header, asm) in zip((1, 2, 4), got):
            words, index = makeimage.make_sprite(self.rows, bpp)
            self.assertEqual(header, makeimage.sprite_header("ship", words, index, bpp))
            self.assertEqual(asm, makeimage.sprite_asm("ship", words, index, bpp))

    def test_for_basic(self):
        """The page and makeimage.py write the same program and picture, and BLOAD can use them."""
        got = self.js("""const M = Mindset, out = [];
            for (let m = 0; m < 7; m++) {
              const v = M.screen(src, m, {fit: "stretch", dither: "none"});
              out.push([M.toBasic(v, "Photo_1", m), Array.from(M.toPic(v))]);
            }
            for (const [bpp, m] of [[1, 0], [2, 1], [4, 2]]) {
              const v = M.sprite(src, bpp, 90, 70);
              out.push([M.toBasic(v, "Photo_1", m), Array.from(M.toPic(v))]);
            }
            let large = "";
            try { M.toBasic(M.sprite(src, 4, 321, 9), "A", 2); } catch (e) { large = e.message; }
            return [out, large];""")
        self.assertEqual(got[1], "too large for this screen of 320 x 200 dots")
        screens = {3: (320, 1), 1: (320, 2), 4: (320, 4), 2: (640, 1), 5: (640, 2), 6: (320, 2), 7: (640, 1)}
        with tempfile.TemporaryDirectory() as d, mock.patch("sys.stdout"):
            path = os.path.join(d, "Photo_1.bas")
            for i, (text, data) in enumerate(got[0]):
                data = bytes(data)
                if i < 7:
                    w, h, bpp = MODES[i]
                    rows = makeimage.resize(self.rows, w, h, True)
                    words = makeimage.default_palette(1) if bpp == 1 else makeimage.choose_palette([p for r in rows for p in r], 1 << bpp)
                    index = makeimage.quantize(rows, words, False)
                    makeimage.write_screen(path, i, words, index)
                    segment, start = 0xB800, b""
                else:
                    w, h, bpp = 90, 70, (1, 2, 4)[i - 7]
                    words, index = makeimage.make_sprite(self.rows, bpp)
                    makeimage.save_basic(path, i - 7, words, index, sprite=True)
                    segment, start = 0, struct.pack("<2H", w * bpp, h)
                for name, page in ((path, text.encode()), (path[:-3] + "pic", data)):
                    with open(name, "rb") as f:
                        self.assertEqual(f.read(), page, (i, name))
                pixels = start + makeimage.pack_rows(index, bpp, even=True)
                self.assertEqual(data, struct.pack("<BHHH", 0xFD, segment, 0, len(pixels)) + pixels + b"\x1a")
                self.assertEqual(basic.to_program(text.encode())[1], [])
                self.assertEqual("POKE &H774,1:BLOAD" in text, i < 7)       # BASIC hangs without it
                self.assertEqual(screens[int(re.search(r"SCREEN (\d):CLS", text).group(1))], (MODES[i if i < 7 else i - 7][0], bpp))
                numbers = [int(n) & 0xFFFF for line in re.findall(r"DATA (.*)\r", text) for n in line.split(",")]
                self.assertEqual(numbers[:-9], words + [0] * ((1 << bpp) - len(words)))
                if i >= 7:
                    self.assertIn(f",A%({len(pixels) // 2 - 1})", text)
            makeimage.write_screen(path, 2, [0, 0xF1FF], [[1] * 320] * 200)
            png = os.path.join(d, "back.png")
            with mock.patch("sys.argv", ["makeimage.py", "dump", path[:-3] + "pic", "-o", png]):
                makeimage.main()                                            # a saved screen can be read again
            self.assertEqual({p[:3] for row in makeimage.read_png(png) for p in row}, {word_rgb(makeimage.DEFAULT_PALETTE[1])})
            for bad in ("photograph.bas", "a b.bas"):
                with self.assertRaises(ToolError):
                    makeimage.write_screen(os.path.join(d, bad), 2, [0], [[0] * 320] * 200)

    def test_length_that_bload_can_read(self):
        """BLOAD of Mindset BASIC 2.01 hangs if the length of a file has a byte 1Ah."""
        sizes = [(4, 11), (4, 12), (128, 104)]                      # 26, 28 and 6660 bytes
        got = self.js("""return %s.map(([w, h]) => { const v = M.sprite(src, 4, w, h);
            return [M.toBasic(v, "A", 2), Array.from(M.toPic(v)), v.words, Array.from(v.index)]; });""".replace("M.", "Mindset.")
                      % json.dumps(sizes))
        for (w, h), (text, data, words, index), want in zip(sizes, got, (28, 28, 0x1B00)):
            rows = [index[i:i + w] for i in range(0, w * h, w)]
            self.assertEqual(makeimage.basic_files("A", 2, words, rows, sprite=True), (text.encode(), bytes(data)))
            self.assertEqual((struct.unpack_from("<H", bytes(data), 5)[0], len(data)), (want, want + 8))
            self.assertIn(f",A%({want // 2 - 1})", text)

    def test_only_in_the_page(self):
        got = self.js("""const M = Mindset, solid = {data: src.data.map((v, i) => i % 4 === 3 ? 255 : v), width: 90, height: 70};
            const mon = M.screen(src, 2, {monitor: true}), four = M.screen(src, 1, {monitor: true});
            const flat = {data: [200, 0, 0, 255, 200, 0, 0, 255, 9, 9, 9, 255, 200, 5, 0, 255], width: 2, height: 2};
            const own = M.screen(src, 2, {words: [0, 0xF1FF]}), fill = M.screen(solid, 2, {fit: "fill", dither: "none", words: [0, 0xF1FF]});
            const bright = M.screen(solid, 0, {brightness: 100, contrast: 0, dither: "pattern"}), dark = M.screen(solid, 0, {brightness: -100, dither: "none"});
            return [mon.words, four.words.every(w => M.monitorWord(w >> 12) === w), Array.from(M.sprite(M.clearCorner(flat), 4, 2, 2).index),
                    own.words, Math.max(...own.index), fill.index.length, bright.index.reduce((a, b) => a + b), dark.index.reduce((a, b) => a + b),
                    Array.from(M.sprite(src, 4, 9, 7).index).length];""")
        self.assertEqual(len(set(w >> 12 for w in got[0])), len(got[0]))
        self.assertTrue(got[1])
        self.assertEqual(got[2], [0, 0, 1, 0])
        self.assertEqual(got[3:6], [[0, 0xF1FF], 1, 64000])
        self.assertGreater(got[6], 50000)
        self.assertEqual(got[7:], [0, 63])


class TestDisk(unittest.TestCase):
    def test_image(self):
        with tempfile.TemporaryDirectory() as d, mock.patch("sys.stdout"):
            path = os.path.join(d, "t.img")
            with mock.patch("sys.argv", ["testdisk.py", path]):
                testdisk.main()
                with self.assertRaises(ToolError):
                    testdisk.main()                             # never replaces a file unasked
            with open(path, "rb") as f:
                disk = makedisk.Disk(f.read())
            names = [e[0] for e in disk.walk()]
            self.assertEqual(names, [n for n, _ in testdisk.files()])
            self.assertGreater(len(disk.free()) * disk.per, 100000)     # room for many results
        for name in names:                                      # the menu knows every program
            self.assertTrue(name in ("MINIDOS.SYS", "TEST.COM", "README.TXT") or name.encode() + b"\0" in testdisk.MENU, name)
        self.assertTrue(all(len(line) < 80 for line in testdisk.README.splitlines()))

    def test_download(self):
        """The documents link to the release of this version, and the disk is always the same."""
        version = re.search(rb"test disk, version (\d+) ====", testdisk.MENU).group(1).decode()
        for name in ("help-us-test.md", "real-mindset-testing.md"):
            with open(os.path.join(TOOLS, "..", "docs", name), encoding="utf-8") as f:
                self.assertEqual(set(re.findall(r"download/test-disk-(\d+)/test\.img", f.read())), {version}, name)
        with mock.patch("time.time", return_value=1.8e9):
            later = testdisk.image()
        self.assertEqual(testdisk.image(), later)

    def test_starts_by_itself(self):
        disk = testdisk.image()
        self.assertEqual(len(disk), 368640)
        self.assertEqual(disk[11:30], makedisk.boot_sector()[11:30])        # both describe the same disk
        system = testdisk.MINIDOS[512:]
        self.assertEqual(disk[12 * 512:12 * 512 + len(system)], system)     # where the boot sector looks
        self.assertEqual(disk[5 * 512:5 * 512 + 11], b"MINIDOS SYS")


class ResultReader(unittest.TestCase):
    """results.html explains the RESULT.TXT of the test disk."""
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(TOOLS, "results.html"), encoding="utf-8") as f:
            cls.sample = re.search(r'<script id="sample" type="text/plain">(.*?)</script>', f.read(), re.S).group(1)

    def js(self, text, body):
        return run_js(self, page_core("results.html"), "const R = MindsetResults, S = R.parse(%s), r = R.parse(R.read(Uint8Array.from(%s)));"
                      % (json.dumps(self.sample), json.dumps(list(text))) + body)

    def test_sample(self):
        """Every line of the tests is read, and the sample is from the present test disk."""
        got = self.js(self.sample.replace("\n", "\r\n").encode(), """return {tests: Object.keys(r.tests).length, values: Object.keys(r.values).length,
            like: R.likeness(r, S)[0], open: R.questions(r, S).filter(q => !q.answer).length, problems: R.problems(r),
            speeds: R.speeds(r, S).map(s => [s.name, s.percent]), cpu: R.processor(r, S), pace: R.pace(r, S)};""")
        with open(os.path.join(TOOLS, "examples", "accuracy.asm")) as f:
            lines = len(re.findall(r"^(?:page\d:)? +test_ ", f.read(), re.M))
        self.assertEqual(got["tests"] + got["values"], lines)
        self.assertEqual(got["like"], {"name": "Mindset_Rust", "same": got["values"] - 3, "of": got["values"] - 3})
        self.assertEqual((got["open"], got["problems"]), (1, []))                   # nobody held the space bar
        self.assertEqual(len({n for n, _ in got["speeds"]}), 22)
        self.assertEqual({p for _, p in got["speeds"]}, {100})
        with open(os.path.join(TOOLS, "examples", "cpuspeed.asm")) as f:
            lines = len(re.findall(r"^(?:\w+:)? +(?:entry +\w+,\d|program +p_)", f.read(), re.M))
        self.assertEqual(len({x["name"] for x in got["cpu"]}), lines)
        self.assertEqual({x["percent"] for x in got["cpu"]}, {100})
        self.assertEqual(got["pace"], 100)
        version = re.search(rb"Mindset test disk, version \d+ ====", testdisk.MENU).group().decode()
        self.assertIn(version, self.sample)

    def test_faults(self):
        text = self.sample
        for a, b in (("sum 8E78", "sum 1234"), ("disk, version 9", "disk, version 3"), ("0340 = 832", "0045 = 69"),
                     ("String instructions                           pass", "String instructions                           FAIL 10  found 0002 not 0000"),
                     ("Count above the maximum, maximum 0            pass", "Count above the maximum, maximum 0            FAIL 1  found 0020 not 0000"),
                     ("Directions                                    pass", "Directions                                    FAIL 3  found 1111 not 1122")):
            self.assertIn(a, text)
            text = text.replace(a, b)
        text += "\n**** Picture\n(a picture)\nSeen: WRONG. No red\n\n**** Undocumented behavior\n"
        got = self.js(text.encode(), "return [R.problems(r), R.questions(r, S), R.report(r, S)];")
        for part, words in zip(got[0], ("sum 1234", "stopped in the part", "false alarm", "false alarm", "Directions", "No red")):
            self.assertIn(words, part)
        self.assertEqual(len(got[0]), 6)
        by = {q["question"]: q for q in got[1]}
        self.assertEqual(by["How does the graphics chip copy from right to left?"]["same"], ["MAME 0.289"])
        self.assertIn("91 passed, 1 failed: Directions", by["Are the expected answers of the accuracy test right?"]["answer"])
        self.assertIn("| 6 | Right to left: words written | 0045 | 0340 | 0340 | 0045 |", got[2])

    def test_processor(self):
        """A machine at half the speed, and one that counts wrongly."""
        text = self.sample.replace("ADD register,memory           10.2 10", "ADD register,memory           20.4 10")
        text = re.sub(r"(Sieve, 1899 primes) +([\d.]+)", lambda m: "%s %14.1f" % (m[1], 2 * float(m[2])), text)
        text = re.sub(r"(CRC of 4096 bytes) +([\d.]+)", lambda m: "%s             0.0" % m[1], text)
        got = self.js(text.encode(), "return [R.processor(r, S), R.pace(r, S), R.problems(r), R.report(r, S)];")
        by = {x["name"]: x for x in got[0]}
        self.assertEqual((by["ADD register,memory"]["percent"], by["Sieve, 1899 primes"]["percent"]), (200, 200))
        self.assertEqual(by["CRC of 4096 bytes"]["percent"], None)
        self.assertEqual(by["MOV register,memory: odd address"]["intel"], "13")
        self.assertIn("REP MOVSW: inside the screen", by)
        self.assertEqual(got[1], 126)                               # the sieve doubled, two others the same
        self.assertEqual(len(got[2]), 1)
        self.assertIn("CRC of 4096 bytes", got[2][0])
        self.assertIn("| ADD register,memory | 20.4 clocks | 10 | 10.2 | 200 % |", got[3])

    def test_keys_and_mouse(self):
        """Choice 7: the last run counts, and a run that says nothing is no answer."""
        part = """
**** Keys and mouse
KEYS AND MOUSE

                    F came   Others   Moving
1 mouse still           98        0        0 %%
2 mouse moving     %8d %8d       97 %%

Other keys: %s
Result: %s

Any key: end
"""
        name = "Do keys get lost while the mouse moves?"
        for f, wrong, keys, result, start, known in (
                (169, 11, "0231", "KEYS WERE LOST AND WRONG ONES CAME", "Yes. ", True),
                (170, 0, "none", "KEYS WERE LOST", "Yes. ", True), (188, 0, "none", "no key was lost", "No. ", False),
                (188, 0, "none", "the mouse rested too often to tell. Please try again", "Not clear: ", False)):
            text = self.sample + part % (f, wrong, keys, result)
            q = self.js(text.encode(), "return R.questions(r, S).filter(q => q.question === %s)[0];" % json.dumps(name))
            self.assertTrue(q["answer"].startswith(start), q)
            self.assertIn("one %d times" % f, q["answer"])
            self.assertEqual("nobody pressed" in q["answer"], wrong > 0)
            self.assertEqual(q["same"], ["Mindset_Rust"] if known else [])
        with open(os.path.join(TOOLS, "examples", "keymouse.asm")) as f:
            source = f.read()
        for words in ("KEYS WERE LOST AND WRONG ONES CAME", "KEYS WERE LOST", "no key was lost", "the mouse rested too often to tell"):
            self.assertIn("'Result: " + words, source)          # the page and the program use the same words

    def test_hires(self):
        """Choice 8 is a question for a Mindset II only."""
        name = "Does port 8200 give a Mindset II 640x400 with 4 colors?"
        part = "\n**** 640x400 with 4 colors\n640x400 WITH 4 COLORS\n\nWords: %s\nSlanted lines: %s\nFlicker: a little\nResult: %s\n"
        body = "return R.questions(r, S).filter(q => q.question === %s).map(q => [q.answer, q.same, q.need]);" % json.dumps(name)
        two = self.sample.replace("F800, sum 8E78", "F000, sum 924C")
        good = part % ("EVEN and ODD", "straight", "all 400 lines are there")
        self.assertEqual(self.js((self.sample + good).encode(), body), [])
        self.assertIn("choice 8", self.js(two.encode(), body)[0][2])
        self.assertEqual(self.js((two + good).encode(), body)[0][:2],
                         ["Yes. Words: EVEN and ODD, slanted lines: straight, flicker: a little", ["Mindset_Rust"]])
        bad = self.js((two + good + part % ("only EVEN", "ragged", "NOT THE PICTURE THAT WE EXPECTED")).encode(), body)[0]
        self.assertTrue(bad[0].startswith("Not as we expected. Words: only EVEN"))
        self.assertEqual(bad[1], [])

    def test_start_ports(self):
        """The line of page 6 that is newer than test disk 9."""
        name, line = "Does WAIT wait for the graphics chip, and what else starts it?", "Start: WAIT, other ports, reading 8300        "
        body = "return R.questions(r, S).filter(q => q.question === %s).map(q => [q.answer, q.same, q.need])[0];" % json.dumps(name)
        self.assertIn(line + "0100 = 256", self.sample)
        for value, words, same in (("0100", "WAIT waits until the drawing is finished. None of the ports 8302, 8304, 8308 and 8310 starts it. Reading 8300 does not start it", "Mindset_Rust"),
                                   ("01F1", "WAIT waits until the drawing is finished. Ports 8302, 8304, 8308 and 8310 start it, too. Reading 8300 starts it, too", None),
                                   ("0211", "WAIT waits, but only with a pause before it. Port 8302 starts it, too. Reading 8300 starts it, too", None),
                                   ("0E00", "The drawing was over too soon to test WAIT. None", "MAME 0.289")):
            q = self.js(self.sample.replace(line + "0100 = 256", line + "%s = %d" % (value, int(value, 16))).encode(), body)
            self.assertTrue(q[0].startswith(words), q)
            self.assertEqual(same in q[1] if same else q[1] == [], True, q)
        old = self.js(self.sample.replace(line + "0100 = 256\n", "").encode(), body)
        self.assertIsNone(old[0])
        self.assertIn("newer than your test disk", old[2])

    def test_auxiliary_output(self):
        """The second picture of choice 8. Test disk 8 did not have it yet."""
        name = "Does the auxiliary output choose the half of the video memory that is shown?"
        body = "return R.questions(r, S).filter(q => q.question === %s).map(q => [q.answer, q.same, q.need]);" % json.dumps(name)
        two = self.sample.replace("F800, sum 8E78", "F000, sum 924C")
        part = "\n**** 640x400 with 4 colors\n640x400 WITH 4 COLORS\n\nWords: EVEN and ODD\nSlanted lines: straight\nFlicker: hardly\n%sResult: all 400 lines are there\n"
        with open(os.path.join(TOOLS, "examples", "hires.asm")) as f:
            source = f.read()
        for text, answer, same in (("the words take turns", "Yes, as in the drawing. ", []), ("only EVEN", "No. ", ["Mindset_Rust"]),
                                   ("only ODD", "No. ", []), ("something else", "Not clear. ", [])):
            self.assertIn("'%s'" % text, source)                # the page and the program use the same words
            q = self.js((two + part % ("Auxiliary output: %s\n" % text)).encode(), body)[0]
            self.assertEqual(q[:2], [answer + "In the second picture: " + text, same])
        for text in ("", "Auxiliary output: not tried\n"):
            self.assertIn("choice 8", self.js((two + part % text).encode(), body)[0][2])
        self.assertEqual(self.js(self.sample.encode(), body), [])

    def test_disk(self):
        """The file is found in the image of the whole disk, across clusters."""
        disk = makedisk.Disk(testdisk.image())
        text = self.sample.encode()
        disk.add("RESULT.TXT", text, 0)
        self.assertEqual(self.js(bytes(disk.img), "return R.read(Uint8Array.from(%s));" % json.dumps(list(disk.img))), text.decode())
        for data in (testdisk.image(), b"hello", b"\0" * 368640):
            with self.assertRaises(subprocess.CalledProcessError):
                self.js(data, "return 1;")


class Stereo(unittest.TestCase):
    SONG = "stereo\ntempo 60\n1: A4 R A4\n5: R E5/2"

    def test_sides(self):
        left, right = makesound.preview(makesound.parse_song(self.SONG))
        second = makesound.RATE
        self.assertAlmostEqual(crossings_hz(left[1000:second // 2]), 440, delta=2)
        self.assertEqual(max(map(abs, right[:second // 2])), 0)
        self.assertEqual(max(map(abs, left[second * 5 // 4:second * 7 // 4])), 0)
        self.assertAlmostEqual(crossings_hz(right[second * 5 // 4:second * 7 // 4]), 659.3, delta=3)
        with self.assertRaises(ToolError):
            makesound.parse_song("stereo\n9: A4")
        makesound.parse_song("stereo\nmode 3\n12: A4")

    def test_program_events_rebuild_both_tables(self):
        sound = makesound.parse_song(self.SONG)
        table = bytearray(52)
        for (frame, left, right, want), blob in zip(makesound.merged(sound), makesound.pack_events(sound)):
            self.assertEqual(struct.unpack_from("<HHHB", blob)[:3], (frame, left, right))
            self.assertTrue(left | right)                  # two empty masks would end the song
            for i in range(7, len(blob), 2):
                table[blob[i]] = blob[i + 1]
            self.assertEqual(bytes(table), want)
        self.assertEqual((table[10:14], table[36:40]), (bytes(4), bytes(4)))
        self.assertIn(b"\xB4\x27\xCD\xEE", makesound.sound_com(sound, "t"))

    def test_midi_panning(self):
        def note(ch, key, pan):
            return bytes([0, 0xB0 | ch, 10, pan, 0, 0x90 | ch, key, 64, 0x60, 0x80 | ch, key, 0])
        data = smf(note(0, 60, 127) + note(1, 62, 0) + note(2, 64, 64) + note(3, 65, 64))
        sides = midi.pick_sides(midi.read_notes(data)[0])
        self.assertEqual(sides[:2], [1, 0])
        self.assertEqual(sorted(sides[2:]), [0, 1])
        one = [(0, 1, key, 1, 1, 64) for key in (40, 45, 70, 75)]
        self.assertEqual(midi.pick_sides(one), [0, 0, 1, 1])
        chord = [(0, 60, key, 1) for key in range(40, 48)]
        fitted, dropped, _ = midi.fit_voices(chord, [(1, 2, 3, 4), (5, 6, 7, 8)], [0] * 8)
        self.assertEqual((dropped, {n[0] for n in fitted}), (0, set(range(1, 9))))   # spills over

    def test_sides_of_effects_and_wavs(self):
        tone = makesound.tone(440, 0.1, 200)
        self.assertIs(tone.on("left"), tone)
        self.assertEqual((tone.on("right").events, tone.on("right").right), ([], tone.events))
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "a.wav")
            makesound.write_wav(path, ([1000 * 256 // 10] * 100, [-25600] * 100), 8000)
            data = makesound.load_wav(path, 8000, True)
            self.assertEqual((len(data), data[:2]), (200, bytes([228, 28])))
            makesound.write_wav(path, [0] * 100, 8000)
            with self.assertRaises(ToolError):
                makesound.load_wav(path, 8000, True)


class Fonts(unittest.TestCase):
    #        A    B    (blank)
    PICTURE = ["#.  ##  ....",
               "#.  .#  ....",
               "##  ##  ...."]

    def cut(self, **kw):
        rows = [[(0, 0, 0, 255) if c == "#" else (255, 255, 255, 255) for c in row] for row in self.PICTURE]
        return makefont.cut(rows, 4, 3, kw.pop("chars", "AC "), **kw)

    def test_fixed(self):
        head, tail, bits = makefont.descriptor(self.cut(), 4)
        self.assertEqual(struct.unpack("<BbHHH", head), (0, 0, 4, 3, len(bits) // 3))
        self.assertEqual(tail, b" C")
        self.assertEqual(len(bits) // 3, (ord("C") - ord(" ") + 1) * 2)

    def test_proportional_entries_are_four_bytes(self):
        """The Developers Guide calls the offset a doubleword, but the BIOS reads a word."""
        head, tail, _ = makefont.descriptor(self.cut(proportional=True), 1)
        self.assertEqual(head[:2], bytes([1, 1]))
        self.assertEqual(len(tail), 2 + 4 * (ord("C") - ord(" ") + 1))
        at = 2 + 4 * (ord("A") - ord(" "))
        self.assertEqual(struct.unpack_from("<HBB", tail, at), (2, 2, 3))         # after the space
        self.assertEqual(struct.unpack_from("<HBB", tail, at + 4), (0xFFFF, 4, 3))    # no B

    def test_text(self):
        font = self.cut(proportional=True)
        lines = makefont.layout(font, "AC\nA", 320, 200)
        self.assertEqual([(x, y, bytes(c)) for x, y, c in lines], [(0, 0, b"AC"), (0, 5, b"A")])
        self.assertEqual(makefont.draw(font, lines, 2, 7)[0][:7], [7, 0, 0, 7, 7, 0, 0])
        for text in ("AB", "A\n" * 60):
            with self.assertRaises(ToolError):
                makefont.layout(font, text, 320, 200)
        for bad in (dict(chars="AAC"), dict(chars="ABCD"), dict(chars="\u2603")):
            with self.assertRaises(ToolError):
                self.cut(**bad)


class Animate(unittest.TestCase):
    BALL = animate.load([os.path.join(TOOLS, "examples", "ball.png")], (8, 1))[0]

    def test_gif_round_trip(self):
        import random
        rng = random.Random(3)
        colors = [(i, 255 - i, i // 2) for i in range(16)]
        pictures = [[[rng.randrange(16) for _ in range(150)] for _ in range(90)],    # fills the code table
                    [[5] * 150 for _ in range(90)]]
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "a.gif")
            gif.write(path, 150, 90, colors, [(0, 0, p, 7) for p in pictures])
            got = list(gif.read(path))
            with open(path, "rb") as f:
                data = f.read()
            for cut in (5, 12, 40, len(data) // 2, len(data) - 1):
                with open(path, "wb") as f:
                    f.write(data[:cut])
                with self.assertRaises(ToolError):
                    list(gif.read(path))
        self.assertEqual([[[(*colors[i], 255) for i in row] for row in p] for p in pictures],
                         [rows for rows, _ in got])
        self.assertEqual([delay for _, delay in got], [7, 7])

    def test_nothing_is_left_behind(self):
        """Painting only the area around the sprite must equal redrawing the whole screen."""
        behind = [[(x % 256, y, 90) for x in range(320)] for y in range(200)]
        for motion, speed in (("bounce", 7), ("across", 5), ("still", 2)):
            anim = animate.build(self.BALL[:2], None, motion=motion, speed=speed, background=behind)
            screen = [row[:] for row in anim.background]
            for n, (x, y, frame) in zip(range(len(anim.xs) + 3), animate.ticks(anim)):
                self.assertTrue(x[2] > 0 and y[2] > 0 and x[0] + x[2] <= 320 and y[0] + y[2] <= 200)
                rows = animate.compose(anim, x, y, frame)
                for j, row in enumerate(rows):
                    screen[y[0] + j][x[0]:x[0] + len(row)] = row
                if n % 20 == 0 or n >= len(anim.xs) - 1:
                    want = [row[:] for row in anim.background]
                    for j, row in enumerate(rows):
                        want[y[0] + j][x[0]:x[0] + len(row)] = row
                    self.assertEqual(screen, want, (motion, n))

    def test_timing_does_not_drift(self):
        anim = animate.build(self.BALL, [0.05] * 8)
        self.assertEqual(sum(anim.holds), round(0.4 * animate.TICK_HZ))

    def test_program(self):
        for mode in MODES:
            code = animate.animation_com(animate.build(self.BALL, None, mode, "bounce"), "ball")
            self.assertLess(len(code), 40000)
        with self.assertRaises(ToolError):
            animate.build([[[(0, 0, 0, 0)]]], None)
        with self.assertRaises(ToolError):
            animate.build([[[(0, 0, 0, 255)] * 321]], None)


class Emulator(unittest.TestCase):
    """emulator.html is built in the Mindset_Rust repository (web/build.py)."""
    def js(self, body):
        return run_js(self, page_core("emulator.html"), body)

    def test_whole(self):
        """A complete WebAssembly program, and nothing from the computer it was built on."""
        with open(os.path.join(TOOLS, "emulator.html"), encoding="utf-8") as f:
            page = f.read()
        wasm = [base64.b64decode(b) for b in re.findall(r'>(AGFzb[A-Za-z0-9+/=]+)<', page)]
        self.assertEqual([w[:8] for w in wasm], [b"\0asm\1\0\0\0"])
        self.assertNotIn("@WASM@", page)
        self.assertNotIn("@VERSION@", page)
        for path in ("/Users/", "/home/", "C:\\Users"):
            self.assertNotIn(path, page)
            self.assertNotIn(path.encode(), wasm[0])

    def test_rom(self):
        """The five ROM files, in any order, become the same boot.rom as with bootrom.py."""
        self.assertEqual(self.js("return MindsetPage.PARTS;"), [list(r) for r in bootrom.ROMS])
        r = random.Random(5)
        parts = [bytes(r.randrange(256) for _ in range(size)) for _, size, _ in bootrom.ROMS]
        self.assertEqual(self.js("return %s.map(d => MindsetPage.crc32(Uint8Array.from(d)));" % json.dumps([list(d) for d in parts])),
                         [zlib.crc32(d) for d in parts])
        got = self.js("""const files = %s.map(d => Uint8Array.from(d));
            files.forEach((d, i) => MindsetPage.PARTS[i][2] = MindsetPage.crc32(d));
            return Array.from(MindsetPage.joinRom([4, 2, 0, 3, 1].map(i => files[i])));""" % json.dumps([list(d) for d in parts]))
        self.assertEqual(bytes(got), bootrom.join(parts))

    def test_kinds(self):
        got = self.js("""return [["boot.rom", 0x9800], ["mindset2.bin", 0x11800], ["dos.IMG", 368640], ["a.imd", 9], ["b.dsk", 9],
            ["game.bin", 0x8000], ["big.bin", 0x20001], ["ode.com", 100], ["ode.exe", 100], ["x.zip", 100], ["note.txt", 5]].map(([name, size]) => {
              try { return MindsetPage.kind(name, new Uint8Array(size)); } catch (e) { return "no"; } });""")
        self.assertEqual(got, ["rom", "rom", "disk", "disk", "disk", "cart", "no", "program", "no", "no", "no"])

    def test_card(self):
        """A hard disk image goes into the card slot, even one smaller than a floppy."""
        got = self.js("""const make = (size, entry, sign) => {
              const d = new Uint8Array(size);
              if (sign) { d[510] = 0x55; d[511] = 0xAA; }
              d.set(entry, 0x1BE);
              return d;
            }, part = [0x80, 1, 1, 0, 1, 15, 63, 1, 63, 0, 0, 0, 0xA1, 7, 0, 0];      // 1953 sectors after the first 63
            return [["a.img", make(2016 * 512, part, true)], ["a.img", make(2016 * 512, part, false)], ["a.img", make(2015 * 512, part, true)],
              ["floppy.img", make(1474560, [], true)], ["a.raw", make(2016 * 512, part, true)], ["a.raw", make(512, [], false)],
              ["big.img", make(16515072, [], false)], ["odd.img", make(16515073, [], false)], ["a.imd", make(2016 * 512, part, true)], ["a.hdv", make(2016 * 512, part, true)]]
              .map(([name, d]) => { try { return MindsetPage.kind(name, d); } catch (e) { return "no"; } });""")
        self.assertEqual(got, ["card", "disk", "disk", "disk", "card", "no", "card", "disk", "disk", "no"])

    def test_cartridge(self):
        """A program dropped on the page becomes the same cartridge as with makecart.py."""
        r = random.Random(6)
        programs = [bytes(r.randrange(256) for _ in range(n)) for n in (1, 2, 777, 0x6400, 0x6401, 40000)]
        got = self.js("return %s.map(d => MindsetPage.crc32(MindsetPage.cartridge(Uint8Array.from(d))));" % json.dumps([list(d) for d in programs]))
        self.assertEqual(got, [zlib.crc32(makecart.build(d)) for d in programs])
        self.assertEqual(self.js("""return [0, 0xFE00].map(n => {
            try { MindsetPage.cartridge(new Uint8Array(n)); } catch (e) { return e.message; } });"""),
                         ["The program is empty", "The program is too big for a cartridge"])
        self.assertEqual(self.js("return MindsetPage.missingCalls(Uint8Array.from([0xB4, 0x3D, 0xCD, 0x21, 0xB4, 9, 0xCD, 0x21]));"), ["3Dh"])

    def test_try_it(self):
        """The tools that make programs hand them to the emulator, all in the same way."""
        parts = set()
        for name in ("pictures", "spriteeditor", "leveleditor", "fonteditor", "playground", "cartbuilder"):
            with open(os.path.join(TOOLS, name + ".html"), encoding="utf-8") as f:
                page = f.read()
            self.assertEqual(page.count('data-save="try"'), 1, name)
            parts.add(re.search(r'// "Try it": .*?\n}\n', page, re.S).group(0))
        self.assertEqual(len(parts), 1)
        with open(os.path.join(TOOLS, "emulator.html"), encoding="utf-8") as f:
            page = f.read()
        self.assertIn('getItem("mindset-try")', page)
        self.assertIn('setItem("mindset-try"', parts.pop())

    def test_record(self):
        """The page only calls what the machine inside it has, and it can record notes."""
        with open(os.path.join(TOOLS, "emulator.html"), encoding="utf-8") as f:
            page = f.read()
        calls = set(re.findall(r"\bX\.(\w+)\(", page))
        self.assertLessEqual({"record", "record_len", "read_midi", "run_frame"}, calls)
        wasm = base64.b64decode(max(re.findall(r"[A-Za-z0-9+/=]{1000,}", page), key=len))
        self.assertEqual([c for c in calls if bytes((len(c),)) + c.encode() not in wasm], [])

    def test_try_disk(self):
        """The Disk Builder hands over a whole disk, and the emulator knows both kinds."""
        with open(os.path.join(TOOLS, "diskbuilder.html"), encoding="utf-8") as f:
            builder = f.read()
        with open(os.path.join(TOOLS, "emulator.html"), encoding="utf-8") as f:
            emulator = f.read()
        self.assertIn('disk: starts(state.disk) ? "start" : "files"', builder)
        self.assertIn('t.disk ? t.disk === "start" ? 0 : 1 : 2', emulator)

    def test_try_bios(self):
        """A changed BIOS is only borrowed: the stored ROM and its settings stay."""
        pages = {}
        for name in ("biosworkshop", "logoeditor", "emulator"):
            with open(os.path.join(TOOLS, name + ".html"), encoding="utf-8") as f:
                pages[name] = f.read()
        parts = {re.search(r'// "Try it": .*?\n}\n', pages[n], re.S).group(0) for n in ("biosworkshop", "logoeditor")}
        self.assertEqual(len(parts), 1)
        self.assertIn("rom: true", parts.pop())
        self.assertIn("if (t.rom && P.isBoot(data)) borrowRom(data);", pages["emulator"])
        borrow = re.search(r"function borrowRom\(d\) \{.*?\n}\n", pages["emulator"], re.S).group(0)
        self.assertNotIn("store.set", borrow)
        self.assertIn("frames > 600 && !borrowed", pages["emulator"])

    def test_keys(self):
        """A short tap is held long enough, and both Shift keys are different keys."""
        got = self.js("""const log = [], k = MindsetPage.keyboard((r, c, d) => log.push([r, c, d]));
            const known = k.press("KeyA", 10); k.lift("KeyA"); k.tick(11); const early = log.length; k.tick(20);
            return [known, k.press("Nope", 1), early, log, MindsetPage.KEYS.ShiftLeft + "" === MindsetPage.KEYS.ShiftRight + ""];""")
        self.assertEqual(got, [True, False, 1, [[6, 2, True], [6, 2, False]], False])


class ReferenceCard(unittest.TestCase):
    """docs/quick-reference.html repeats facts from the other documents."""
    @classmethod
    def setUpClass(cls):
        docs = os.path.join(TOOLS, "..", "docs")
        with open(os.path.join(docs, "quick-reference.html"), encoding="utf-8") as f:
            cls.page = f.read()
        with open(os.path.join(docs, "bios-reference.md"), encoding="utf-8") as f:
            cls.bios = f.read()

    def test_palette(self):
        for number, word in enumerate(makeimage.DEFAULT_PALETTE):
            color = "#%02x%02x%02x" % makeimage.word_rgb(word)
            self.assertRegex(self.page, r'background:%s"></i>%d</td><td>[^<]+</td><td><code>%04X<' % (color, number, word))

    def test_registers(self):
        """The color of points and lines is in DH, that of text in DL."""
        for call, register in (("0C", "DH"), ("0D", "DH"), ("21", "DL")):
            row = re.search(r"<td><code>%s</code></td>.*INT EFh|<td><code>%s</code></td>.*" % (call, call), self.page).group(0)
            self.assertIn("<code>%s</code> color" % register, row)
            self.assertIn("`%s` = color" % register, re.search(r"\| `%sh` \| \d+ \|.*" % call, self.bios).group(0))

    def test_answers(self):
        """Registers that this reference once had wrong."""
        for call, words in (("1C", "Out: `AX` = state size"), ("26", "`SI` = first segment, `DI` = last segment"), ("12", "`AL` = `0`")):
            self.assertIn(words, re.search(r"\| `%sh` \| \d+ \|.*" % call, self.bios).group(0))

    @unittest.skipUnless(ASSEMBLER, "needs yasm or nasm")
    def test_program(self):
        source = html.unescape(re.search(r'<pre id="program">(.*?)</pre>', self.page, re.S).group(1))
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "box.asm"), "w") as f:
                f.write(source)
            subprocess.run([ASSEMBLER, "-f", "bin", "box.asm", "-o", "box.com"], cwd=d, check=True)
            with open(os.path.join(d, "box.com"), "rb") as f:
                self.assertEqual(f.read()[-12:], struct.pack("<6H", 0xE03F, 0xEEEE, 110, 50, 100, 100))


class Cookbook(unittest.TestCase):
    """Every example in docs/bios-cookbook.md must build inside the frame at its start."""
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(TOOLS, "..", "docs", "bios-cookbook.md"), encoding="utf-8") as f:
            cls.page = f.read()
        cls.frame, *cls.examples = re.findall(r"```asm\n(.*?)```", cls.page, re.S)

    def test_contents(self):
        """The table at the top names each example once."""
        titles = re.findall(r"^## (.*)$", self.page.split("## The Frame")[1].split("## What Has Been Tested")[0], re.M)
        self.assertEqual(len(titles), len(self.examples))
        top = self.page[:self.page.index("## The Frame")]
        self.assertEqual(sorted(n.lower() for n in re.findall(r"\[([^]]+)\]\(#", top)), sorted(n.lower() for n in titles))

    def test_palette(self):
        words = re.findall(r"0([0-9A-F]{4})h", self.frame[self.frame.index("colors  dw"):])
        self.assertEqual([int(w, 16) for w in words], list(makeimage.DEFAULT_PALETTE))

    @unittest.skipUnless(ASSEMBLER, "needs yasm or nasm")
    def test_build(self):
        with tempfile.TemporaryDirectory() as d:
            for number, example in enumerate(self.examples):
                with self.subTest(example=number + 1):
                    code, mark, data = example.partition("; data\n")
                    source = self.frame.replace("; --- code goes here ---", code).replace("; --- data goes here ---", data)
                    with open(os.path.join(d, "a.asm"), "w") as f:
                        f.write("        cpu 186\n" + source)
                    p = subprocess.run([ASSEMBLER, "-f", "bin", "a.asm", "-o", "a.com", "-l", "a.lst"], cwd=d, capture_output=True, text=True)
                    self.assertEqual((p.returncode, p.stderr), (0, ""))
                    with open(os.path.join(d, "a.lst")) as f:       # a 386 jump hangs an 80186
                        self.assertNotRegex(f.read(), r"(?m)^ *\d+ +[0-9A-F]{8} 0F8[0-9A-F]")


class CCookbook(unittest.TestCase):
    """Every example in docs/c-cookbook.md is a whole program for the C Starter Kit."""
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(TOOLS, "..", "docs", "c-cookbook.md"), encoding="utf-8") as f:
            cls.page = f.read()
        cls.examples = [c for c in re.findall(r"```c\n(.*?)```", cls.page, re.S) if "int main(void)" in c]

    def test_contents(self):
        """The same examples as in the assembly cookbook, each named once in the table."""
        with open(os.path.join(TOOLS, "..", "docs", "bios-cookbook.md"), encoding="utf-8") as f:
            other = f.read()
        links = [sorted(re.findall(r"\]\(#([^)]+)\)", page[:page.index("\n---\n")])) for page in (self.page, other)]
        self.assertEqual(links[0], links[1])
        self.assertEqual(len(links[0]), len(self.examples))

    @unittest.skipUnless(shutil.which("ia16-elf-gcc") and shutil.which("make"), "needs ia16-elf-gcc and make")
    def test_build(self):
        with tempfile.TemporaryDirectory() as d:
            kit = os.path.join(d, "kit")
            shutil.copytree(os.path.join(TOOLS, "..", "examples", "c-starter"), kit,
                            ignore=shutil.ignore_patterns("*.o", "*.com", "*.bin", "*.img"))
            for number, example in enumerate(self.examples):
                with self.subTest(example=number + 1):
                    with open(os.path.join(kit, "mine%d.c" % number), "w") as f:
                        f.write(example)
                    p = subprocess.run(["make", "-C", kit, "GAME=mine%d" % number, "CC=ia16-elf-gcc -Werror"],
                                       capture_output=True, text=True)
                    self.assertEqual(p.returncode, 0, p.stderr)


class CookbookDisk(unittest.TestCase):
    def test_fold(self):
        self.assertEqual(cookdisk.fold("short"), "short")
        for text in ("  a = b;" + " " * 60 + "/* some words of comment */", "  call(" + "word, " * 20 + "end);",
                     "x" * 70 + " ; a comment"):
            lines = cookdisk.fold(text).split("\n")
            self.assertLess(max(map(len, lines)), 80)
            self.assertEqual(sorted(" ".join(lines).split()), sorted(text.split()))

    @unittest.skipUnless(ASSEMBLER, "needs yasm or nasm")
    def test_image(self):
        with tempfile.TemporaryDirectory() as d, mock.patch("sys.stdout"):
            path = os.path.join(d, "c.img")
            with mock.patch("sys.argv", ["cookdisk.py", path]):
                cookdisk.main()
                with self.assertRaises(ToolError):
                    cookdisk.main()                             # never replaces a file unasked
                makedisk.extract(makedisk.Disk(open_bytes(path)), d)
            data = open_bytes(path)
            self.assertEqual(data[5 * 512:5 * 512 + 11], b"MINIDOS SYS")
            self.assertIn(b"COOK.COM\0", data[12 * 512:12 * 512 + 2560])
            self.assertNotIn(b"test disk", data[12 * 512:12 * 512 + 2560])
            menu = open_bytes(os.path.join(d, "COOK.COM"))
            at = menu.index(b"BOX.COM\0") - 16 * 12             # the table is right before the texts
            text = lambda address: menu[address - 0x100:menu.index(b"\0", address - 0x100)].decode()
            for number, (title, (name, _)) in enumerate(cookdisk.EXAMPLES.items()):
                entry = struct.unpack_from("<6H", menu, at + 12 * number)
                self.assertEqual((text(entry[0]), text(entry[1])), (name + ".COM", title))
                self.assertLess(len(text(entry[2])), 78)
                for source in entry[3:5]:
                    self.assertLess(max(map(len, text(source).split("\n"))), 80)
                self.assertEqual(entry[5], name == "RAMCART")
                subprocess.run([ASSEMBLER, "-f", "bin", name + ".ASM", "-o", "again.com"], cwd=d, check=True)
                self.assertEqual(open_bytes(os.path.join(d, "again.com")), open_bytes(os.path.join(d, name + ".COM")))
        self.assertTrue(all(len(line) < 80 for line in cookdisk.README.splitlines()))


def open_bytes(path):
    with open(path, "rb") as f:
        return f.read()


class ReplacementKeyboard(unittest.TestCase):
    """The Arduino program, on this computer, with a pretended PS/2 keyboard and mouse."""
    @classmethod
    def setUpClass(cls):
        compiler = shutil.which("c++")
        if not compiler:
            raise unittest.SkipTest("no C++ compiler")
        cls.folder = tempfile.TemporaryDirectory()
        cls.program = os.path.join(cls.folder.name, "sim")
        subprocess.run([compiler, "-std=c++11", "-O2", "-Wall", "-Wextra", "-Werror", "-o", cls.program,
                        os.path.join(TOOLS, "tests", "keyboard_sim.cpp")], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def run_it(self, events, loop=40):
        """Gives [(ms, byte)], read from the wire as the Mindset's 8042 does it, and what the PS/2 devices were told."""
        text = "\n".join("%d %s" % e for e in events)
        out = subprocess.run([self.program, str(loop)], input=text, stdout=subprocess.PIPE, check=True, universal_newlines=True).stdout
        edges, told, got = [], [], []
        for line in out.splitlines():
            a, b = line.split(" ", 1)
            if a.isdigit():
                edges.append((int(a), int(b)))
            else:
                told.append(line)
        times = [t for t, _ in edges]
        low = lambda t: edges[bisect.bisect_right(times, t) - 1][1] == 0
        end = 0
        for i, (t, level) in enumerate(edges):
            if level or t < end:
                continue
            fall = edges[i + 1][0]                              # the bits count from here
            self.assertLess(fall - t, 830)
            self.assertFalse(low(fall + 73))
            bits = [low(fall + 73 + 161 * k) for k in range(1, 10)]
            self.assertEqual(sum(bits) % 2, 0, "parity")
            end = fall + 73 + 161 * 9 + 87
            self.assertFalse(low(end), "rest")
            got.append((t // 1000, sum(b << k for k, b in enumerate(bits[:8]))))
        for (a, _), (b, _) in zip(got, got[1:]):
            self.assertGreaterEqual(b - a, 3)                   # one byte every 4 ms
        return got, told

    def tables(self):
        with open(os.path.join(TOOLS, "arduino", "mindset_keyboard", "mindset_core.h"), encoding="utf-8") as f:
            text = f.read()
        names = {n: int(v, 16) for n, v in re.findall(r"(KEY_\w+) = 0x(\w\w)", text)}
        out = []
        for name in ("PLAIN_KEYS", "EXTENDED_KEYS"):
            part = text.split(name + "[] = {")[1].split("};")[0]
            out.append([(int(a, 16), names[b] if b in names else int(b, 16)) for a, b in re.findall(r"\{0x(\w\w), (\w+)\}", part)])
        return out

    def test_every_key(self):
        plain, extended = self.tables()
        for table in (plain, extended):
            self.assertEqual(len({a for a, _ in table}), len(table))
        # Every code of the original: 1 to 44h, the block from 46h, and Start to Break
        missing = set(range(1, 0x59)) - {b for _, b in plain + extended}
        self.assertEqual(missing, {0x45, 0x4A, 0x4C, 0x4E, 0x55})       # 55h is Pause, which has its own long code
        for loop in (20, 60):
            events, want, t = [(100000, "S 1")], [], 500000
            for prefix, table in (("", plain), ("E0 ", extended)):
                for ps2, code in table:
                    events += [(t, "K %s%02X" % (prefix, ps2)), (t + 30000, "K %sF0 %02X" % (prefix, ps2))]
                    want += [code] if code in (0x3A, 0x46) else [code, code | 0x80]
                    t += 60000
            events.append((t, "K E1 14 77 E1 F0 14 F0 77"))
            got, _ = self.run_it(events, loop)
            got = [b for ms, b in got if ms > 400]
            self.assertEqual(got, want + [0x55, 0xD5])

    def test_switch_and_repeat(self):
        got, _ = self.run_it([(50000, "K 1C"), (100000, "S 1"), (500000, "K 1C"), (520000, "K 1C"), (1130000, "K F0 1C"), (1300000, "S 0"), (1400000, "K 1C")])
        self.assertEqual([b for _, b in got], [0x70] * 19 + [0x6F, 0xFF, 0xFF, 0, 0] + [0x1E] * 4 + [0x9E] + [0x7E] * 19)
        times = [ms for ms, b in got if b == 0x1E]
        self.assertTrue(all(abs(b - a - want) <= 4 for a, b, want in zip(times, times[1:], (510, 50, 50))), times)

    def test_locks(self):
        """Caps Lock counts as pressed until it is pressed again."""
        got, told = self.run_it([(100000, "S 1"), (500000, "K 58"), (520000, "K F0 58"), (600000, "K 1C F0 1C"), (700000, "K 58 F0 58"), (900000, "K 7E F0 7E")])
        self.assertEqual([b for ms, b in got if ms > 400], [0x3A, 0x1E, 0x9E, 0xBA, 0x46])
        self.assertEqual(told, ["keyboard " + b for b in ("ED", "04", "ED", "00", "ED", "01")])

    def test_mouse(self):
        """The packets, also while typing, and a mouse that is plugged in late."""
        moves = [(3000000 + 15000 * i, "M 38 FF FE") for i in range(40)]        # 1 left, 2 down
        keys = [(3000000 + 50000 * i, "K 1C F0 1C") for i in range(12)]
        got, told = self.run_it([(100000, "S 1"), (300000, "P 1")] + moves + keys + [(3800000, "M 09 00 00"), (3900000, "M 08 00 00"), (4000000, "M 0A 00 00")])
        self.assertEqual(told, ["mouse F4"])
        data, x, y, buttons, typed = [b for ms, b in got if ms > 400], 0, 0, [], []
        while data:
            b = data.pop(0)
            if b & 0xF0 == 0x60:
                a, dx, dy = data[:2], data[2], data[3]
                del data[:4]
                self.assertEqual(a, [0xFF, 0xFF])
                x += dx - 256 * (dx > 127)
                y += dy - 256 * (dy > 127)
                buttons.append(b)
            else:
                typed.append(b)
        self.assertEqual((x, y, buttons[-3:]), (-40, 80, [0x6E, 0x6F, 0x6D]))
        self.assertEqual(typed, [0x1E, 0x9E] * 12)

    def test_fast_mouse(self):
        got, _ = self.run_it([(100000, "S 1"), (300000, "P 1")] + [(3000000 + 15000 * i, "M 08 FF 00") for i in range(40)])
        self.assertLess(got[-1][0], 3600 + 120)                 # it stops soon after the hand does


class SocketMouse(unittest.TestCase):
    """The Arduino program for a PS/2 mouse, read by a pretended keyboard with the times of the original."""
    @classmethod
    def setUpClass(cls):
        compiler = shutil.which("c++")
        if not compiler:
            raise unittest.SkipTest("no C++ compiler")
        cls.folder = tempfile.TemporaryDirectory()
        cls.program = os.path.join(cls.folder.name, "sim")
        subprocess.run([compiler, "-std=c++11", "-O2", "-Wall", "-Wextra", "-Werror", "-o", cls.program,
                        os.path.join(TOOLS, "tests", "mouse_sim.cpp")], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def run_it(self, events, bit=80):
        """Gives [(ms, buttons, x, y)] for the readings that kbd_v3.0 passes on, and the other lines."""
        out = subprocess.run([self.program, str(bit)], input="\n".join("%d %s" % e for e in events), stdout=subprocess.PIPE,
                             check=True, universal_newlines=True).stdout
        passed, other, old = [], [], None
        for line in out.splitlines():
            if not line.startswith("="):
                other.append(line)
                continue
            part = line.split()
            v = [int(p, 16) for p in part[1:6]]
            new = v[4] >> 4, v[0] & 15 | (v[1] & 15) << 4, v[2] & 15 | (v[3] & 15) << 4
            if old and (new[0] != old[0] or any(b >> 4 != b & 15 or b != a for a, b in zip(old[1:], new[1:]))):
                passed.append((float(part[6]), new[0]) + tuple(b - 256 * (b > 127) for b in new[1:]))
            old = new
        return passed, other

    def test_no_step_is_lost(self):
        for bit in (66, 80, 100):
            rnd, events, sums = random.Random(bit), [(100, "K 1")], [0, 0]
            for i in range(250):
                step = rnd.choice([(-1, 0), (-1, -1), (17, 0), (rnd.randint(-3, 3), rnd.randint(-3, 3)), (rnd.randint(-40, 40), rnd.randint(-40, 40))])
                sums = [a + b for a, b in zip(sums, step)]
                events += [(400 + 20 * i, "X %d" % step[0]), (400 + 20 * i, "Y %d" % step[1])]
            passed, _ = self.run_it(events + [(5800, "E")], bit)
            self.assertEqual([sum(p[2] for p in passed), sum(p[3] for p in passed)], sums)

    def test_slow_to_the_left(self):
        passed, _ = self.run_it([(100, "K 1")] + [(400 + 20 * i, "X -1") for i in range(100)] + [(2600, "E")])
        self.assertEqual(sum(p[2] for p in passed), -100)

    def test_buttons(self):
        passed, other = self.run_it([(100, "K 1"), (500, "B 1"), (700, "B 3"), (900, "B 2"), (1100, "B 0"), (1300, "E")])
        self.assertEqual([p[1:] for p in passed], [(2, 0, 0), (0, 0, 0), (1, 0, 0), (3, 0, 0)])
        self.assertTrue(all(0 <= p[0] - t < 50 for p, t in zip(passed, (500, 700, 900, 1100))))
        self.assertEqual([o for o in other if o.startswith("mouse")][:4], ["mouse F0", "mouse E8", "mouse 02", "mouse EB"])
        self.assertFalse([o for o in other if "BAD" in o])

    def test_plugged_in_late(self):
        """Pulling the mouse out lets go of the button. The light tells whether a mouse answers, also without a keyboard."""
        passed, other = self.run_it([(0, "P 0"), (100, "K 1"), (1000, "P 1"), (1500, "B 1"), (1700, "P 0"), (2000, "E")])
        self.assertEqual([p[1] for p in passed], [2, 3])
        self.assertEqual([o.split()[1] for o in other if o.startswith("light")], ["1", "0"])
        _, other = self.run_it([(1000, "E")])
        self.assertEqual([o.split()[1] for o in other if o.startswith("light")], ["1"])

    def test_guide(self):
        """The contacts in the guide and in the program are the same."""
        with open(os.path.join(TOOLS, "..", "docs", "mouse-and-joystick.md"), encoding="utf-8") as f:
            guide = f.read()
        with open(os.path.join(TOOLS, "arduino", "mindset_mouse", "mindset_mouse.ino"), encoding="utf-8") as f:
            program = f.read()
        self.assertIn("A0 to A3  Q0 to Q3 (socket 3, 4, 9, 5)", program)
        names = dict((n, c) for c, n in re.findall(r"^\| (\d+) \| `(\w+)", guide, re.M))
        wires = dict(re.findall(r"^\| `([AD]\d)` \| Mindset \**(\d+)", guide, re.M))
        self.assertEqual(wires, {"A0": names["Q0"], "A1": names["Q1"], "A2": names["Q2"], "A3": names["Q3"], "A4": names["SW1"],
                                 "A5": names["SW2"], "D2": names["HC"], "D8": names["SHL"], "D9": names["SXY"]})


class ChipFinder(unittest.TestCase):
    """chipfinder.html and docs/chips.md must say the same."""
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(TOOLS, "chipfinder.html"), encoding="utf-8") as f:
            cls.data = json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>', f.read(), re.S).group(1))
        with open(os.path.join(TOOLS, "..", "docs", "chips.md"), encoding="utf-8") as f:
            cls.doc = f.read()

    def js(self, body):
        return run_js(self, page_core("chipfinder.html"), "const C = MindsetChips, D = %s;" % json.dumps(self.data) + body)

    def test_same_as_the_document(self):
        rows = []
        for _, name, _, chips in self.data["boards"]:
            self.assertIn("\n## %s\n" % name, self.doc)
            for chip, kind, flags, job, sheets, fault in chips:
                rows.append("| `%s` | %s | %s | %s | %s |" % (chip, kind + ("\\*" if "s" in flags else ""), job, fault, ", ".join("`%s`" % s for s in sheets) or "–"))
        self.assertEqual(re.findall(r"^\| `.*\|$", self.doc, re.M), rows)
        self.assertEqual(re.findall(r"^\| \*\*(.*?)\*\* \| .* \| (.*) \|$", self.doc, re.M)[:len(self.data["problems"])],
                         [(name, advice) for name, advice, _ in self.data["problems"]])
        for name in ("README.md", "docs/repair-guide.md"):
            with open(os.path.join(TOOLS, "..", name), encoding="utf-8") as f:
                self.assertRegex(f.read(), r"\b%d (chips|parts)" % len(rows))

    def test_lists(self):
        with open(os.path.join(TOOLS, "..", "docs", "schematics.md"), encoding="utf-8") as f:
            sheets = set(re.findall(r"`(\w+)\.tif`", f.read()))
        have = {}
        for board, _, _, chips in self.data["boards"]:
            have[board] = {c[0] for c in chips}
            self.assertEqual(len(have[board]), len(chips), board)               # no number twice
            self.assertLessEqual({s for c in chips for s in c[4]}, sheets, board)
        self.assertEqual({"U%d" % n for n in range(1, 83)} - have["main"], {"U27", "U82"})
        for name, _, suspects in self.data["problems"]:
            for board, chips in suspects:
                self.assertLessEqual(set(chips), have[board], name)

    def test_search(self):
        got = self.js("""const ids = (t, b) => C.search(D, t, b).map(c => c.board + c.id);
            return [ids("u77", ""), ids("U7", "main"), ids("U7 U8", "main"), ids("74ls244", "main"), ids("KEYBOARD dead", "key4").length, ids("nonsense", ""), ids("", "").length,
                    D.problems.map((p, i) => C.suspects(D, i, "").every(Boolean)), C.suspects(D, D.problems.findIndex(p => p[0].startsWith("No sound")), "").map(c => c.id)];""")
        self.assertEqual(got[:4], [["mainU77", "expU77"], ["mainU7"], ["mainU7", "mainU8"], ["mainU39", "mainU77"]])
        self.assertGreater(got[4], 3)
        self.assertEqual(got[5:7], [[], sum(len(b[3]) for b in self.data["boards"])])
        self.assertEqual(set(got[7]), {True})
        self.assertEqual(got[8][0], "U16")


class PrintViewer(unittest.TestCase):
    """printviewer.html, the examples that print, and the printing guide."""
    def run_print(self, data, options="{}", body="return [r.pages.length, r.strange, r.pages.map(Print.text)];"):
        return run_js(self, page_core("printviewer.html"), "const r = Print.run(%s, %s); %s" % (js_hex(data), options, body))

    def rows(self, data, options="{}"):
        """The rows of dots that a print has on its first page."""
        return self.run_print(data, options, "return [...new Set(r.pages[0].dots.filter((v, i) => i % 3 == 1))].sort((a, b) => a - b);")

    def test_text_and_pages(self):
        self.assertEqual(self.run_print(b"One\r\n\x1bEbold\x1bF\r\n\x0cTwo"), [2, [], ["One\nbold\n", "Two\n"]])
        pages, strange, _ = self.run_print(b"\x1bzA")
        self.assertEqual((pages, len(strange)), (1, 1))
        self.assertEqual(self.run_print(b"line\r\n" * 70)[0], 2)

    def test_carriage_return(self):
        """Without line feeds, the printer has to make them. With them, it must not."""
        alone, both = b"A\rB\rC\r", b"A\r\nB\r\nC\r\n"
        self.assertEqual(self.run_print(alone)[2], ["A\nB\nC\n"])
        self.assertEqual(self.run_print(both)[2], ["A\nB\nC\n"])
        self.assertNotIn("\nB", self.run_print(alone, '{feed: "no"}')[2][0])
        self.assertIn("A\n\nB", self.run_print(both, '{feed: "yes"}')[2][0])

    def test_dots(self):
        """One byte is a column, with the highest bit on top; 13 and 27 are dots like the others."""
        self.assertEqual(self.run_print(b"\x1bK\x03\x00\x80\x0d\x1b", body="return r.pages[0].dots;"),
                         [v for x, byte in enumerate((0x80, 0x0D, 0x1B)) for row in range(8) if byte & 0x80 >> row for v in (x * 12, 8 + row * 3, 12)])
        first, second = (self.rows(b"\x1b3\x18" + b"\x1bK\x01\x00\xff\r\n" * n) for n in (1, 2))
        self.assertEqual(second, first + [y + 24 for y in first])      # no gap between two rows

    def test_letters_of_a_bios(self):
        """Letter A is found in each size that a boot.rom has. No other file is taken."""
        for size, more in ((0x8000, 0), (0x8000, 0x1800), (0x10000, 0), (0x10000, 0x1800)):
            rom = bytearray(size + more)
            at = size - 0x10000 + 0xF66E + (0x41 ^ 0x80) * 8
            rom[at:at + 8] = bytes(range(1, 9))
            got = run_js(self, page_core("printviewer.html"), "const f = Print.letters(%s); return Array.from({length: 8}, (_, i) => f[65 * 8 + i]);" % js_hex(bytes(rom)))
            self.assertEqual(got, list(range(1, 9)), (size, more))
        self.assertIsNone(run_js(self, page_core("printviewer.html"), "return Print.letters(new Uint8Array(1000));"))

    def test_basic_example(self):
        """The part that the guide shows is the one of printscreen.bas, and BASIC can load it."""
        with open(os.path.join(TOOLS, "examples", "printscreen.bas"), encoding="utf-8") as f:
            text = f.read()
        with open(os.path.join(TOOLS, "..", "docs", "printing-guide.md"), encoding="utf-8") as f:
            programs = re.findall(r"```basic\n(.*?)```", f.read(), re.S)
        self.assertTrue(text.endswith(programs[1]))
        for program in [text] + programs:
            self.assertEqual(basic.to_program(program.encode())[1], [])

    @unittest.skipUnless(ASSEMBLER, "needs yasm or nasm")
    def test_no_386_jumps(self):
        """Yasm makes a jump that is too far into a 386 instruction, and a Mindset hangs."""
        with tempfile.TemporaryDirectory() as d:
            subprocess.run([ASSEMBLER, "-f", "bin", os.path.join(TOOLS, "examples", "printpic.asm"), "-o", os.path.join(d, "p.com"),
                            "-l", os.path.join(d, "p.lst")], check=True)
            with open(os.path.join(d, "p.lst")) as f:
                self.assertEqual(re.findall(r"^ *\d+ [0-9A-F]{8} 0F8[0-9A-F].*$", f.read(), re.M), [])


class DocumentList(unittest.TestCase):
    """The README lists every document once, and its links at the top are its groups."""
    def test_list(self):
        with open(os.path.join(TOOLS, "..", "README.md"), encoding="utf-8") as f:
            part = re.search(r"^## All Documents\n(.*?)^## ", f.read(), re.M | re.S).group(1)
        docs = ["docs/" + n for n in os.listdir(os.path.join(TOOLS, "..", "docs")) if n.endswith(".md")]
        self.assertEqual(sorted(re.findall(r"^\| \[\*\*.*?\*\*\]\(([^)]+)\)", part, re.M)), sorted(docs + ["tools/README.md"]))
        headings = re.findall(r"^### (.+)$", part, re.M)
        self.assertEqual(re.findall(r"\[([^]]+)\]\(#([^)]+)\)", part),
                         [(h, re.sub(r"[^a-z0-9 -]", "", h.lower()).replace(" ", "-")) for h in headings])


class PaletteCalculator(unittest.TestCase):
    """palette.html picks and writes the same colors as palette.py."""
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(TOOLS, "palette.html"), encoding="utf-8") as f:
            page = f.read()
        data = page[page.index("  var LEVELS"):page.index("  var BIT_LABELS")]
        pure = page[page.index("  function hex4"):page.index("  function buildStrip")]
        tables = page[page.index("  function formatAsmTable"):page.index("  function render")]
        cls.core = data + "var palette = STANDARD.slice();" + pure + tables

    def test_all_colors(self):
        got = run_js(self, self.core, """const out = [];
            for (let w = 0; w < 512; w++) out.push([nearestTtl(w & 7, w >> 3 & 7, w >> 6), tvCss(w)]);
            return [STANDARD, out];""")
        self.assertEqual(got[0], makeimage.DEFAULT_PALETTE)
        for word, (monitor, color) in enumerate(got[1]):
            self.assertEqual(monitor, palette_word(word & 7, word >> 3 & 7, word >> 6) >> 12, word)
            self.assertEqual(color, "#%02X%02X%02X" % word_rgb(word))

    def test_tables(self):
        asm, c = run_js(self, self.core, "return [formatAsmTable(), formatCTable()];")
        self.assertEqual([int(h, 16) for h in re.findall(r"\b([0-9][0-9A-F]{3,4})h\b", asm.split("; Load")[0])], makeimage.DEFAULT_PALETTE)
        self.assertEqual([int(h, 16) for h in re.findall(r"0x([0-9A-F]{4})", c)], makeimage.DEFAULT_PALETTE)


class StartPage(unittest.TestCase):
    """start.html opens every browser tool, and each one links back."""
    def read(self, name):
        with open(os.path.join(TOOLS, name), encoding="utf-8") as f:
            return f.read()

    def test_links(self):
        page = self.read("start.html")
        pages = {n for n in os.listdir(TOOLS) if n.endswith(".html")} - {"start.html", "commander.html"}   # needs commander.py
        self.assertEqual(sorted(re.findall(r'<h3><a href="([^"]+)" target="_blank">', page)), sorted(pages))    # each one once
        for name in pages:
            self.assertIn('<a href="start.html" target="_blank">All tools</a>', self.read(name), name)

    def test_groups(self):
        """The links at the top are the headings of the groups, in the same order. The card is there too."""
        page = self.read("start.html")
        self.assertEqual(re.findall(r'<a href="#(\w+)">(.*?)</a>', page), re.findall(r'<section id="(\w+)">\s*<h2>(.*?)</h2>', page))
        for group in re.findall(r"<section.*?</section>", page, re.S):
            self.assertIn("<h3>", group)
        self.assertIn('href="../docs/quick-reference.html"', page)
        self.assertTrue(os.path.exists(os.path.join(TOOLS, "..", "docs", "quick-reference.html")))

    def test_browser_functions(self):
        """A function open() of a page would hide window.open, which "Try it" needs."""
        for name in os.listdir(TOOLS):
            if name.endswith(".html"):
                self.assertIsNone(re.search(r"^(async )?function (open|close|focus|print|find|alert|confirm|scroll)\b", self.read(name), re.M), name)

    def test_guides_exist(self):
        page = self.read("start.html")
        matches = re.findall(r'href="((?:\.\./docs|guides)/[^"#]+\.html)(?:#([^"]*))?"', page)
        self.assertGreater(len(matches), 10)
        for rel, anchor in matches:
            if rel == "../docs/quick-reference.html":
                self.assertTrue(os.path.exists(os.path.join(TOOLS, rel)))
                continue
            md_path = os.path.join(TOOLS, rel[:-5] + ".md")
            self.assertTrue(os.path.exists(md_path), md_path)
            with open(md_path, encoding="utf-8") as f:
                text = f.read()
            slugs = [re.sub(r"[^a-z0-9 -]", "", h.lower()).replace(" ", "-") for h in re.findall(r"^#+ (.+)$", text, re.M)]
            self.assertTrue(not anchor or anchor in slugs, rel + "#" + anchor)


class FontEditor(unittest.TestCase):
    """fonteditor.html has its own copy of makefont.py; the files must be the same."""
    PNG = read_png(os.path.join(TOOLS, "examples", "font.png"))

    @classmethod
    def setUpClass(cls):
        flat = [v for row in cls.PNG for p in row for v in p]
        cls.core = page_core("fonteditor.html") + ("\nconst src = {data: %s, width: %d, height: %d}, S = Mindset.parse(Mindset.SAMPLE);"
                                                   % (json.dumps(flat), len(cls.PNG[0]), len(cls.PNG)))

    def js(self, body):
        return run_js(self, self.core, body)

    def test_same_files(self):
        chars = "".join(map(chr, range(32, 127)))
        cases = [(mode, wide, spacing, text) for mode in MODES for wide, spacing, text in
                 ((True, 1, "Hello, Mindset!\nAgain"), (False, 0, None), (True, 3, "x" * 90), (False, 2, "A B"))]
        got = self.js("""const chars = %s; return %s.map(([mode, proportional, spacing, text]) => {
            const v = {...Mindset.setMode(Mindset.fromPicture(S, src, 8, 8, chars), mode), proportional, spacing, text: text || ""};
            return [Array.from(Mindset.toCom(v)), Mindset.toHeader(v, "f"), Mindset.toAsm(v, "f"), Array.from(Mindset.draw(v)).join("")];
        });""" % (json.dumps(chars), json.dumps(cases)))
        for (mode, wide, spacing, text), (com, header, asm, screen) in zip(cases, got):
            bpp = MODES[mode][2]
            font = makefont.cut(self.PNG, 8, 8, chars, wide, spacing)
            lines = makefont.layout(font, text, *MODES[mode][:2])
            color = (1 << bpp) - 1
            self.assertEqual(bytes(com), makefont.font_com(font, lines, mode, color), (mode, text))
            self.assertEqual(header, makefont.font_header(font, bpp, "f"))
            self.assertEqual(asm, makefont.font_asm(font, bpp, "f"))
            self.assertEqual(screen, "".join(str(p) for row in makefont.draw(font, lines, mode, color) for p in row))

    def test_gaps_and_missing_space(self):
        got = self.js("""return [true, false].map(proportional => {
            const v = {...Mindset.fromPicture(S, src, 8, 8, "AC!"), proportional, spacing: 1, text: "A C"};
            return [Array.from(Mindset.toCom(v)), Mindset.toHeader(v, "f")];
        });""")
        for wide, (com, header) in zip((True, False), got):
            font = makefont.cut(self.PNG, 8, 8, "AC!", wide, 1)
            self.assertEqual(header, makefont.font_header(font, 4, "f"))
            makefont.spaced(font)
            self.assertEqual(bytes(com), makefont.font_com(font, makefont.layout(font, "A C", 320, 200), 2, 15))

    def test_changes(self):
        got = self.js("""const M = Mindset, list = Array.from, v = {...M.create(S, 3, 2), glyphs: {65: Uint8Array.of(1, 0, 0, 0, 1, 1)}}, g = v.glyphs[65];
            const bad = [], fail = f => { try { f(); bad.push(""); } catch (e) { bad.push(e.message); } };
            fail(() => M.create(S, 0, 5)); fail(() => M.create(S, 65, 5)); fail(() => M.parse({})); fail(() => M.parse({...M.SAMPLE, glyphs: {65: "12"}}));
            fail(() => M.fromPicture(S, src, 7, 8)); fail(() => M.fromPicture(S, src, 8, 8, "AA")); fail(() => M.fromPicture(S, src, 8, 8, "\u4e00"));
            fail(() => M.toCom({...S, text: "\u00e4"})); fail(() => M.toCom({...S, text: "A\\n".repeat(30).replace(/\\\\n/g, String.fromCharCode(10))}));
            fail(() => M.check({...S, glyphs: {}})); fail(() => M.twice(M.resize(S, 33, 8)));
            const sheet = M.sheet(S), data = list(sheet.dots).flatMap(d => [0, 0, 0, d * 255]), again = M.fromPicture(S, {...sheet, data}, 8, 8, "");
            return [list(M.flipX(g, 3, 2)), list(M.flipY(g, 3, 2)), list(M.shift(g, 3, 2, 1, 0)), list(M.shift(g, 3, 2, 0, -1)), list(M.bold(v).glyphs[65]),
                    list(M.resize(v, 2, 3).glyphs[65]), list(M.twice(v).glyphs[65]).join(""), bad, M.toJson(again) === M.toJson(S),
                    M.toJson(M.parse(JSON.parse(M.toJson(S)))) === M.toJson(S), M.codes(S).length, [0, 1, 2].map(m => M.setMode(S, m).color)];""")
        self.assertEqual(got[:7], [[0, 0, 1, 1, 1, 0], [0, 1, 1, 1, 0, 0], [0, 1, 0, 0, 0, 1], [0, 1, 1, 0, 0, 0], [1, 1, 0, 0, 1, 1],
                                   [1, 0, 0, 1, 0, 0], "110000110000001111001111"])
        self.assertTrue(all(got[7]), got[7])
        self.assertEqual(got[8:], [True, True, 95, [1, 3, 15]])

    @unittest.skipUnless(ASSEMBLER, "needs yasm or nasm")
    def test_assembly_is_valid(self):
        font = makefont.cut(self.PNG, 8, 8, None, True)
        with tempfile.TemporaryDirectory() as d:
            path, out = os.path.join(d, "f.asm"), os.path.join(d, "f.bin")
            with open(path, "w") as f:
                f.write("org 100h\n" + makefont.font_asm(font, 4, "f"))
            subprocess.run([ASSEMBLER, "-f", "bin", path, "-o", out], check=True)
            with open(out, "rb") as f:
                got = f.read()
        head, tail, bits = makefont.descriptor(font, 4)
        at = struct.unpack_from("<H", got, 8)[0] - 0x100
        self.assertEqual((got[:8], got[10:12 + len(tail)], got[at:]), (head, bytes(2) + tail, bits))


class SpriteEditor(unittest.TestCase):
    """spriteeditor.html has its own copy of animate.py's program; the files must be the same."""
    BALL = animate.load([os.path.join(TOOLS, "examples", "ball.png")], (8, 1))[0]
    BLACK = palette_word(0, 0, 0)

    @classmethod
    def setUpClass(cls):
        cls.core = page_core("spriteeditor.html")
        flat = [v for y in range(len(cls.BALL[0])) for f in cls.BALL for p in f[y] for v in p]
        cls.core += ("\nconst ball = {data: %s, width: %d, height: %d}, S = Mindset.parse(Mindset.SAMPLE);"
                     % (json.dumps(flat), 8 * len(cls.BALL[0][0]), len(cls.BALL[0])))

    def js(self, body):
        return run_js(self, self.core, body)

    @unittest.skipUnless(ASSEMBLER, "needs yasm or nasm")
    def test_many_sprites_for_basic(self):
        """The machine program in the page is the assembled source, and the files fit together."""
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "x")
            subprocess.run([ASSEMBLER, "-f", "bin", os.path.join(TOOLS, "examples", "basicsprite.asm"), "-o", out], check=True)
            with open(out, "rb") as f:
                code = f.read()
        got = self.js("""return [0, 1, 2, 3, 4, 5, 6].flatMap(m => [1, 6, 16].map(n => {
            const v = Mindset.setMode(S, m); return [m, n, Array.from(Mindset.toSprites(v, n)), Mindset.toSpriteProgram(v, "fish", n), v.width, v.height, v.frames.length, v.words]; }));""")
        for mode, count, data, text, w, h, frames, words in got:
            data = bytes(data)
            size = struct.unpack_from("<BHHH", data)[3]
            self.assertEqual((data[:5], size, size % 2), (b"\xfd\0\0\0\0", len(data) - 7, 0))
            self.assertNotIn(26, divmod(size, 256))                 # BLOAD would hang
            body = data[7:]
            self.assertEqual((body[:4], body[78:len(code)]), (code[:4], code[78:]))
            sw, sh, bpp = MODES[mode]
            self.assertEqual(struct.unpack_from("<5H", body, 4), (mode, count, frames, w, h))
            self.assertEqual(struct.unpack_from("<2H", body, 18), (sw, sh))
            self.assertEqual(list(struct.unpack_from("<%dH" % len(words), body, 42)), words)
            slots, order, groups, blocks, under, images, moved = struct.unpack_from("<7H", body, 26)
            piece, room = struct.unpack_from("<2H", body, 74)
            keep = struct.unpack_from("<H", body, 24)[0]
            self.assertEqual((order - slots, groups - order, blocks - groups, under - blocks, piece - under),
                             (38 * count, 4 * count, 16 * count + 16, 20 * count, keep * count))
            self.assertEqual((slots >= len(code), images % 2, piece % 2, images - piece - room), (True, 0, 0, 2))
            self.assertGreaterEqual(room, 2 * keep)                 # one sprite that moves by less than its size
            self.assertLessEqual(images + moved + 1, size)
            self.assertIn(f"DIM S({size // 2 - 1}),T(5,N)", text)
            self.assertIn(f"N={count}:P={frames}", text)
            self.assertEqual(basic.to_program(text.encode())[1], [])
        self.assertEqual(self.js("""return [[S, 0], [S, 33], [{...S, frames: Array(32).fill(new Uint8Array(128 * 128)), width: 128, height: 128}, 9]].map(([v, n]) => {
            try { Mindset.toSprites(v, n); } catch (e) { return e.message.slice(0, 12); } });"""), ["it can move ", "it can move ", "BASIC would "])

    def test_same_programs(self):
        cases = [(mode, motion, speed, fps) for mode in MODES for motion, speed, fps in
                 (("bounce", 2, 10), ("across", 7, 24), ("still", 1, 0.5))]
        got = self.js("""return %s.map(([mode, motion, speed, fps]) => {
            const v = Mindset.fromPicture({...Mindset.setMode(S, mode), motion, speed, fps, words: Mindset.setMode(S, mode).words.map(() => 0)}, ball, 8, 1);
            return Array.from(Mindset.toCom(v, "ball"));
        });""" % json.dumps(cases))
        for (mode, motion, speed, fps), com in zip(cases, got):
            anim = animate.build(self.BALL, None, mode, motion, speed, fps, color=(0, 0, 0))
            self.assertEqual(anim.words[0], self.BLACK)
            self.assertEqual(bytes(com), animate.animation_com(anim, "ball"), (mode, motion))

    def test_same_sources(self):
        got = self.js("""const all = Mindset.fromPicture({...S, words: S.words.map(() => 0)}, ball, 8, 1), one = {...all, frames: all.frames.slice(0, 1)};
            return [Mindset.toHeader(all, "ball"), Mindset.toAsm(all, "ball"), Mindset.toHeader(one, "ball"), Mindset.toAsm(one, "ball"), all.words,
                    Array.from(one.frames[0])];""")
        anim = animate.build(self.BALL, None, fps=8, color=(0, 0, 0))
        self.assertEqual(got[:2], [animate.header(anim, "ball"), animate.assembly(anim, "ball")])
        w = len(self.BALL[0][0])
        index = [got[5][i:i + w] for i in range(0, len(got[5]), w)]
        self.assertEqual(got[2:4], [makeimage.sprite_header("ball", got[4], index, 4), makeimage.sprite_asm("ball", got[4], index, 4)])

    def test_colors_from_a_project(self):
        got = self.js("""const M = Mindset, v = {...M.create(S, 4, 1), frames: [Uint8Array.of(0, 1, 2, 15)]};
            const other = [v.words[1], v.words[15], ...v.words.slice(2, 15), v.words[1]], bad = [];
            for (const d of [{}, {words: [1, 2]}]) try { M.recolor(v, d); } catch (e) { bad.push(e.message); }
            return [M.recolor(v, {palette: other}), M.recolor(v, {words: other}).words, other, v.words, bad].map(x => x.frames ? Array.from(x.frames[0]) : x);""")
        self.assertEqual(got[0], [0, 15, 2, 1])            # the same colors at their new numbers; 0 stays clear
        self.assertEqual(got[1], got[2])
        self.assertEqual(got[4], ["that file has no colors", "that project has 2 colors, but this screen has 16"])

    def test_changes(self):
        got = self.js("""const M = Mindset, list = Array.from, v = {...M.create(S, 3, 2), frames: [Uint8Array.of(1, 2, 3, 4, 5, 0)]}, f = v.frames[0];
            const bad = [], fail = g => { try { g(); bad.push(""); } catch (e) { bad.push(e.message); } };
            fail(() => M.create(S, 0, 5)); fail(() => M.create(S, 129, 5)); fail(() => M.parse({})); fail(() => M.parse({...M.SAMPLE, frames: ["12"]}));
            fail(() => M.fromPicture(S, ball, 7, 3)); fail(() => M.addPicture(S, ball, 8, 1)); fail(() => M.check({...S, fps: 0}));
            fail(() => M.toBasic({...S, frames: Array(9).fill(S.frames[0])}, "A"));
            fail(() => M.toCom({...M.create(S, 128, 128), frames: Array(9).fill(new Uint8Array(16384))}, "a"));
            const four = M.setMode(S, 1), back = M.setMode(four, 2), turned = M.turn(v), g = f.slice();
            M.flood(g, 3, 5, 9);
            return [list(M.flipX(f, 3, 2)), list(M.flipY(f, 3, 2)), list(M.shift(f, 3, 2, 1, 0)), list(M.shift(f, 3, 2, 0, -1)),
                    [turned.width, turned.height, ...turned.frames[0]], list(M.resize(v, 2, 3).frames[0]), list(g), bad,
                    four.words.length, Math.max(...four.frames.flatMap(x => list(x))), back.words.length,
                    M.toJson(M.parse(JSON.parse(M.toJson(S)))) === M.toJson(S), S.frames.length];""")
        self.assertEqual(got[:7], [[3, 2, 1, 0, 5, 4], [4, 5, 0, 1, 2, 3], [3, 1, 2, 0, 4, 5], [4, 5, 0, 1, 2, 3],
                                   [2, 3, 4, 1, 5, 2, 0, 3], [1, 2, 4, 5, 0, 0], [1, 2, 3, 4, 5, 9]])
        self.assertTrue(all(got[7]), got[7])
        self.assertEqual(got[8:], [4, 3, 16, True, 4])

    def test_basic_program(self):
        text = self.js("""return Mindset.toBasic({...S, speed: 2, frames: [...S.frames, ...S.frames]}, "fish");""")
        self.assertTrue(text.endswith("\r\n"))
        lines = text.split("\r\n")[:-1]
        numbers = [int(line.split()[0]) for line in lines]
        self.assertEqual(numbers, sorted(set(numbers)))
        self.assertLess(max(map(len, lines)), 255)
        for target in re.findall(r"(?:GOSUB|THEN) (\d+)", text):
            self.assertIn(int(target), numbers)
        arrays = re.findall(r"(\w)%\(", lines[2])
        self.assertEqual(len(arrays), len(set(arrays)))
        program, warnings = basic.to_program(text.encode())
        self.assertEqual((warnings, len(basic.to_text(program))), ([], len(lines)))


class Files(unittest.TestCase):
    def test_disk_round_trip(self):
        files = [("a.com", os.urandom(5000), 0), ("empty.txt", b"", 0),
                 ("b.dat", os.urandom(1024), 0), ("c", b"x", 0)]
        img = makedisk.create(files)
        self.assertEqual(len(img), 368640)
        self.assertEqual([(n, d) for n, _, _, d in makedisk.read(img)],
                         [(n.upper(), d) for n, d, _ in files])
        full = [("big", bytes(makedisk.CLUSTERS * 1024), 0)]
        self.assertEqual(len(next(makedisk.read(makedisk.create(full)))[3]), len(full[0][1]))
        with self.assertRaises(ToolError):
            makedisk.create(full + [("one", b"x", 0)])
        with self.assertRaises(ToolError):
            makedisk.create([("much_too_long.com", b"", 0)])

    def test_rom_round_trip(self):
        parts = [os.urandom(size) for _, size, _ in bootrom.ROMS]
        rom = bootrom.join(parts)
        self.assertEqual(len(rom), 0x9800)
        self.assertEqual(rom[:2], parts[0][:1] + parts[1][:1])
        self.assertEqual(bootrom.split(rom), parts)

    def test_blit(self):
        text = blitinfo.explain([0x114C, 0, 0, 0, 4, 64, 16, 8, 160, 0xFFFF, 0x2000, 0xB800,
                                 0xFFFF, 0])
        self.assertIn("XOR, source is bitmap", text)
        self.assertIn("16 x 16 pixels at 4 bpp", text)
        self.assertIn("B8000h bit 4  (video RAM)", text)


class Disassembler(unittest.TestCase):
    def text(self, code, ip=0x100):
        n = disasm.decode(bytes.fromhex(code), 0, ip)
        return n and (n.size, n.text)

    def test_instructions(self):
        for code, want in {
            "B83412": "mov ax,0x1234", "268B4702": "mov ax,[es:bx+2]", "8B1E3412": "mov bx,[0x1234]",
            "83C6FE": "add si,-2", "EBFE": "jmp 0x100", "7502": "jnz 0x104", "F3A5": "rep movsw",
            "F2AE": "repne scasb", "C1E004": "shl ax,4", "EA000000F8": "jmp 0xf800:0x0",
            "2EFFA7F70A": "jmp word [cs:bx+0xaf7]", "FF1E2400": "call far [0x24]", "CDEF": "int 0xef",
            "6A10": "push byte 16", "C8040001": "enter 4,1", "F7061E000100": "test word [0x1e],1",
        }.items():
            self.assertEqual(self.text(code), (len(code) // 2, want), code)
        for bad in ("0F", "63C0", "F1", "FFFF", "8EC8", "B8", "26"):
            self.assertIsNone(self.text(bad), bad)

    def test_listing_follows_code_and_names_calls(self):
        # mov ax,1F00h / int EEh / mov bx,2 / jmp [cs:bx+table] / table: a, b / a: ret / b: ret
        prog = disasm.load(bytes.fromhex("B8001FCDEEBB02002EFFA70D01 1101 1201 C3 C3") + b"Hello there",
                           "x.com")
        prog.trace()
        out = "\n".join(prog.listing())
        self.assertIn("Mindset 1Fh: Joystick/Mouse I/O", out)
        self.assertIn("sub_0111:", out)
        self.assertIn("sub_0112:", out)
        self.assertIn('db "Hello there"', out)

    def test_function_names_match_the_reference(self):
        path = os.path.join(TOOLS, "..", "docs", "bios-reference.md")
        with open(path, encoding="utf-8") as f:
            graphics, general = f.read().split("## `INT EFh`")[1].split("## `INT EEh`")
        for text, names in ((graphics, disasm.GRAPHICS), (general, disasm.GENERAL)):
            rows = re.findall(r"^\| `(\w\w)h` \|", text, re.M)
            self.assertEqual([int(r, 16) for r in rows], [i for i, n in enumerate(names) if n])

    def test_our_com_files_decode_completely(self):
        code = makesound.sound_com(makesound.SFX["laser"][1](), "laser")
        prog = disasm.load(code, "laser.com")
        prog.trace()
        self.assertIn("Mindset 25h: Set Sound Registers", "\n".join(prog.listing()))

    def test_bios_notes_parse(self):
        notes = os.listdir(disasm.NOTES)
        self.assertEqual(sorted(notes), sorted(f"{crc:08x}.txt" for crc in biospatch.VERSIONS))
        for name in notes:
            size = 0x8000 if name.startswith("3d84") else 0x10000
            prog = disasm.Program(bytes(size), 0x100000 - size, (0x100000 - size) >> 4, [])
            disasm.read_notes(prog, os.path.join(disasm.NOTES, name))
            self.assertGreater(len(prog.entries), 100)
            self.assertTrue(all(prog.inside(prog.linear(*e)) for e in prog.entries))


class BiosPatch(unittest.TestCase):
    def fake(self, size):
        """A made-up BIOS that has the bytes the patches expect."""
        rom = bytearray(size)
        rom[-16:] = bytes.fromhex("BAA0FFB83CE0EFEA000000F8FFFFFFFF")
        for _, versions in biospatch.PATCHES.values():
            for at, old, _ in versions.get(size, []):
                rom[at:at + len(old)] = old
        rom = biospatch.fix_checksum(rom)
        crc = zlib.crc32(rom)
        biospatch.VERSIONS[crc] = "test"
        self.addCleanup(biospatch.VERSIONS.pop, crc)
        return rom

    def test_apply(self):
        for size in (0x8000, 0x10000):
            rom = self.fake(size)
            new = biospatch.apply(rom, ["joystick"])
            self.assertEqual((len(new), biospatch.word_sum(new)), (size, 0))
            self.assertEqual(biospatch.version(new), "test")
            self.assertEqual(biospatch.state(new, "joystick"), "applied")
            with self.assertRaises(ToolError):
                biospatch.apply(new, ["joystick"])
            with self.assertRaises(ToolError):
                biospatch.apply(rom, ["nonsense"])

    def test_all_patches_together(self):
        for size in (0x8000, 0x10000):
            rom = self.fake(size)
            names = [n for n, (_, versions) in biospatch.PATCHES.items() if size in versions]
            new = biospatch.apply(rom, names)
            self.assertEqual((biospatch.word_sum(new), biospatch.version(new)), (0, "test"))
            for name in names:
                self.assertEqual(biospatch.state(new, name), "applied")
            used = [i for _, versions in biospatch.PATCHES.values()
                    for at, old, _ in versions.get(size, []) for i in range(at, at + len(old))]
            self.assertEqual(len(used), len(set(used)))         # no two patches share a byte

    def test_another_logo(self):
        """Patches and a new logo go together, in any order."""
        for size in (0x8000, 0x10000):
            rom = bytearray(self.fake(size))
            for at, code, _ in logo.PLACES.values():
                code, at = bytes.fromhex(code), at + logo.VERSIONS[size]
                rom[at:at + len(code)] = code
            rom = logo.write(rom, logo.from_text("AB C", LogoTool.COLORS))
            crc = zlib.crc32(biospatch.without_logo(rom))
            biospatch.NO_LOGO[crc] = "test"
            self.addCleanup(biospatch.NO_LOGO.pop, crc)
            new, names = logo.from_text("HELLO", LogoTool.COLORS), ["joystick", "ports", "bootmenu"]
            one, two = biospatch.apply(logo.write(rom, new), names), logo.write(biospatch.apply(rom, names), new)
            self.assertEqual((one, biospatch.version(one)), (two, "test"))
            broken = bytearray(one)
            broken[0x100] ^= 1
            self.assertIsNone(biospatch.version(bytes(broken)))

    def test_cartstart_is_only_for_210(self):
        rom = self.fake(0x8000)
        self.assertEqual(biospatch.state(rom, "cartstart"), "not needed")
        with self.assertRaisesRegex(ToolError, "does not need it"):
            biospatch.apply(rom, ["cartstart"])
        new = biospatch.apply(self.fake(0x10000), ["cartstart"])
        for at in (0x83, 0x39F):
            names = [disasm.decode(new, at, at), disasm.decode(new, at + 1, at + 1)]
            self.assertEqual([(n.name, n.size) for n in names], [("push", 1), ("push", 2)])

    def test_columns_is_only_for_107(self):
        self.assertEqual(biospatch.state(self.fake(0x10000), "columns"), "not needed")
        rom = self.fake(0x8000)
        new = biospatch.apply(rom, ["columns"])
        for at, old, _ in biospatch.COLUMNS:
            was, now = disasm.decode(rom, at, at), disasm.decode(new, at, at)
            self.assertEqual((now.size, now.text), (len(old), was.text.replace("0x4b", "0x6a")))
            self.assertIn("0x4b", was.text)

    def test_code_is_whole_instructions(self):
        for name, (_, versions) in biospatch.PATCHES.items():
            if name in ("cartstart", "columns"):    # no added code
                continue
            for size, edits in versions.items():
                for at, old, new in edits:
                    self.assertEqual(len(old), len(new))
                at, _, code = edits[-1]
                end = code.find(b"\x04\x01\x09\r\n") if name == "bootmenu" else len(code)
                starts, targets, pos = set(), set(), 0
                while pos < end:
                    n = disasm.decode(code, pos, at + pos)
                    starts.add(at + pos)
                    if n.target is not None:
                        targets.add(n.target)
                    pos += n.size
                self.assertEqual(pos, end)
                # The changed places lead to the start of an instruction too.
                for place, _, jump in edits[:-1]:
                    if jump[0] in (0xE8, 0xE9):
                        targets.add(disasm.decode(jump, 0, place).target)
                inside = {t for t in targets if at <= t < at + len(code)}
                self.assertTrue(inside and inside <= starts, (name, hex(size)))

    def test_menu_texts(self):
        for size, edits in biospatch.PATCHES["bootmenu"][1].items():
            at, _, code = edits[-1]
            texts = ["Press Esc for boot menu", "Start from:", "1 Cartridge 1", "2 Cartridge 2",
                     "3 Floppy disk"] + ["4 Hard disk"] * (size == 0x10000)
            for text in texts:
                start = code.rindex(b"\x09" if text[0] == "P" else b"\0", 0,
                                    code.index(text.encode())) + 1
                self.assertEqual(code[start:code.index(0, start)].strip().decode(), text)
                self.assertIn(b"\xBF" + (at + start).to_bytes(2, "little"), code)  # mov di, text
            self.assertEqual(code.count(0xBF), len(texts))

    def test_refuses_other_roms(self):
        rom = bytearray(self.fake(0x8000))
        rom[0x100] ^= 1
        with self.assertRaises(ToolError):
            biospatch.apply(bytes(rom), ["joystick"])
        self.assertIsNone(biospatch.bios_of(bytes(0x8000)))

    def test_command_line_keeps_the_rest_of_boot_rom(self):
        with tempfile.TemporaryDirectory() as d:
            src, dst = os.path.join(d, "boot.rom"), os.path.join(d, "new.rom")
            tail = bytes(range(256)) * 24
            edited = bytearray(self.fake(0x8000) + tail)
            edited[0x200] ^= 0x55
            with open(src, "wb") as f:
                f.write(edited)
            tool = [sys.executable, os.path.join(TOOLS, "biospatch.py")]
            subprocess.run(tool + ["checksum", src, "-o", dst], check=True, capture_output=True)
            with open(dst, "rb") as f:
                new = f.read()
            self.assertEqual(biospatch.word_sum(new[:0x8000]), 0)
            self.assertEqual((new[0x200], new[0x8000:]), (0x55, tail))
            self.assertNotEqual(subprocess.run(tool + ["checksum", src, "-o", src],
                                               capture_output=True).returncode, 0)
            subprocess.run(tool + ["split", dst, "-d", d], check=True, capture_output=True)
            with open(os.path.join(d, "bios_hi.bin"), "rb") as f:
                self.assertEqual(f.read(), new[1:0x8000:2])


class LogoTool(unittest.TestCase):
    COLORS = dict(sides=0x7124, top=0xA072, front=0xB1F0, bottom=0xD1C7, back=0xE03F)

    def fake(self, size):
        """A made-up BIOS with only the instructions the tool changes, holding a logo of ours."""
        rom, move = bytearray(size), logo.VERSIONS[size]
        rom[-16:] = bytes.fromhex("EA000000F800000000000000FFFFFFFF")
        for at, code, _ in logo.PLACES.values():
            code = bytes.fromhex(code)
            rom[at + move:at + move + len(code)] = code
        return logo.write(rom, logo.from_text("AB C", self.COLORS))

    def test_round_trip(self):
        for size in logo.VERSIONS:
            rom = self.fake(size)
            self.assertEqual((len(rom), biospatch.word_sum(rom)), (size, 0))
            found = logo.read(rom)
            want = logo.from_text("AB C", self.COLORS)
            self.assertEqual((found.letters, found.colors), (want.letters, want.colors))
            again = logo.from_json(logo.to_json(found))
            self.assertEqual(logo.write(rom, again), rom)
            for text in ("I", "WELCOME"):
                new = logo.write(rom, logo.from_text(text, self.COLORS))
                self.assertEqual(len(logo.read(new).letters), len(text))
                self.assertEqual(biospatch.word_sum(new), 0)

    def test_letters(self):
        for char in logo.FONT:
            pieces, width = logo.glyph(char)
            for p in pieces:            # clockwise and convex, or the BIOS would not draw them
                for i in range(4):
                    (ax, ay), (bx, by), (cx, cy) = p[i], p[(i + 1) % 4], p[(i + 2) % 4]
                    self.assertGreaterEqual((bx - ax) * (cy - by) - (by - ay) * (cx - bx), -1e-6, char)
            faces = logo.solid(pieces, width, 4, 8)
            edges = {}                  # a closed solid: the sides go around it without a gap
            for a, b in logo.outline(pieces):
                for q, step in ((a, 1), (b, -1)):
                    q = round(q[0], 3), round(q[1], 3)
                    edges[q] = edges.get(q, 0) + step
            self.assertFalse(any(edges.values()), char)
            self.assertEqual({len(f[1]) for f in faces}, {4})
            # The front view shows exactly the pieces: no side faces, no back faces.
            colors = [c for c, _ in logo.view(logo.Logo([(0, 0, faces)], self.COLORS), 0)]
            self.assertEqual(colors.count(logo.FRONT), len(pieces), char)

    def test_drawing(self):
        square = logo.Logo([(0, 0, [(3, ((-20, -10, 0), (20, -10, 0), (20, 10, 0), (-20, 10, 0)))])],
                           self.COLORS)
        rows = logo.picture(square, 0)
        self.assertEqual(sum(c == 3 for row in rows for c in row), 21 * 11)
        self.assertEqual((rows[11][43], rows[21][63], rows[10][43], rows[22][63]), (3, 3, 0, 0))
        self.assertFalse(any(map(any, logo.picture(square, 18))))       # seen from behind
        self.assertEqual(logo.palette_at(square, 0)[2:], (0xA072, 0xB1F0))
        self.assertEqual(logo.palette_at(square, 15)[2:], (0xD1C7, 0xE03F))
        self.assertEqual((logo.divide(-7, 2), logo.rounded(-150, 100), logo.rounded(149, 100)),
                         (-3, -2, 1))

    def test_refuses(self):
        for text in ("", "EIGHTEEN", "a?"):
            with self.assertRaises(ToolError):
                logo.from_text(text, self.COLORS)
        with self.assertRaises(ToolError):
            logo.check_size(logo.from_text("BBBBBBB", self.COLORS))
        with self.assertRaises(ToolError):
            logo.read(bytes(0x8000))
        for text in ("[]", "{", '{"colors": {}, "letters": []}',
                     '{"colors": {}, "letters": [{"x": 200, "z": 0, "faces": []}]}'):
            with self.assertRaises(ToolError):
                logo.from_json(text)

    def test_command_line(self):
        with tempfile.TemporaryDirectory() as d:
            src, dst = os.path.join(d, "boot.rom"), os.path.join(d, "new.rom")
            tail = bytes(range(256)) * 24
            with open(src, "wb") as f:
                f.write(self.fake(0x8000) + tail)

            def tool(*args):
                return subprocess.run([sys.executable, os.path.join(TOOLS, "logo.py"), *args],
                                      capture_output=True).returncode
            self.assertEqual(tool("replace", src, "HI", "--front", "ff0000", "-o", dst), 0)
            with open(dst, "rb") as f:
                new = f.read()
            self.assertEqual((biospatch.word_sum(new[:0x8000]), new[0x8000:]), (0, tail))
            self.assertEqual(logo.read(new[:0x8000]).colors["front"] & 0x1FF, 7)
            self.assertNotEqual(tool("replace", src, "HI", "-o", src, "--force"), 0)
            self.assertNotEqual(tool("replace", src, "HI", "-o", dst), 0)
            for kind in ("gif", "png", "obj", "json"):
                self.assertEqual(tool("extract", dst, "-o", os.path.join(d, "x." + kind)), 0)
            self.assertEqual(len(list(gif.read(os.path.join(d, "x.gif")))), logo.VIEWS)
            self.assertNotEqual(tool("extract", dst, "-o", os.path.join(d, "x.txt")), 0)


def js_hex(data):
    return "Uint8Array.from('%s'.match(/../g), h => parseInt(h, 16))" % bytes(data).hex()


class BiosWorkshop(unittest.TestCase):
    """biosworkshop.html does the same as biospatch.py and bootrom.py."""
    fake = BiosPatch.fake

    def js(self, body):
        return run_js(self, page_core("biosworkshop.html"), body)

    def test_same_data(self):
        got = self.js("return [Bios.PARTS, Bios.VERSIONS, Bios.NO_LOGO, Bios.LOGO, Bios.PATCHES];")
        self.assertEqual(got[0], [list(r) for r in bootrom.ROMS])
        self.assertEqual([{int(k): v for k, v in d.items()} for d in got[1:3]], [biospatch.VERSIONS, biospatch.NO_LOGO])
        self.assertEqual({int(k): [tuple(p) for p in v] for k, v in got[3].items()}, biospatch.LOGO)
        want = {name: {size: [(at, bytes(old), bytes(new)) for at, old, new in edits] for size, edits in versions.items()}
                for name, (_, versions) in biospatch.PATCHES.items()}
        self.assertEqual({name: {int(size): [(at, bytes.fromhex(old) or b"\xFF" * (len(new) // 2), bytes.fromhex(new)) for at, old, new in edits]
                                 for size, edits in versions.items()} for name, versions in got[4].items()}, want)

    def test_every_choice(self):
        for size in (0x8000, 0x10000):
            rom = self.fake(size)
            names = [n for n, (_, versions) in biospatch.PATCHES.items() if size in versions]
            choices = [c for n in range(len(names) + 1) for c in itertools.combinations(names, n)]
            got = self.js("""const rom = %s, names = Object.keys(Bios.PATCHES);
                Bios.VERSIONS[Bios.crc32(rom)] = "test";
                return %s.map(c => { const now = Bios.apply(rom, c); return [Bios.crc32(now), Bios.version(now), names.map(n => Bios.state(now, n)), Bios.crc32(Bios.apply(now, []))]; });"""
                          % (js_hex(rom), json.dumps(choices)))
            for choice, mine in zip(choices, got):
                now = biospatch.apply(rom, choice) if choice else rom
                self.assertEqual(mine, [zlib.crc32(now), "test", [biospatch.state(now, n) for n in biospatch.PATCHES], zlib.crc32(rom)], choice)

    def test_chips(self):
        """Files of the chips in any order give the boot.rom, and the other way round."""
        r, rom = random.Random(8), self.fake(0x8000)
        whole = rom + bytes(r.randrange(256) for _ in range(0x1800))
        got = self.js("""const rom = %s, bios = Bios.biosOf(rom), said = f => { try { return Bios.crc32(Bios.open(f)); } catch (e) { return e.message; } };
            [0, 1, 2].forEach(i => Bios.PARTS[2 + i][2] = Bios.crc32(rom.slice(0x8000 + i * 0x800, 0x8800 + i * 0x800)));
            const chips = Bios.chips(rom), one = (name, n) => ({name, data: new Uint8Array(n)});
            return [chips.map(c => [c.name, Bios.crc32(c.data), c.good]), said([4, 1, 3, 0, 2].map(i => chips[i])), said([chips[1], chips[0]]), said([{name: "boot.rom", data: rom}]),
              Array.from(Bios.zip(chips)), said([chips[0]]), said(chips.slice(0, 4)), said([chips[0], chips[0]]), said([one("a.txt", 9), ...chips]), said([one("x.rom", 0x8000)])];""" % js_hex(whole))
        parts = [rom[::2], rom[1::2]] + [whole[at:at + 0x800] for at in range(0x8000, 0x9800, 0x800)]
        names = ["bios_lo.bin", "bios_hi.bin"] + [r[0] for r in bootrom.ROMS[2:]]
        self.assertEqual(got[0], [[n, zlib.crc32(p), None if i < 2 else True] for i, (n, p) in enumerate(zip(names, parts))])
        self.assertEqual(got[1:4], [zlib.crc32(d) for d in (whole, rom, whole)])
        with zipfile.ZipFile(io.BytesIO(bytes(got[4]))) as z:
            self.assertIsNone(z.testzip())
            self.assertEqual({n: z.read(n) for n in z.namelist()}, dict(zip(names, parts)))
        for text, part in zip(got[5:], ("one of several chips", "kbd_v3.0.bin is missing", "do not belong together", "a.txt is not", "not a boot.rom")):
            self.assertIn(part, text)

    def test_no_rom_inside(self):
        """Only the short places that change may come from the BIOS."""
        for size in (0x8000, 0x10000):
            for name, (_, versions) in biospatch.PATCHES.items():
                for _, old, _ in versions.get(size, []):
                    self.assertTrue(len(old) <= 8 or set(old) == {255}, name)
        for page in ("biosworkshop.html", "logoeditor.html"):
            with open(os.path.join(TOOLS, page), encoding="utf-8") as f:
                self.assertLess(max(map(len, re.findall(r"[A-Za-z0-9+/=]{100,}", f.read()))), 600, page)


class LogoEditor(unittest.TestCase):
    """logoeditor.html makes the same logos and files as logo.py."""
    COLORS = LogoTool.COLORS
    fake = LogoTool.fake

    def js(self, body):
        with open(os.path.join(TOOLS, "logoeditor.html"), encoding="utf-8") as f:
            bios = re.search(r'<script id="bios-core">(.*?)</script>', f.read(), re.S).group(1)
        self.assertEqual(bios, page_core("biosworkshop.html"))
        return run_js(self, bios + page_core("logoeditor.html"), body)

    def test_same_letters_and_colors(self):
        values = [(i & 255, i * 3 & 255, i * 11 & 255) for i in range(0, 4096, 13)]
        got = self.js("return [Logo.FONT, Logo.STANDARD, %s.map(c => Logo.word(...c))];" % json.dumps(values))
        self.assertEqual(got[:2], [logo.FONT, self.COLORS])
        self.assertEqual(got[2], [palette_word(*map(to3, c)) for c in values])

    def test_same_files(self):
        texts = ["MINDSET", "I", "a b", "Hi! 1-2", "R8+.", "WELCOME", "BBBBBBB"] + ["".join(logo.FONT)[i:i + 5] for i in range(0, len(logo.FONT), 5)]
        roms = [self.fake(size) for size in (0x8000, 0x10000)]
        got = self.js("""const roms = [%s], crc = d => Bios.crc32(Uint8Array.from(d)), text = t => crc(Array.from(t, c => c.charCodeAt(0)));
            return %s.map((t, i) => {
              const l = Logo.fromText(t, Logo.STANDARD), turns = Array.from({length: 36}, (_, n) => n);
              return [text(Logo.toJson(l)), text(Logo.toJson(Logo.fromJson(Logo.toJson(l)))), text(Logo.toObj(l)), crc(turns.flatMap(n => Logo.picture(l, n).flatMap(r => Array.from(r)))),
                turns.map(n => Logo.paletteAt(l, n)), i < 2 ? Bios.crc32(Logo.toGif(l)) : 0,
                roms.map(r => { try { const now = Logo.write(r, l); return [Bios.crc32(now), text(Logo.toJson(Logo.read(now)))]; } catch (e) { return e.message.slice(0, 40); } })];
            });""" % (", ".join(map(js_hex, roms)), json.dumps(texts)))
        for i, (word, mine) in enumerate(zip(texts, got)):
            l, picture = logo.from_text(word, self.COLORS), 0
            with tempfile.TemporaryDirectory() as d:
                if i < 2:
                    logo.save(os.path.join(d, "x.gif"), l)
                    with open(os.path.join(d, "x.gif"), "rb") as f:
                        picture = zlib.crc32(f.read())
            text = zlib.crc32(logo.to_json(l).encode())
            new = []
            for rom in roms:
                try:
                    now = logo.write(rom, l)
                    new.append([zlib.crc32(now), zlib.crc32(logo.to_json(logo.read(now)).encode())])
                except ToolError as e:
                    new.append(str(e)[:40])
            self.assertEqual(mine, [text, text, zlib.crc32(logo.to_obj(l).encode()), zlib.crc32(bytes(c for n in range(36) for row in logo.picture(l, n) for c in row)),
                                    [list(logo.palette_at(l, n)) for n in range(36)], picture, new], word)

    def test_refuses(self):
        got = self.js("""const said = f => { try { f(); return ""; } catch (e) { return e.message; } }, C = Logo.STANDARD;
            return [() => Logo.fromText("", C), () => Logo.fromText("EIGHTEEN", C), () => Logo.fromText("a?", C), () => Logo.read(new Uint8Array(0x8000)),
              ...["[]", "{", '{"colors": {}, "letters": []}', '{"colors": {}, "letters": [{"x": 200, "z": 0, "faces": []}]}'].map(t => () => Logo.fromJson(t))].map(said);""")
        self.assertTrue(all(got), got)


class Cartridge(unittest.TestCase):
    PROGRAM = bytes([0xB4, 0x09, 0xBA, 0x09, 0x01, 0xCD, 0x21, 0xCD, 0x20]) + b"hello$"

    def test_header_and_checksum(self):
        most = 0xFFFE - makecart.loader(bytes(40000), "next").labels["program"]
        with self.assertRaises(ToolError):
            makecart.build(bytes(most + 1))
        for length, size in ((len(self.PROGRAM), 0x4000), (20000, 0x8000), (most, 0x10000)):
            image = makecart.build(self.PROGRAM.ljust(length, b"\x5A"))
            self.assertEqual(len(image), size)
            self.assertEqual(struct.unpack_from("<2sHHH", image), (b"AD", 0x15, size // 4096, 0))
            self.assertEqual(sum(struct.unpack(f"<{size // 2}H", image)) & 0xFFFF, 0)
            self.assertIn(self.PROGRAM, image)
            self.assertTrue(makecart.describe(image)[1])
        self.assertEqual(makecart.build(self.PROGRAM, wait=True)[2], 0x35)
        self.assertEqual(len(makecart.build(self.PROGRAM, size=0x8000)), 0x8000)

    def test_damage_is_noticed(self):
        image = bytearray(makecart.build(self.PROGRAM))
        image[0x3000] ^= 1
        self.assertFalse(makecart.describe(bytes(image))[1])
        for bad in (b"", bytes(0x4000), makecart.build(self.PROGRAM)[:0x1001]):
            self.assertFalse(makecart.describe(bad)[1])

    def test_loader_is_whole_instructions(self):
        for on_exit in ("next", "restart", "menu"):
            for payload in (self.PROGRAM, self.PROGRAM.ljust(40000, b"\0")):
                c = makecart.loader(payload, on_exit)
                image, labels = c.build(), c.labels
                prog = disasm.Program(image[:labels["small"]], 0x80000, 0x8000,
                                      [(0x8000, labels[n]) for n in ("start", "int20", "int21")])
                prog.trace()
                self.assertEqual(set(range(0x80008, 0x80000 + labels["small"])), set(prog.owner))
                for _, n in prog.code.values():
                    if n.target is not None:
                        self.assertIn(0x80000 + n.target, prog.code)
                self.assertEqual(labels["program"] % 2, 0)

    def test_refuses(self):
        for bad in (b"", b"MZ" + bytes(100), bytes(makecart.Com.MAX + 1)):
            with self.assertRaises(ToolError):
                makecart.build(bad)
        with self.assertRaises(ToolError):
            makecart.build(bytes(20000), size=0x4000)

    def test_pack(self):
        programs = [("One", self.PROGRAM), ("Tw\u00f6", self.PROGRAM[:-1] + b"!$"), ("Three", b"\xC3")]
        image = makecart.pack(programs, "My games")
        self.assertEqual(len(image), 0x4000)
        self.assertEqual(struct.unpack_from("<2sHHH", image), (b"AD", 0x15, 4, 0))
        self.assertTrue(makecart.describe(image)[1])
        menu = image.index(makecart.MENU[:100])
        self.assertEqual(menu % 2, 0)
        at = menu + len(makecart.MENU) - 36
        self.assertEqual(struct.unpack_from("<HB", image, at), (menu, 3))
        self.assertEqual(image[at + 3:at + 36], b"My games".ljust(33, b"\0"))
        for i, (title, payload) in enumerate(programs):
            entry = at + 36 + i * 37
            off, words = struct.unpack_from("<HH", image, entry)
            self.assertEqual(off % 2, 0)
            self.assertEqual(image[off:off + words * 2][:len(payload)], payload)
            self.assertEqual(words, (len(payload) + 1) // 2)
            self.assertEqual(image[entry + 4:entry + 37].rstrip(b"\0"), title.encode("cp437"))

    def test_pack_is_exact_about_space(self):
        """The biggest size that is accepted still has room for the checksum."""
        def full(size):
            return makecart.pack([("A", bytes(30000)), ("B", b"\x90" * size)])
        most = next(n for n in range(34000, 30000, -2) if self.fits(full, n))
        image = full(most)
        self.assertEqual((len(image), makecart.word_sum(image)), (0x10000, 0))
        self.assertIn(b"\x90" * most, image)
        for wrong in ([], [("A", b"\xC3")] * 19, [("", b"\xC3")], [("x" * 33, b"\xC3")],
                      [("\u4e00", b"\xC3")], [("A", b"")], [("A", b"MZ" + bytes(90))]):
            with self.assertRaises(ToolError):
                makecart.pack(wrong)

    @staticmethod
    def fits(make, size):
        try:
            return bool(make(size))
        except ToolError:
            return False

    def test_warns_about_dos_calls(self):
        self.assertEqual(makecart.missing_calls(self.PROGRAM), [])
        opens = bytes([0xB8, 0x00, 0x3D, 0xCD, 0x21, 0xCD, 0x27])
        self.assertEqual(makecart.missing_calls(opens), ["INT 21h function 3Dh", "INT 27h"])

    def test_command_line(self):
        with tempfile.TemporaryDirectory() as d:
            com, image, again = (os.path.join(d, n) for n in ("a.com", "a.bin", "b.bin"))
            with open(com, "wb") as f:
                f.write(self.PROGRAM)

            def tool(*args):
                return subprocess.run([sys.executable, os.path.join(TOOLS, "makecart.py"), *args],
                                      capture_output=True).returncode
            self.assertEqual(tool("build", com, "-o", image), 0)
            self.assertNotEqual(tool("build", com, "-o", com), 0)
            both = os.path.join(d, "both.bin")
            self.assertEqual(tool("pack", com, "Again=" + com, "-o", both), 0)
            with open(both, "rb") as f:
                image_of_both = f.read()
            self.assertIn(b"\0A\0", image_of_both)
            self.assertIn(b"\0Again\0", image_of_both)
            self.assertNotEqual(tool("pack", com, "-o", com), 0)
            self.assertEqual(tool("info", image), 0)
            self.assertEqual(tool("split", image, "-d", d), 0)
            self.assertNotEqual(tool("split", image, "-d", d), 0)       # never overwrites
            low, high = os.path.join(d, "a_lo.bin"), os.path.join(d, "a_hi.bin")
            self.assertEqual(tool("join", low, high, "-o", again), 0)
            with open(image, "rb") as f, open(again, "rb") as g, open(low, "rb") as h:
                data = f.read()
                self.assertEqual(g.read(), data)
                self.assertEqual(h.read(), data[0::2])


class CartridgePage(unittest.TestCase):
    """cartbuilder.html has its own copy of the builder; it must match makecart.py."""
    PROGRAMS = {"hwtest": hwtest.PROGRAM, "test": testdisk.MENU, "catch": testdisk.CATCH, "settings": nvram.PROGRAM,
                "card": makeimage.screen_com(2, [0] * 16, bytes(32000)), "ret": b"\xC3"}

    @classmethod
    def setUpClass(cls):
        cls.core = page_core("cartbuilder.html")

    def js(self, body):
        hexed = json.dumps({k: v.hex() for k, v in self.PROGRAMS.items()})
        return run_js(self, self.core, """const P = {}, all = %s, hex = b => Array.from(b, v => v.toString(16).padStart(2, "0")).join("");
            for (const k in all) P[k] = Uint8Array.from({length: all[k].length / 2}, (_, i) => parseInt(all[k].substr(i * 2, 2), 16));
            const fails = f => { try { f(); return ""; } catch (e) { return e.message; } };""" % hexed + body)

    def test_same_cartridges(self):
        got = self.js("""const M = Mindset, list = ["catch", "ret", "hwtest"].map((k, i) => ({title: ["Star Catcher", "Tw\u00f6 \u00b7", "x".repeat(32)][i], data: P[k]}));
            return [...["catch", "card", "ret"].flatMap(k => ["next", "restart"].map(onExit => M.build(P[k], {onExit}))),
                    M.build(P.catch, {wait: true, size: 0x10000}), M.pack(list, {heading: "My games"}), M.pack(list.slice(0, 1)),
                    M.pack([list[2], {title: "Card", data: P.card}], {wait: true, size: 0x10000}),
                    M.half(M.build(P.catch), 1)].map(hex);""")
        P, names = self.PROGRAMS, ("Star Catcher", "Tw\u00f6 \u00b7", "x" * 32)
        three = list(zip(names, (P["catch"], P["ret"], P["hwtest"])))
        want = [makecart.build(P[k], e) for k in ("catch", "card", "ret") for e in ("next", "restart")] + [
            makecart.build(P["catch"], wait=True, size=0x10000), makecart.pack(three, "My games"), makecart.pack(three[:1]),
            makecart.pack([three[2], ("Card", P["card"])], wait=True, size=0x10000), makecart.build(P["catch"])[1::2]]
        self.assertEqual(len(got), len(want))
        for i, (a, b) in enumerate(zip(got, want)):
            self.assertEqual(bytes.fromhex(a), b, i)

    def test_same_limits_and_messages(self):
        got = self.js("""const M = Mindset, big = n => new Uint8Array(n).fill(0x90), one = (data, title = "A") => ({title, data});
            const text = "MZ" + "x".repeat(90), exe = Uint8Array.from(text, c => c.charCodeAt(0));
            const most = f => { let a = 0, b = 70000; while (b - a > 1) { const m = a + b >> 1; if (fails(() => f(m))) b = m; else a = m; } return a; };
            return [most(n => M.build(big(n))), most(n => M.build(big(n), {onExit: "restart"})), most(n => M.pack([one(big(30000)), one(big(n))])),
                    [() => M.build(exe), () => M.build(big(0)), () => M.build(big(65000)), () => M.build(big(20000), {size: 0x4000}), () => M.pack([]),
                     () => M.pack(Array(19).fill(one(P.ret))), () => M.pack([one(exe)]), () => M.pack([one(big(65100))]),
                     () => M.pack([one(big(40000)), one(big(40000))])].map(fails),
                    ["", "x".repeat(33), "\u4e00", "a\\n"].map(t => !!fails(() => M.pack([one(P.ret, t)])))];""")

        def message(make):
            with self.assertRaises(ToolError) as caught:
                make()
            return str(caught.exception)

        def most(make):
            low, high = 0, 70000
            while high - low > 1:
                middle = (low + high) // 2
                low, high = (middle, high) if Cartridge.fits(make, middle) else (low, middle)
            return low
        big, exe, ret = (lambda n: b"\x90" * n), b"MZ" + b"x" * 90, self.PROGRAMS["ret"]
        self.assertEqual(got[:3], [most(lambda n: makecart.build(big(n))), most(lambda n: makecart.build(big(n), "restart")),
                                   most(lambda n: makecart.pack([("A", big(30000)), ("A", big(n))]))])
        self.assertEqual(got[3], [message(f) for f in (
            lambda: makecart.build(exe), lambda: makecart.build(b""), lambda: makecart.build(big(65000)),
            lambda: makecart.build(big(20000), size=0x4000), lambda: makecart.pack([]), lambda: makecart.pack([("A", ret)] * 19),
            lambda: makecart.pack([("A", exe)]), lambda: makecart.pack([("A", big(65100))]),
            lambda: makecart.pack([("A", big(40000)), ("A", big(40000))]))])
        self.assertEqual(got[4], [True] * 4)

    def test_same_check(self):
        got = self.js("""const M = Mindset, good = M.build(P.catch), bad = good.slice(), ram = good.slice(), odd = good.slice();
            bad[3000] ^= 1; ram[2] = 2; odd[4] = 60;
            return [good, bad, ram, odd, good.slice(0, 5000), P.catch, new Uint8Array(0)].map(M.describe);""")
        good = makecart.build(self.PROGRAMS["catch"])

        def change(at, value):
            return good[:at] + bytes([value]) + good[at + 1:]
        for page, image in zip(got, (good, change(3000, good[3000] ^ 1), change(2, 2), change(4, 60), good[:5000], self.PROGRAMS["catch"], b"")):
            self.assertEqual(page, list(makecart.describe(image)))

    def test_warnings(self):
        got = self.js("return Object.fromEntries(Object.keys(P).map(k => [k, Mindset.missingCalls(P[k])]));")
        for name, calls in got.items():
            want = [c for c in makecart.missing_calls(self.PROGRAMS[name]) if "21h" in c]
            self.assertEqual(calls, want, name)


class Disks(unittest.TestCase):
    IMG = makedisk.create([("a.com", b"A" * 3000, 0), ("b.txt", b"hello", 0)])

    def imd(self, change):
        """An .IMD file whose tracks were altered by change(tracks)."""
        out = [[5, c, h, list(range(1, 10)), [bytes([c + h]) * 512] * 9, [1] * 9] for c in range(40) for h in (0, 1)]
        change(out)
        blob = imd.header("test") + b"\x1A"
        for mode, c, h, ids, data, kinds in out:
            blob += bytes((mode, c, h, len(ids), 2)) + bytes(ids)
            blob += b"".join(bytes([k]) + (d if k else b"") for k, d in zip(kinds, data))
        return blob

    def test_imd_round_trip(self):
        for size in imd.FORMATS:
            img = bytearray(os.urandom(size))
            img[1024:1536] = b"\x07" * 512
            blob = imd.encode(img, imd.header("x"))
            self.assertLess(len(blob), size + 20 * size // 512)
            self.assertEqual(imd.decode(blob), (bytes(img), []))
        with self.assertRaises(ToolError):
            imd.encode(bytes(1000), b"")

    def test_unusual_disks(self):
        def odd(tracks):
            tracks[0][3] = tracks[0][3][::-1]                  # order on the track must not matter
            tracks[0][4] = [bytes([n]) * 512 for n in tracks[0][3]]
            tracks[3][5][4] = 0                                # an unreadable sector
            tracks[5][3][8] = 131                              # protection
            tracks.append([5, 40, 0, [144], [bytes(512)], [1]])
            del tracks[79]
        img, notes = imd.decode(self.imd(odd))
        self.assertEqual(len(img), 368640)
        self.assertEqual([img[i * 512] for i in range(9)], list(range(1, 10)))
        self.assertEqual(img[(3 * 9 + 4) * 512], imd.FILL)
        text = "\n".join(notes)
        for part in ("cylinder 1 side 1: sector(s) 5", "cylinder 2 side 1: 1 extra", "cylinder 2 side 1: 1 sector(s) missing",
                     "cylinder 40 side 0", "1 track(s) were not recorded, from cylinder 39"):
            self.assertIn(part, text)
        self.assertEqual(imd.decode(self.imd(lambda t: None))[1], [])
        good = self.imd(lambda t: None)
        for bad in (b"IMD 1.18", good[:-5], good.replace(b"\x1A\x05", b"\x1A\x05\x00\x00\x09\x09", 1)):
            with self.assertRaises(ToolError):
                imd.decode(bad)

    def test_change_files(self):
        disk = makedisk.Disk(self.IMG)
        free = len(disk.free())
        with self.assertRaises(ToolError):
            disk.add("A.COM", b"new", 0)
        disk.add("A.COM", b"new", 0, replace=True)
        disk.add("c", os.urandom(1024), 0)
        self.assertEqual(len(disk.free()), free + 3 - 1 - 1)
        before = disk.image()
        for call in (lambda: disk.add("big", bytes(400000), 0), lambda: disk.delete("NO.COM"),
                     lambda: disk.add("b.txt", bytes(400000), 0, replace=True), lambda: disk.add("d", b"", 0, "GAMES")):
            self.assertRaises(ToolError, call)
        self.assertEqual(disk.image(), before)
        disk.delete("c")
        disk.delete("a.com")
        self.assertEqual([e[0] for e in makedisk.read(disk.image())], ["B.TXT"])
        self.assertEqual(len(disk.free()), free + 3)

    def test_folders(self):
        disk = makedisk.Disk(self.IMG)
        folder = disk.free()[0]                                # make one by hand
        disk.link([folder])
        disk.img[disk.where(folder):disk.where(folder) + disk.per] = bytes(disk.per)
        disk.img[disk.root_at + 64:disk.root_at + 96] = b"GAMES      \x10".ljust(26, b"\0") + struct.pack("<HI", folder, 0)
        want = {f"GAMES/F{i}": bytes([i]) * i for i in range(70)}   # more than one cluster of names
        for path, data in want.items():
            disk.add(path.split("/")[1], data, 0, "games")
        self.assertEqual({p: d for p, _, is_dir, d in makedisk.read(disk.image()) if "/" in p}, want)
        disk.delete("games/f3")
        self.assertRaises(ToolError, disk.delete, "GAMES")
        self.assertEqual(len(list(makedisk.read(disk.image()))), 2 + 1 + 69)

    def test_commands(self):
        def go(*args, ok=True):
            r = subprocess.run([sys.executable, os.path.join(TOOLS, "makedisk.py"), *args], cwd=d,
                               capture_output=True, text=True)
            self.assertEqual(r.returncode == 0, ok, r.stderr)
            self.assertNotIn("Traceback", r.stderr)
            return r.stdout
        with tempfile.TemporaryDirectory() as d:
            for name, data in (("a.img", self.IMG), ("new.com", b"xyz")):
                with open(os.path.join(d, name), "wb") as f:
                    f.write(data)
            go("convert", "a.img", "b.imd")
            go("convert", "a.img", "b.imd", ok=False)
            go("convert", "a.img", "a.img", "--force", ok=False)
            go("add", "b.imd", "new.com", ok=False)            # must say where the result goes
            go("add", "b.imd", "new.com", "--in-place")
            go("convert", "b.imd", "c.img")
            self.assertIn("NEW.COM", go("list", "c.img"))
            go("extract", "c.img", "-d", "out")
            with open(os.path.join(d, "out", "NEW.COM"), "rb") as f:
                self.assertEqual(f.read(), b"xyz")
            go("extract", "c.img", "-d", "out", ok=False)
            self.assertIn("nothing unusual", go("check", "b.imd"))
            self.assertEqual(sorted(os.listdir(d)), ["a.img", "b.imd", "c.img", "new.com", "out"])


class DiskBuilder(unittest.TestCase):
    """diskbuilder.html has its own copy of makedisk.py and imd.py; the disks must be the same."""
    @classmethod
    def setUpClass(cls):
        cls.core = page_core("diskbuilder.html") + """
            const M = Mindset, B = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
            const raw = s => { const n = s.length / 4 * 3 - (s.endsWith("==") ? 2 : s.endsWith("=") ? 1 : 0), out = new Uint8Array(n);
                for (let i = 0, k = 0; k < n; i += 4) { const v = [0, 1, 2, 3].reduce((a, j) => a * 64 + Math.max(0, B.indexOf(s[i + j])), 0);
                    for (const b of [v >> 16, v >> 8 & 255, v & 255]) if (k < n) out[k++] = b; } return out; };
            const sum = d => { let a = 1, b = 0; for (const x of d) { a = (a + x) % 65521; b = (b + a) % 65521; } return b * 65536 + a; };
            const fail = f => { try { f(); return ""; } catch (e) { return e.message; } };"""

    def js(self, body, **data):
        packed = {k: binascii.b2a_base64(v, newline=False).decode() for k, v in data.items()}
        return run_js(self, self.core + "const D = %s; for (const k in D) D[k] = raw(D[k]);" % json.dumps(packed), body)

    def with_folder(self, img):
        """The same disk with a folder GAMES in it."""
        disk = makedisk.Disk(img)
        cluster, slot = disk.free()[0], next(s for s in disk.slots(0) if disk.img[s] in (0, 0xE5))
        disk.link([cluster])
        disk.img[slot:slot + 32] = b"GAMES   " + b"   " + struct.pack("<B10xHHHI", 16, 0, 33, cluster, 0)
        at = disk.where(cluster)
        disk.img[at:at + disk.per] = (b".".ljust(11) + b"\x10").ljust(32, b"\0") + bytes(disk.per - 32)
        disk.save_fat()
        return disk.image()

    def test_same_changes(self):
        """The same work on the same disks leaves the same bytes."""
        rnd = random.Random(5)
        files = [(f"F{i}.DAT", bytes(rnd.randrange(256) for _ in range(rnd.choice((0, 1, 1023, 1024, 1025, 6000)))), 1.7e9 + i * 1e6) for i in range(30)]
        old = bytearray(makedisk.create(files[:3]))
        old[11:30] = bytes(19)                                   # found by the first byte of the FAT
        for start in (makedisk.blank(), self.with_folder(makedisk.create(files[:4])), bytes(old)):
            disk, steps, sums = makedisk.Disk(start), [], []
            to = "GAMES" if disk.find(0, "GAMES") else ""
            for i in range(60):
                name, data, when = rnd.choice(files)
                where = rnd.choice(("", to))
                there = disk.find(disk.folder(where), name)
                if there and rnd.random() < .5:
                    disk.delete(f"{where}/{name}")
                    steps.append((where, name, None, 0))
                else:
                    disk.add(name, data, when, where, True)
                    steps.append((where, name, files.index((name, data, when)), when * 1000))
                if i % 10 == 9:
                    sums.append(zlib.adler32(disk.image()))
            got = self.js("""const d = new M.Disk(D.start); return %s.map(([where, name, n, when], i) => {
                const folder = where ? d.find(0, where).cluster : 0;
                if (n === null) d.remove(d.find(folder, name)); else d.add(name, D["f" + n], new Date(when), folder);
                return i %% 10 === 9 ? sum(d.image()) : 0; }).filter(x => x);""" % json.dumps(steps), start=start, **{f"f{i}": f[1] for i, f in enumerate(files)})
            self.assertEqual(got, sums)

    def test_same_lists_and_formats(self):
        img = self.with_folder(makedisk.create([("a.com", bytes(3000), 1e9), ("b", b"hello", 1e9)]))
        early = bytearray(imd.FILL for _ in range(368640))      # 8 sectors in use on tracks of 9
        fat = b"\xFF\xFF\xFF" + bytes(509)
        early[512:2048 + 3584] = fat + fat + bytes(1024 + 3584 - 512)
        early[1536:1547] = b"X       TXT"
        early = bytes(early)
        head = imd.header("x")
        got = self.js("""const d = new M.Disk(D.img), e = new M.Disk(D.early);
            e.add("NEW.TXT", D.img.slice(0, 5000), new Date(1e12));
            const files = d.walk().filter(x => !x.dir);
            return [sum(M.blank()), d.walk().map(x => [x.name, x.size, x.dir, x.date, x.clock]), files.map(x => sum(d.read(x))), d.free().length,
                    sum(M.encode(D.img, D.head)), M.open(D.imd).notes, sum(M.open(D.imd).img), sum(M.open(D.imd).header), sum(e.image()),
                    Array.from(M.imdHeader("x", new Date(2024, 1, 3, 4, 5, 6))).map(c => String.fromCharCode(c)).join("")];""",
                      img=img, early=early, head=head, imd=imd.encode(img, head))
        disk, other = makedisk.Disk(img), makedisk.Disk(early)
        other.add("NEW.TXT", img[:5000], 1e9)
        walked = list(disk.walk())
        self.assertEqual(got, [zlib.adler32(makedisk.blank()), [[p, s, f, w[0], w[1]] for p, s, f, _, w in walked],
                               [zlib.adler32(d) for _, _, f, d, _ in walked if not f], len(disk.free()), zlib.adler32(imd.encode(img, head)),
                               [], zlib.adler32(img), zlib.adler32(head), zlib.adler32(other.image()),
                               imd.header("x", (2024, 2, 3, 4, 5, 6, 0, 0, 0)).decode()])

    def test_unusual_disks(self):
        def protect(tracks):
            tracks[3][5][4], tracks[5][3][8], tracks[9][5][0] = 0, 131, 5
            del tracks[40:42]
        blob = Disks.imd(self, protect)
        img, notes = imd.decode(blob)
        got = self.js("""const o = M.open(D.imd); return [sum(o.img), o.notes, fail(() => M.open(D.imd.slice(0, 5000))),
            fail(() => new M.Disk(new Uint8Array(368640))), fail(() => new M.Disk(new Uint8Array(100)))];""", imd=blob)
        self.assertEqual(got[:2], [zlib.adler32(img), notes])
        self.assertTrue(notes and all(got[2:]), got)

    def test_names_and_limits(self):
        got = self.js("""const d = new M.Disk(M.blank()), now = new Date();
            d.add("a.com", new Uint8Array(10), now); d.add("b.com", new Uint8Array(20), now);
            d.rename(d.find(0, "A.COM"), "c.com");
            const names = d.entries().map(e => e.name), big = new Uint8Array(365000), full = sum(d.image());
            const bad = [() => d.add("big.bin", big, now), () => d.add("longername1.com", big, now), () => d.rename(d.find(0, "C.COM"), "b.com"), () => d.add("", big, now)].map(fail);
            const same = full === sum(d.image());
            for (let i = 0; i < 110; i++) d.add("X" + i, new Uint8Array(1), now);
            return [names, bad, same, fail(() => d.add("Y", new Uint8Array(1), now)),
                    [["My Holiday Photo.jpeg", []], ["game.com", ["GAME.COM"]], ["my game.com", ["MYGAME.COM"]], [".profile", []], ["\u00e4 b", []], ["a.b.c", []], ["...", []]].map(([n, t]) => M.shorten(n, t)),
                    Array.from(M.zip([{name: "A/B.TXT", data: D.x, clock: 0, date: 33}, {name: "C", data: new Uint8Array(0), clock: 0, date: 0}]))];""", x=b"hello" * 100)
        self.assertEqual(got[0], ["C.COM", "B.COM"])
        self.assertTrue(all(got[1]) and got[2] and got[3], got[:4])
        self.assertEqual(got[4], ["MYHOLIDA.JPE", "GAME.COM", "MYGAME~1.COM", "PROFILE", "_B", "AB.C", "FILE"])
        with zipfile.ZipFile(io.BytesIO(bytes(got[5]))) as z:
            self.assertIsNone(z.testzip())
            self.assertEqual({n: z.read(n) for n in z.namelist()}, {"A/B.TXT": b"hello" * 100, "C": b""})


class DiskCheck(unittest.TestCase):
    FILES = [("a.com", bytes(range(250)) * 20, 0), ("b.txt", b"hello", 0), ("c.dat", b"C" * 3000, 0)]
    IMG = makedisk.create(FILES)

    def go(self, *args, **files):
        """(exit code, output) of diskcheck.py; files are written first."""
        with tempfile.TemporaryDirectory() as d:
            for name, data in files.items():
                with open(os.path.join(d, name), "wb") as f:
                    f.write(data)
            r = subprocess.run([sys.executable, os.path.join(TOOLS, "diskcheck.py"), *args], cwd=d,
                               capture_output=True, text=True)
            self.assertNotIn("Traceback", r.stderr)
            self.saved = {}
            for folder, _, names in os.walk(os.path.join(d, "out")):
                for name in names:
                    with open(os.path.join(folder, name), "rb") as f:
                        self.saved[os.path.relpath(os.path.join(folder, name), os.path.join(d, "out"))
                                   .replace(os.sep, "/")] = f.read()
            for name, data in files.items():        # the images themselves never change
                with open(os.path.join(d, name), "rb") as f:
                    self.assertEqual(f.read(), data)
            return r.returncode, r.stdout + r.stderr

    def fat(self, change):
        disk = makedisk.Disk(self.IMG)
        change(disk, disk.chain(disk.find(0, "A.COM")[4], ""))
        disk.save_fat()
        return disk.image()

    def test_healthy(self):
        blob = imd.encode(self.IMG, imd.header("x"))
        code, text = self.go("check", "a", "b", a=self.IMG, b=blob)
        self.assertEqual((code, text.count("No problems found"), text.count("3 files")), (0, 2, 2))
        self.assertEqual(self.go("compare", "a", "b", a=self.IMG, b=blob)[0], 0)

    def test_file_system(self):
        fat_set = makedisk.fat_set
        for want, change in (
                ("3072 bytes in 1 piece belong to no file", lambda d, a: d.link(d.free()[:3])),
                ("A.COM: its chain of clusters runs in a circle", lambda d, a: fat_set(d.fat, a[1], a[0])),
                ("A.COM: its chain of clusters is cut off", lambda d, a: fat_set(d.fat, a[1], 0)),
                ("leads to a place that does not exist", lambda d, a: fat_set(d.fat, a[1], 0x900)),
                ("A.COM: 5000 bytes long, but only 2048", lambda d, a: fat_set(d.fat, a[1], 0xFFF)),
                ("C.DAT shares space with A.COM", lambda d, a: fat_set(d.fat, a[-1], d.find(0, "C.DAT")[4]))):
            code, text = self.go("check", "a", a=self.fat(change))
            self.assertEqual(code, 1)
            self.assertIn(want, text)

    def test_second_file_table(self):
        img = bytearray(self.IMG)
        img[512 + 3] ^= 0x55
        self.assertIn("using the second", self.go("check", "a", a=bytes(img))[1])
        img[:1536] = bytes(1536)
        self.go("recover", "a", "-d", "out", a=bytes(img))
        self.assertEqual(self.saved, {"files/" + n.upper(): d for n, d, _ in self.FILES})

    def test_bad_sectors(self):
        disk = makedisk.Disk(self.IMG)
        at = disk.where(disk.find(0, "C.DAT")[4])
        img = bytearray(self.IMG)
        img[at:at + 512] = img[-512:] = b"-=[BAD SECTOR]=-" * 32
        blob = imd.encode(bytes(img), imd.header("x"))
        for name, data in (("img", bytes(img)), ("imd", blob)):
            code, text = self.go("check", "a", a=data)
            self.assertEqual(code, 1)
            for part in ("2 sectors could not be read", "cylinder 39 side 1: sector 9", "C.DAT: 1 sector", "free space: 1"):
                self.assertIn(part, text)
        code, text = self.go("compare", "a", "b", a=self.IMG, b=blob)
        self.assertEqual(code, 1)
        self.assertIn("718 sectors are the same", text)
        self.assertIn("2 sectors good only in a:", text)
        # an .IMD can say so itself: 0 = no data, 5 = data with a wrong checksum
        blob = bytearray(imd.encode(bytes(range(256)) * 1440, imd.header("x")))
        blob[blob.index(b"\x1A") + 1 + 5 + 9] = 5
        self.assertIn("1 sector read with errors:\n    cylinder 0 side 0: sector 1", self.go("check", "a", a=bytes(blob))[1])

    def test_sizes(self):
        code, text = self.go("check", "a", a=self.IMG[:200000])
        self.assertIn("330 sectors missing because the file ends too early", text)
        self.assertIn("cylinder 22 side 0 to cylinder 39 side 1: all sectors", text)
        self.assertEqual(self.go("check", "a", a=self.IMG + bytes(1024))[0], 0)
        self.assertIn("SuperCard", self.go("check", "a", a=b"SCP" + bytes(999))[1])
        for junk in (b"", b"IMD ", bytes(1000), bytes(368640)):
            self.go("check", "a", a=junk)
        self.assertEqual(self.go("check", "nothere")[0], 1)

    def test_recover(self):
        disk = makedisk.Disk(self.IMG)
        disk.delete("a.com")
        disk.link(disk.free()[-2:])
        disk.save_fat()
        code, text = self.go("recover", "a", "-d", "out", a=disk.image())
        self.assertEqual(code, 0)
        self.assertEqual(self.saved, {"files/B.TXT": b"hello", "files/C.DAT": b"C" * 3000,
                                      "deleted/_.COM": self.FILES[0][1], "lost/LOST001.BIN": bytes([imd.FILL]) * 2048})
        self.go("recover", "a", a=disk.image())
        self.assertEqual(self.saved, {})
        disk.add("new", b"x", 0)                    # takes the first free cluster
        self.assertNotIn("deleted/", self.go("recover", "a", a=disk.image())[1])

    def merged(self, *copies, ok=True):
        """Merge copies given as lists of tracks or bytes; returns (the result's tracks, output)."""
        with tempfile.TemporaryDirectory() as d:
            names = []
            for i, c in enumerate(copies):
                names.append(f"c{i}")
                with open(os.path.join(d, names[-1]), "wb") as f:
                    f.write(c if isinstance(c, bytes) else imd.header("x") + b"\x1A" + b"".join(map(imd.pack, c)))
            r = subprocess.run([sys.executable, os.path.join(TOOLS, "diskcheck.py"), "merge", *names, "-o", "out.imd"],
                               cwd=d, capture_output=True, text=True)
            self.assertNotIn("Traceback", r.stderr)
            self.assertEqual(r.returncode == 0, ok, r.stderr)
            self.assertEqual(os.path.exists(os.path.join(d, "out.imd")), ok)
            if not ok:
                return None, r.stdout + r.stderr
            with open(os.path.join(d, "out.imd"), "rb") as f:
                return list(imd.records(f.read())), r.stdout

    def test_merge(self):
        good = list(imd.records(imd.encode(self.IMG, b"IMD ")))
        good[4] = good[4]._replace(sectors=[good[4].sectors[i] for i in (0, 5, 1, 6, 2, 7, 3, 8, 4)])   # interleaved
        good.append(imd.Track(5, 40, 0, 512, [imd.Sector(144, 9, 1, 3, os.urandom(512))]))          # protection
        self.assertEqual(list(imd.records(b"IMD \x1A" + b"".join(map(imd.pack, good)))), good)

        def hurt(kinds, gone=(), without=()):
            """kinds: {(track, position): new kind}; gone: sectors that left no trace; without: missing tracks"""
            out = []
            for t, track in enumerate(good):
                if t not in without:
                    out.append(track._replace(sectors=[
                        s if (t, i) not in kinds else s._replace(kind=kinds[t, i], data=bytes(511) + b"x" if kinds[t, i] else None)
                        for i, s in enumerate(track.sectors) if (t, i) not in gone]))
            return out
        one = hurt({(3, 2): 0, (4, 1): 5, (9, 0): 0}, gone={(4, 6)}, without={7, 80})
        two = hurt({(4, 3): 0, (9, 0): 5, (80, 0): 1 - 1}, without={12})
        three = hurt({(5, 5): 0})
        got, text = self.merged(one, two)
        want = hurt({(9, 0): 5, (80, 0): 0})
        self.assertEqual(got, want)                         # still bad in both, with the data there is
        self.assertIn("2 sectors still missing", text)
        got, text = self.merged(one, two, three)
        self.assertEqual(got, good)
        self.assertIn("with every sector", text)
        # raw images with Greaseweazle's mark
        a, b = bytearray(self.IMG), bytearray(self.IMG)
        a[5120:5632] = b[9216:9728] = b"-=[BAD SECTOR]=-" * 32
        got, _ = self.merged(bytes(a), bytes(b))
        self.assertEqual(imd.decode(b"IMD \x1A" + b"".join(map(imd.pack, got)))[0], self.IMG)
        # different disks
        b = self.IMG[:9216] + b"?" + self.IMG[9217:]
        self.assertIn("nothing was written", self.merged(self.IMG, b, ok=False)[1])
        self.assertIn("filler", self.merged(self.IMG, self.IMG[:7168] + b"\xF6" * 512 + self.IMG[7680:], ok=False)[1])
        self.assertIn("in common", self.merged(good[:4], good[4:], ok=False)[1])

    def test_never_crashes(self):
        rng = random.Random(1)
        blob = imd.encode(self.IMG, imd.header("x"))
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "a")
            for i in range(120):
                bad = bytearray(rng.choice((self.IMG, blob)))
                for _ in range(rng.choice((1, 20, 200))):
                    bad[rng.randrange(rng.choice((60, 6000)))] = rng.randrange(256)
                with open(path, "wb") as f:
                    f.write(bad)
                with contextlib.redirect_stdout(io.StringIO()):
                    for call in (lambda: diskcheck.check(path), lambda: diskcheck.recover(path, None)):
                        try:
                            call()
                        except ToolError:
                            pass


class Levels(unittest.TestCase):
    """leveleditor.html has its own copy of the level code; it must match makelevel.py."""
    @classmethod
    def setUpClass(cls):
        cls.core = page_core("leveleditor.html")
        with open(os.path.join(TOOLS, "examples", "level.json"), encoding="utf-8") as f:
            cls.text = f.read()
        cls.level = makelevel.load(cls.text)

    def test_same_files(self):
        small = json.dumps(dict(tile=8, width=3, height=2, palette=list(range(0, 1600, 100)), types=[0, 255],
                                tiles=[os.urandom(32).hex() for _ in range(2)], map=["000100", "010001"]))
        got = run_js(self, self.core, """return [Mindset.SAMPLE, %s].map(t => { const v = Mindset.parse(t);
            return [Array.from(Mindset.toCom(v)), Mindset.toAsm(v, "a_b"), Mindset.toHeader(v, "a_b"), Mindset.toJson(v)]; });"""
                     % json.dumps(small))
        self.assertEqual(got[0][3], self.text)                 # the sample is the example file
        for level, (com, asm, header, project) in zip((self.level, makelevel.load(small)), got):
            self.assertEqual(bytes(com), makelevel.level_com(level))
            self.assertEqual(asm, makelevel.level_asm(level, "a_b"))
            self.assertEqual(header, makelevel.level_header(level, "a_b"))
            self.assertEqual(vars(makelevel.load(project)), vars(level))

    SCROLL = """const v = Mindset.parse(Mindset.SAMPLE), project = %s, sprite = Mindset.parseSprite(project, v.palette);"""

    def scroll(self, body):
        with open(os.path.join(TOOLS, "examples", "swarm.json"), encoding="utf-8") as f:
            return run_js(self, self.core, self.SCROLL % json.dumps(f.read()) + body)

    @unittest.skipUnless(ASSEMBLER, "needs yasm or nasm")
    def test_scrolling_for_basic(self):
        """The machine program in the page is the assembled source, and both files fit together."""
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "x")
            subprocess.run([ASSEMBLER, "-f", "bin", os.path.join(TOOLS, "examples", "basicscroll.asm"), "-o", out], check=True)
            with open(out, "rb") as f:
                code = f.read()
        got = self.scroll("""const cut = {...v, height: 8, map: v.map.slice(0, 8 * v.width)};
            return [[v, sprite, 5, 128, 24], [v, null, 1, 160, 40], [cut, sprite, 32, 128, 72], [v, sprite, 1, 16, 0]].map(([l, s, ...n]) => {
              const {file, words} = Mindset.toScroller(l, s, ...n);
              return [Array.from(file), words, Mindset.toScrollProgram(l, "hills", s, ...n), n, l.height, s ? s.frames.length : 1, !!s]; });""")
        for data, words, text, (count, lines, first), height, frames, sprite in got:
            data = bytes(data)
            size = struct.unpack_from("<BHHH", data)[3]
            self.assertEqual((data[:5], size), (b"\xfd\0\0\0\0", len(data) - 7))
            self.assertNotIn(26, divmod(size, 256))                 # BLOAD would hang
            body = data[7:]
            self.assertEqual((body[:4], body[80:len(code)]), (code[:4], code[80:]))
            head = struct.unpack_from("<22H", body, 4)
            self.assertEqual((head[0], head[6], head[7], head[9], head[10]), (count, lines, first, self.level.width, height))
            slots, blocks, under, ribbon, spare = head[17:]
            self.assertTrue(len(code) <= slots < blocks < under <= ribbon)
            self.assertLessEqual(ribbon + lines * 160 + spare, words * 2)
            self.assertLessEqual(words * 2, 40000)
            self.assertIn(f"DIM S({words - 1}),T(5,N)", text)
            self.assertIn(f"N={count}\r\n", text)
            self.assertEqual("T(4,0)=4*DY" in text, height * 16 > lines)   # up and down only if there is more to see
            self.assertEqual("T(1,1)=" in text, sprite)
            self.assertEqual(basic.to_program(text.encode())[1], [])

    def test_scrolling_limits(self):
        got = self.scroll("""const said = f => { try { f(); return ""; } catch (e) { return e.message; } }, p = JSON.parse(project);
            const far = {...v, palette: v.palette.map((c, i) => i === 5 ? p.words[7] : c)};
            const again = Mindset.parseSprite(project, far.palette).frames[0], want = p.frames[0];
            return [said(() => Mindset.toScroller(v, sprite, 0, 128, 0)), said(() => Mindset.toScroller(v, sprite, 33, 128, 0)),
              said(() => Mindset.toScroller(v, sprite, 1, 161, 0)), said(() => Mindset.toScroller(v, sprite, 1, 128, 73)),
              said(() => Mindset.toScroller(v, {...sprite, frames: Array(200).fill(sprite.frames[0])}, 32, 160, 0)),
              said(() => Mindset.parseSprite("{", v.palette)), said(() => Mindset.parseSprite(JSON.stringify({...p, mode: 1}), v.palette)),
              [...again].every((c, i) => (c === 0) === (want[i] === "0")), [...want].every((c, i) => c !== "7" || again[i] === 5)];""")
        self.assertTrue(all(got[:7]), got)
        self.assertIn("40000", got[4])
        self.assertEqual(got[7:], [True, True])                    # clear stays clear, and the same color is found

    @unittest.skipUnless(shutil.which("yasm") or shutil.which("nasm"), "needs yasm or nasm")
    def test_viewer_is_current(self):
        with tempfile.TemporaryDirectory() as d:
            shutil.copy(os.path.join(TOOLS, "examples", "levelview.asm"), d)
            with open(os.path.join(d, "level.asm"), "w", encoding="ascii") as f:
                f.write(makelevel.level_asm(self.level))
            subprocess.run([shutil.which("yasm") or shutil.which("nasm"), "-f", "bin", "levelview.asm", "-o", "v.com"],
                           cwd=d, check=True)
            with open(os.path.join(d, "v.com"), "rb") as f:
                self.assertEqual(f.read(), makelevel.level_com(self.level))

    def test_picture_becomes_the_same_level(self):
        rows, colors = makelevel.picture(self.level), [word_rgb(w) for w in self.level.palette]
        self.assertEqual((len(rows[0]), len(rows)), (960, 224))
        got = run_js(self, self.core, """const v = Mindset.parse(Mindset.SAMPLE), w = 960, h = 224, data = [];
            const at = (l, x, y) => Mindset.rgb(l.palette[l.tiles[l.map[(y >> 4) * l.width + (x >> 4)]][(y & 15) * 16 + (x & 15)]]);
            for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) data.push(...at(v, x, y), 255);
            const l = Mindset.levelFromPicture(data, w, h, 16);
            let wrong = 0;
            for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) if (String(at(l, x, y)) !== String(at(v, x, y))) wrong++;
            const row = Array.from({length: w}, (_, x) => at(v, x, 200));
            return [wrong, l.tiles.length, l.width, l.height, Mindset.addPicture(v, data, w, h), row];""")
        self.assertEqual(got[:5], [0, 11, 60, 14, 0])
        self.assertEqual([tuple(c) for c in got[5]], [colors[i] for i in rows[200]])

    def test_changes(self):
        got = run_js(self, self.core, """const M = Mindset, v = M.create(8, 4, 3), out = [];
            const fails = f => { try { f(); return false; } catch (e) { return true; } };
            v.map.set([1, 1, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0]);
            v.tiles.push(M.blank(8), M.blank(8)); v.types.push(5, 6);
            const big = M.resize(v, 5, 4), cells = v.map.slice();
            M.flood(cells, 4, 0, 2);
            const t = M.blank(8); t[1] = 7;
            out.push(Array.from(big.map), Array.from(cells), M.turn(t, 8).indexOf(7), M.flipX(t, 8).indexOf(7), M.flipY(t, 8).indexOf(7));
            v.map[3] = 2;
            M.removeTile(v, 1);
            out.push(Array.from(v.map), v.types);
            out.push([() => M.resize(v, 257, 1), () => M.resize(v, 1.5, 1), () => M.parse("{}"), () => M.create(9, 1, 1),
                      () => M.toCom(M.create(8, 256, 256)), () => M.parse(M.SAMPLE.replace('"width":60', '"width":61'))].map(fails));
            return out;""")
        self.assertEqual(got[0], [1, 1, 0, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0])
        self.assertEqual(got[1], [2, 2, 0, 0, 0, 2, 0, 0, 1, 0, 0, 0])
        self.assertEqual(got[2:5], [15, 6, 57])
        self.assertEqual(got[5:7], [[0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0], [0, 6]])
        self.assertEqual(got[7], [True] * 6)

    def test_bad_levels(self):
        good = json.loads(self.text)
        for change in ({"tile": 9}, {"width": 0}, {"palette": [0]}, {"types": []}, {"tiles": ["00"]}, {"map": ["ff" * 840]},
                       {"map": 3}, {"tiles": ["zz"]}):
            with self.assertRaises(ToolError, msg=change):
                makelevel.load(json.dumps({**good, **change}))
        with self.assertRaises(ToolError):
            makelevel.level_com(makelevel.Level(8, [0] * 16, [bytes(32)], [0], 256, 256, bytes(65536)))


class Settings(unittest.TestCase):
    def tool(self, *args):
        return subprocess.run([sys.executable, os.path.join(TOOLS, "nvram.py"), *args], capture_output=True, text=True)

    def test_boot_order_round_trip(self):
        for order in ("cart1,cart2,disk", "cart1,disk,cart2", "cart2,cart1,disk", "cart2,disk,cart1",
                      "disk,cart1,cart2", "disk,cart2,cart1", "cart1,disk", "disk,cart2", "disk"):
            bits = nvram.boot_bits(order)
            self.assertEqual(",".join(nvram.boot_order(nvram.VALID | bits)), order)
        self.assertEqual(nvram.boot_bits("cart1,cart2,disk"), nvram.STANDARD & 15)
        self.assertEqual(nvram.boot_order(0), ["cart1", "cart2", "disk"])
        for bad in ("cart1", "disk,disk", "disk,tape", ""):
            with self.assertRaises(ToolError):
                nvram.boot_bits(bad)

    def test_files(self):
        with tempfile.TemporaryDirectory() as d:
            path, other = os.path.join(d, "a.nvram"), os.path.join(d, "b.nvram")
            self.assertEqual(self.tool("create", path, "--display", "monitor").returncode, 0)
            with open(path, "rb") as f:
                first = f.read()
            self.assertEqual((len(first), first[0x1D:0x1F]), (32, bytes([0x24, 0x77])))
            self.assertIn("exists", self.tool("create", path).stderr)
            self.assertEqual(self.tool("set", path, "--position", "3,12", "--beeper", "on", "-o", other).returncode, 0)
            self.assertIn("exists", self.tool("set", path, "--beeper", "on", "-o", other).stderr)
            with open(path, "rb") as f:
                self.assertEqual(f.read(), first)
            with open(other, "rb") as f:
                second = f.read()
            self.assertEqual(second[0x1D:0x1F], bytes([0x64, 0xC3]))
            self.assertEqual(second[:0x1D], first[:0x1D])
            self.assertEqual(self.tool("set", path, "--raw", "3477", "--in-place").returncode, 0)
            self.assertIn("TV", self.tool("show", path).stdout)
            with open(path, "ab") as f:
                f.write(b"x")
            self.assertIn("32 bytes", self.tool("show", path).stderr)
        for bad in ("16,0", "-1,0", "7", "a,b"):
            with self.assertRaises(ToolError):
                nvram.position_byte(bad)

    def test_lost_power_starts_from_the_bios_defaults(self):
        out = nvram.apply(bytes(32), (0xFF & ~nvram.BEEPER, nvram.VALID | nvram.BEEPER, None))
        self.assertEqual(out[0x1D:0x1F], bytes([0x74, 0x6D]))
        self.assertIn("Not valid", "\n".join(nvram.describe(0, 0)))

    @unittest.skipUnless(shutil.which("yasm") or shutil.which("nasm"), "needs yasm or nasm")
    def test_program_matches_its_source(self):
        with tempfile.TemporaryDirectory() as d:
            com = os.path.join(d, "s.com")
            subprocess.run([shutil.which("yasm") or shutil.which("nasm"), "-f", "bin",
                            os.path.join(TOOLS, "examples", "setnvram.asm"), "-o", com], check=True)
            with open(com, "rb") as f:
                self.assertEqual(f.read(), nvram.PROGRAM)
        self.assertEqual(nvram.PROGRAM[2:7], bytes([0xFF, 0, 0, 0, 0]))
        self.assertEqual(nvram.program((0xF0, 0x26, 0xC3))[2:7], bytes([0xF0, 0x26, 1, 0xC3, 1]))

    def test_com_without_changes_only_shows(self):
        with tempfile.TemporaryDirectory() as d:
            com = os.path.join(d, "settings.com")
            subprocess.run([sys.executable, os.path.join(TOOLS, "nvram.py"), "com", com],
                           check=True, capture_output=True)
            with open(com, "rb") as f:
                data = f.read()
            self.assertEqual((data, data[6]), (nvram.PROGRAM, 0))      # the switch is off


class HardwareTester(unittest.TestCase):
    @unittest.skipUnless(shutil.which("yasm") or shutil.which("nasm"), "needs yasm or nasm")
    def test_program_matches_its_source(self):
        with tempfile.TemporaryDirectory() as d:
            com = os.path.join(d, "h.com")
            subprocess.run([shutil.which("yasm") or shutil.which("nasm"), "-f", "bin",
                            os.path.join(TOOLS, "examples", "hwtest.asm"), "-o", com], check=True)
            with open(com, "rb") as f:
                self.assertEqual(f.read(), hwtest.PROGRAM)

    def test_chip_names(self):
        """The numbers in the program must give the table in the repair guide."""
        with open(os.path.join(TOOLS, "examples", "hwtest.asm")) as f:
            first = [int(n) for n in re.search(r"(?m)^first_chips:\s+db ([\d,]+)", f.read())[1].split(",")]
        with open(os.path.join(TOOLS, "..", "docs", "repair-guide.md")) as f:
            rows = re.findall(r"(?m)^\| `(\w{5})–\w{5}` \| `U(\d+)` \| `U(\d+)` \| `U(\d+)` \| `U(\d+)`",
                              f.read())
        self.assertEqual(len(rows), 7)
        for address, *chips in rows:
            self.assertEqual([n - (int(address, 16) >> 15) for n in first], [int(c) for c in chips])

    def test_output(self):
        def make(*args):
            return subprocess.run([sys.executable, os.path.join(TOOLS, "hwtest.py"), *args],
                                  capture_output=True, text=True)
        self.assertEqual(makecart.missing_calls(hwtest.PROGRAM), [])
        with tempfile.TemporaryDirectory() as d:
            for name, want in (("h.com", hwtest.PROGRAM), ("h.bin", makecart.build(hwtest.PROGRAM))):
                path = os.path.join(d, name)
                self.assertEqual(make(path).returncode, 0)
                with open(path, "rb") as f:
                    self.assertEqual(f.read(), want)
                self.assertNotEqual(make(path).returncode, 0)      # never replaces a file unasked
                self.assertEqual(make(path, "--force").returncode, 0)
            self.assertNotEqual(make(os.path.join(d, "h.txt")).returncode, 0)


class Embedded(unittest.TestCase):
    """Programs for the Mindset whose machine code is kept inside a tool."""
    PROGRAMS = {"accuracy": accuracy.PROGRAM, "cartmenu": makecart.MENU, "cartspeed": cartspeed.PROGRAM,
                "gfxspeed": gfxspeed.PROGRAM, "cpuspeed": cpuspeed.PROGRAM, "ramcart": ramcart.PROGRAM,
                "remote": debugger.PROGRAM, "transfer": transfer.PROGRAM, "testdisk": testdisk.MENU,
                "pointer": testdisk.POINTER, "minidos": testdisk.MINIDOS, "mousetest": testdisk.MOUSE,
                "keymouse": testdisk.KEYS, "hires": testdisk.HIRES,
                "../../examples/first-game/catch": testdisk.CATCH}

    def test_tables_are_followed(self):
        """A .COM program's list of routines, right after its end, is no code but leads to code."""
        code = (b"\xFF\x97\x08\x01\xB4\x4C\xCD\x21"               # call [bx+108h]; mov ah,4Ch; int 21h
                + struct.pack("<HH", 0x10C, 0x10F)                 # the list
                + b"\x33\xC0\xC3" + b"\x8B\xC3\xC3")
        for kind, want in (("com", [0x100, 0x104, 0x106, 0x10C, 0x10E, 0x10F, 0x111]), ("disk", [0x100, 0x104, 0x106])):
            program = disasm.Program(code, 0x100, 0, [(0, 0x100)], kind)
            program.trace()
            self.assertEqual(sorted(program.code), want)

    @unittest.skipUnless(ASSEMBLER, "needs yasm or nasm")
    def test_programs_match_their_sources(self):
        with tempfile.TemporaryDirectory() as d:
            com = os.path.join(d, "x.com")
            for name, program in self.PROGRAMS.items():
                subprocess.run([ASSEMBLER, "-f", "bin", os.path.join(
                    TOOLS, "examples", name + ".asm"), "-o", com], check=True)
                with open(com, "rb") as f:
                    self.assertEqual(f.read(), program, name)

    @unittest.skipUnless(shutil.which("yasm"), "needs yasm")
    def test_no_386_jumps(self):
        """yasm makes long conditional jumps, which an 80186 lacks, even with cpu 186."""
        with tempfile.TemporaryDirectory() as d:
            for name in (*self.PROGRAMS, "hwtest", "setnvram", "pcload", "modtest", "mouse", "cookmenu", "basicsprite", "basicscroll", "pcgame",
                         "../../examples/gem/boxes"):
                listing = os.path.join(d, "x.lst")
                subprocess.run(["yasm", "-f", "bin", os.path.join(TOOLS, "examples", name + ".asm"),
                                "-o", os.path.join(d, "x"), "-l", listing], check=True)
                with open(listing) as f:
                    self.assertNotRegex(f.read(), r"(?m)^ *\d+ [0-9A-F]{8} 0F8", name)

    @unittest.skipUnless(ASSEMBLER, "needs yasm or nasm")
    def test_gem_example_header(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "BOXES.APP")
            subprocess.run([ASSEMBLER, "-f", "bin", os.path.join(
                TOOLS, "..", "examples", "gem", "boxes.asm"), "-o", path], check=True)
            with open(path, "rb") as f:
                data = f.read()
        magic, last, pages, _, header, least, most = struct.unpack_from("<2s6H", data)
        self.assertEqual((magic, (pages - 1) * 512 + (last or 512)), (b"MZ", len(data)))
        self.assertEqual(least, most)                           # it takes no more memory than it needs
        stack = struct.unpack_from("<2H", data, 14)
        self.assertLessEqual(stack[0] * 16 + stack[1], len(data) - header * 16 + least * 16)

    def test_ramcart_output(self):
        with tempfile.TemporaryDirectory() as d, mock.patch("sys.stdout"):
            path = os.path.join(d, "r.com")
            with mock.patch("sys.argv", ["ramcart.py", path]):
                ramcart.main()
                with self.assertRaises(ToolError):
                    ramcart.main()                              # never replaces a file unasked
            with open(path, "rb") as f:
                self.assertEqual(f.read(), ramcart.PROGRAM)
            with mock.patch("sys.argv", ["ramcart.py", os.path.join(d, "r.bin")]):
                with self.assertRaises(ToolError):
                    ramcart.main()                              # it cannot run from a cartridge

    def test_accuracy_output(self):
        self.assertEqual(makecart.missing_calls(accuracy.PROGRAM), [])
        with tempfile.TemporaryDirectory() as d, mock.patch("sys.stdout"):
            for name, want in (("a.com", accuracy.PROGRAM), ("a.bin", makecart.build(accuracy.PROGRAM))):
                path = os.path.join(d, name)
                with mock.patch("sys.argv", ["accuracy.py", path]):
                    accuracy.main()
                    with self.assertRaises(ToolError):
                        accuracy.main()                         # never replaces a file unasked
                with open(path, "rb") as f:
                    self.assertEqual(f.read(), want)

    def test_accuracy_guide(self):
        """docs/accuracy-test.md names every test that must pass, and counts them."""
        with open(os.path.join(TOOLS, "examples", "accuracy.asm")) as f:
            tests = re.findall(r"(?m)^(?:page\d:)? +test_ +(\w)_\w+,'([^']+)'", f.read())
        with open(os.path.join(TOOLS, "..", "docs", "accuracy-test.md")) as f:
            guide = f.read()
        fixed = [name for kind, name in tests if kind not in "mu"]      # measured, undocumented
        for name in fixed:
            self.assertIn("| %s |" % name, guide)
        self.assertIn("checks %d things" % len(fixed), guide)
        self.assertIn("measures %d things" % (len(tests) - len(fixed)), guide)

    def test_accuracy_flag_table(self):
        """The expected flags in accuracy.asm, against a model of the processor."""
        with open(os.path.join(TOOLS, "examples", "accuracy.asm")) as f:
            rows = re.findall(r"(?m)^ +dw +0(\w{4})h,(\d),0(\w{4})h,0(\w{4})h,0(\w{4})h,0(\w{4})h", f.read())
        self.assertEqual(len(rows), 18)
        for row in rows:
            code, carry, a, b, result, flags = (int(x, 16) for x in row)
            low, reg = code & 0xFF, code >> 8
            bits = 16 if low & 1 else 8
            mask, top = (1 << bits) - 1, 1 << (bits - 1)
            x, y, c = a & mask, b & mask, 0
            keep = False
            if low in (0xFE, 0xFF):                             # INC, DEC: the carry stays
                op, y, keep = "+-"[reg >> 3 & 1], 1, True
            elif low in (0xF6, 0xF7):                           # NEG
                op, x, y = "-", 0, y if reg & 7 == 3 else x
            else:
                kind = low >> 3 & 7                             # ADD OR ADC SBB AND SUB XOR CMP
                op = "+" if kind in (0, 2) else "-"
                c = carry if kind in (2, 3) else 0
            full = x + y + c if op == "+" else x - y - c
            r = full & mask
            over = (x ^ r) & (y ^ r) if op == "+" else (x ^ y) & (x ^ r)
            want = (0x800 if over & top else 0) | (0x80 if r & top else 0) | (0 if r else 0x40) \
                | (x ^ y ^ r) & 0x10 | (0 if bin(r & 0xFF).count("1") & 1 else 4) \
                | (carry if keep else int(full != r))
            self.assertEqual(flags, want, row)
            self.assertEqual(result & mask, x if low in (0x38, 0x39) else r, row)

    def test_cartspeed_output(self):
        self.assertEqual(makecart.missing_calls(cartspeed.PROGRAM), [])
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "c.bin")
            with mock.patch("sys.stdout"):
                makecart.save_program(cartspeed.PROGRAM, path, False, wait=True)
                with self.assertRaises(ToolError):
                    makecart.save_program(cartspeed.PROGRAM, path, False)
            with open(path, "rb") as f:
                image = f.read()
            self.assertEqual(makecart.word_sum(image), 0)
            self.assertTrue(image[2] & 0x20)                    # asks for the wait state


class PretendMindset:
    """What transfer.asm does, on one end of a line that can damage bytes."""

    folders = ()                                        # full names; an old TRANSFER.COM: None

    def __init__(self, noise=0, room=1 << 20):
        self.files, self.last, self.reply = {}, None, b""
        self.noise, self.room, self.random = noise, room, random.Random(1)
        self.buffer, self.open, self.found = b"", None, []

    def dirt(self, data):
        if self.random.random() < self.noise:
            data = bytearray(data)
            at = self.random.randrange(len(data))
            if self.random.random() < 0.5:
                data[at] ^= 0x10
            else:
                del data[at]
        return bytes(data)

    def take(self, data):
        """Handle one request that arrived in one piece."""
        data = self.dirt(data)
        at = data.find(b"\xA5\x5A")
        body = data[at + 2:]
        good = at >= 0 and len(body) >= 6 and len(body) == struct.unpack_from("<H", body, 2)[0] + 6
        if not good or binascii.crc_hqx(body[:-2], 0) != struct.unpack("<H", body[-2:])[0]:
            return self.dirt(self.pack(0, transfer.DAMAGED, b""))
        number, command = body[0], chr(body[1])
        if command == "H" or number != self.last:
            self.last = number
            self.reply = self.pack(number, *self.do(command, body[4:-2]))
        return self.dirt(self.reply)

    @staticmethod
    def pack(number, status, data):
        body = struct.pack("<BBH", number, status, len(data)) + data
        return b"\xA5\xA5\x5A" + body + struct.pack("<H", binascii.crc_hqx(body, 0))

    def do(self, command, data):
        if command == "H":
            return 0, b"\x01A\x02\x0B"
        if command == "F":
            want = data.decode()
            self.found = [n for n in self.files if want in ("*.*", n)]
        if command in "FN":
            names, self.found = self.found[:46], self.found[46:]
            return 0, b"".join(struct.pack("<BHHI13s", 32, *self.files[n][1], len(
                self.files[n][0]), n.encode()) for n in names)
        if command in "GX" and self.folders is None:
            return transfer.UNKNOWN, b""
        if command == "G":                              # as DOS: . and .. in all but the main folder
            path = data.decode()[:-len("*.*")]
            inside = [n[len(path):] for n in self.folders if n.startswith(path)]
            names = [n for n in inside if n and "\\" not in n]
            if path[:-1] in self.folders:
                names = [".", ".."] + names
            return 0, b"".join(struct.pack("<BHHI13s", 16, 0, 33, 0, n.encode()) for n in names) + b"".join(
                struct.pack("<BHHI13s", 32, *f[1], len(f[0]), n[len(path):].encode())
                for n, f in self.files.items() if n.startswith(path) and "\\" not in n[len(path):])
        if command == "X":
            return (0, b"") if self.files.pop(data.decode(), None) else (2, b"")
        if command == "C":
            name = data[1:].decode()
            if name in self.files and not data[0]:
                return transfer.EXISTS, b""
            self.files[name], self.open = (b"", (0, 0)), name
        elif command == "W":
            old, stamp = self.files[self.open]
            if len(old + data) > self.room:
                return transfer.DISK_FULL, b""
            self.files[self.open] = (old + data, stamp)
        elif command == "D":
            del self.files[self.open]
        elif command == "O":
            if data.decode() not in self.files:
                return 2, b""
            self.open, self.at = data.decode(), 0
            return 0, struct.pack("<HHI", *self.files[self.open][1], len(self.files[self.open][0]))
        elif command == "R":
            part = self.files[self.open][0][self.at:self.at + transfer.BLOCK]
            self.at += len(part)
            return 0, part
        elif command == "E" and data:
            self.files[self.open] = (self.files[self.open][0], struct.unpack("<HH", data))
        return 0, b""


class PretendRemote(PretendMindset):
    """What remote.asm does, with memory and a processor that knows a few instructions."""
    PSP = 0x1000

    def __init__(self, noise=0, rom=0x100000):
        super().__init__(noise)
        self.memory, self.rom = bytearray(1 << 20), rom
        self.regs, self.reason, self.loaded, self.running = [0] * 14, b"\0", False, False
        self.events, self.traps = b"", 0

    def take(self, data):
        if data.strip(b"\x03") == b"":
            if self.running:
                return self.stop(b"k")
            return b""
        if self.running:
            return b""
        answer = super().take(data)
        if self.running:
            answer += self.execute()
        elif self.killed:
            self.killed = self.loaded = False
            answer += self.stop(b"x")
        return answer

    killed = False

    def do(self, command, data):
        if command == "H":
            return 0, b"D\x01"
        if command == "S":
            return 0, self.state()
        if command == "W":
            self.regs = list(struct.unpack("<14H", data))
        elif command == "M":
            off, seg, size = struct.unpack("<HHH", data)
            return 0, bytes(self.memory[seg * 16 + off:seg * 16 + off + size])
        elif command == "P":
            off, seg = struct.unpack_from("<HH", data)
            self.poke(seg * 16 + off, data[4:])
        elif command == "I":
            return 0, struct.pack("<H", self.control)
        elif command == "T":
            self.interval, = struct.unpack("<H", data)
            notes = b"".join(struct.pack("<4H", *n) for n in self.notes)
            self.memory[0x5000:0x5000 + len(notes)] = notes
            return 0, struct.pack("<4H", 0, 0x500, len(self.notes), 1024)
        elif command == "L":
            self.loaded, self.reason = True, b"\0"
        elif command == "K":
            self.killed = True
        elif command == "G":
            self.step, self.saved = data[0], []
            for i in range(1, len(data), 4):
                off, seg = struct.unpack_from("<HH", data, i)
                at = seg * 16 + off
                self.saved.append((at, self.memory[at:at + 1]))
                self.poke(at, b"\xCC")
                if self.memory[at] != 0xCC:
                    self.restore()
                    return debugger.BAD_BREAK, b""
            self.running = True
        return 0, b""

    def poke(self, at, data):
        if at < self.rom:
            self.memory[at:at + len(data)] = data

    def restore(self):
        while self.saved:
            self.poke(*self.saved.pop())

    notes = ()                                          # of the profiler
    control = 0x9100                                    # the display control register

    def state(self):
        return struct.pack("<cBHH14H", self.reason, 0, self.PSP, 0x2000, *self.regs)

    def stop(self, reason):
        self.running, self.reason = False, reason
        self.restore()
        return self.dirt(self.pack(0, debugger.STOPPED, self.state()))

    def execute(self):
        r = dict(zip(debugger.NAMES, self.regs))
        for _ in range(100):
            at = r["cs"] * 16 + r["ip"]
            op = self.memory[at]
            stack = r["ss"] * 16 + r["sp"]
            if op == 0x90:                              # nop
                r["ip"] += 1
            elif op == 0x43:                            # inc bx
                r["bx"], r["ip"] = r["bx"] + 1, r["ip"] + 1
            elif op == 0xEB:                            # jmp short
                r["ip"] += 2 + disasm.signed(self.memory[at + 1])
            elif op == 0xE8:                            # call
                self.memory[stack - 2:stack] = struct.pack("<H", r["ip"] + 3)
                r["sp"] -= 2
                r["ip"] += 3 + struct.unpack_from("<h", self.memory, at + 1)[0]
            elif op == 0xC3:                            # ret
                r["ip"], = struct.unpack_from("<H", self.memory, stack)
                r["sp"] += 2
            elif op == 0xCC:
                r["ip"] += 1
                self.regs = list(r.values())
                return self.stop(b"b")
            elif op == 0xCD:
                if self.step:
                    raise AssertionError("never single-step an INT")
                self.loaded, r["ax"] = False, 5
                self.regs = list(r.values())
                return self.stop(b"e")
            else:
                raise AssertionError(f"unknown instruction {op:02X}")
            self.regs = list(r.values())
            if self.step:
                self.traps += 1
                assert not r["flags"] & debugger.IF     # an interrupt would get in between
                return self.stop(b"s")
        return b""                                      # it runs on


class PretendPort:
    baud = 9600

    def __init__(self, mindset):
        self.mindset, self.waiting = mindset, b""

    def close(self):
        pass

    def write(self, data):
        self.waiting += self.mindset.take(data)

    def read(self, seconds):
        data, self.waiting = self.waiting[:100], self.waiting[100:]
        return data


class DriveA(PretendMindset):
    """A pretend Mindset that is asked for files on drive A:."""

    def do(self, command, data):
        return super().do(command, data.replace(b"A:\\", b"") if command in "FGCOX" else data)


class CommanderTest(unittest.TestCase):
    MINDSET = {"kind": "mindset", "path": "A:"}

    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.dir = d.name
        self.folder = {"kind": "folder", "path": d.name}
        self.c = commander.Commander()
        self.write("one.txt", b"1" * 3000)
        self.write("My long letter.text", b"hello")

    def write(self, name, data):
        with open(os.path.join(self.dir, name), "wb") as f:
            f.write(data)
        os.utime(os.path.join(self.dir, name), (1e9, 1e9))

    def read(self, name):
        with open(os.path.join(self.dir, name), "rb") as f:
            return f.read()

    def disk(self, name="a.img", files=((("OLD.TXT", b"old", 1e9)),)):
        self.write(name, makedisk.create(list(files)))
        return {"kind": "disk", "path": os.path.join(self.dir, name), "folder": ""}

    def connect(self, mindset):
        with mock.patch.object(transfer, "SerialPort", lambda name, baud: PretendPort(mindset)):
            self.assertEqual(self.c.do_connect({"port": "COM9"}), {"connected": "COM9"})

    def copy(self, source, target, names, **more):
        answer = self.c.do_copy({"from": source, "to": target, "names": names, **more})
        if answer != {"started": True}:
            return answer
        limit = time.monotonic() + 20
        while self.c.job["running"]:
            self.assertLess(time.monotonic(), limit)
            time.sleep(0.005)
        return self.c.job.get("error") or self.c.job["text"]

    def names(self, place):
        return [e["name"] for e in self.c.do_list({"place": place})["entries"]]

    def test_disk_both_ways(self):
        disk = self.disk()
        before = self.read("a.img")
        self.assertEqual(self.copy(self.folder, disk, ["one.txt"]), "Copied 1 file.")
        self.assertEqual(self.names(disk), ["OLD.TXT", "ONE.TXT"])
        self.assertEqual(self.read("a.img.bak"), before)
        self.assertEqual(self.copy(self.folder, disk, ["one.txt"]), {"taken": ["ONE.TXT"]})
        self.assertEqual(self.copy(self.folder, disk, ["one.txt"], replace=True), "Copied 1 file.")
        self.assertEqual(self.read("a.img.bak"), before)        # still the first one
        self.assertEqual(self.copy(disk, self.folder, ["OLD.TXT"]), "Copied 1 file.")
        self.assertEqual(self.read("OLD.TXT"), b"old")
        self.assertEqual(os.path.getmtime(os.path.join(self.dir, "OLD.TXT")), 1e9)
        self.c.do_delete({"place": disk, "names": ["OLD.TXT"]})
        self.assertEqual(self.names(disk), ["ONE.TXT"])
        with self.assertRaises(ToolError):
            self.c.do_delete({"place": self.folder, "names": ["one.txt"]})

    def test_all_or_nothing_on_a_disk(self):
        disk = self.disk()
        self.write("big.bin", bytes(400000))
        before = self.read("a.img")
        self.assertIn("does not fit", self.copy(self.folder, disk, ["one.txt", "big.bin"]))
        self.assertEqual(self.read("a.img"), before)

    def test_does_not_undo_what_another_program_wrote(self):
        disk = self.disk()
        place = commander.Floppy(disk["path"])
        self.write("a.img", makedisk.blank())
        with self.assertRaisesRegex(ToolError, "another program"), place.writing() as put:
            put("NEW.TXT", b"new", None, False, None)
        self.assertEqual(self.read("a.img"), makedisk.blank())

    def test_long_names(self):
        disk, long = self.disk(files=[("MYLONGLE.TEX", b"", 1e9)]), "My long letter.text"
        question = self.copy(self.folder, disk, ["one.txt", long])
        self.assertEqual(question, {"rename": long, "suggest": "MYLONG~1.TEX"})
        self.assertEqual(self.copy(self.folder, disk, [long], renames={long: "letter.txt"}), "Copied 1 file.")
        self.assertIn("LETTER.TXT", self.names(disk))
        self.assertEqual(commander.shorten("...", set()), "FILE")
        self.assertEqual(commander.shorten(".a b", set()), "AB")

    def test_new_convert_and_check(self):
        disk = self.c.do_new({"folder": self.dir, "name": "new"})["place"]
        self.c.do_program({"place": disk})
        self.assertEqual(self.names(disk), ["TRANSFER.COM"])
        with self.assertRaises(ToolError):
            self.c.do_new({"folder": self.dir, "name": "new.img"})
        for bad in ("../x.img", "a/b.img", ""):
            with self.assertRaises(ToolError):
                self.c.do_new({"folder": self.dir, "name": bad})
        other = self.c.do_convert({"path": disk["path"], "folder": self.dir, "name": "b.imd"})["place"]
        self.assertTrue(imd.is_imd(self.read("b.imd")))
        self.assertEqual(self.names(other), ["TRANSFER.COM"])
        self.copy(self.folder, other, ["one.txt"])
        self.assertTrue(imd.is_imd(self.read("b.imd")))         # it stays the same kind of file
        report = self.c.do_check({"path": other["path"]})
        self.assertTrue(report["good"])
        self.assertIn("2 files", report["report"])

    def test_mindset_both_ways(self):
        with self.assertRaisesRegex(ToolError, "not connected"):
            self.c.do_list({"place": self.MINDSET})
        self.connect(DriveA(noise=0.02))
        disk = self.disk(files=[("GAME.COM", bytes(range(256)) * 40, 1e9)])
        self.assertEqual(self.copy(disk, self.MINDSET, ["GAME.COM"]), "Copied 1 file.")
        self.assertEqual(self.copy(disk, self.MINDSET, ["GAME.COM"]), {"taken": ["GAME.COM"]})
        self.assertEqual(self.names(self.MINDSET), ["GAME.COM"])
        self.assertEqual(self.copy(self.MINDSET, self.folder, ["GAME.COM"]), "Copied 1 file.")
        self.assertEqual(self.read("GAME.COM"), bytes(range(256)) * 40)
        self.assertEqual(os.path.getmtime(os.path.join(self.dir, "GAME.COM")), 1e9)
        with self.assertRaisesRegex(ToolError, "same place"):
            self.copy(self.MINDSET, {"kind": "mindset", "path": "a:"}, ["GAME.COM"])

    def test_mindset_folders_and_deleting(self):
        mindset = DriveA()
        mindset.folders = ("GAMES", "GAMES\\OLD")
        mindset.files = {n: (b"x", (0, 33)) for n in ("A.TXT", "B.TXT", "GAMES\\C.COM")}
        self.connect(mindset)
        self.assertEqual(self.names(self.MINDSET), ["GAMES", "A.TXT", "B.TXT"])
        games = {"kind": "mindset", "path": "a:\\games"}
        shown = self.c.do_list({"place": games})
        self.assertEqual([(e["name"], e["dir"]) for e in shown["entries"]], [("OLD", True), ("C.COM", False)])
        self.assertEqual(shown["up"], {"kind": "mindset", "path": "A:"})
        self.assertEqual(self.names({"kind": "mindset", "path": "A:\\GAMES\\OLD"}), [])
        with self.assertRaisesRegex(ToolError, "no such folder"):
            self.names({"kind": "mindset", "path": "A:\\NONE"})
        self.write("games", b"")
        with self.assertRaisesRegex(ToolError, "is a folder"):
            self.copy(self.folder, self.MINDSET, ["games"], replace=True)
        self.c.do_delete({"place": games, "names": ["C.COM"]})
        self.c.do_delete({"place": self.MINDSET, "names": ["A.TXT"]})
        self.assertEqual(list(mindset.files), ["B.TXT"])
        for bad in ("*.*", "..", "GAMES\\X"):
            with self.assertRaises(ToolError):
                self.c.do_delete({"place": self.MINDSET, "names": [bad]})

    def test_older_transfer(self):
        mindset = DriveA()
        mindset.folders, mindset.files = None, {"A.TXT": (b"x", (0, 33))}
        self.connect(mindset)
        shown = self.c.do_list({"place": self.MINDSET})
        self.assertEqual([e["name"] for e in shown["entries"]], ["A.TXT"])
        self.assertTrue(shown["old"])
        with self.assertRaisesRegex(ToolError, "update it"):
            self.c.do_delete({"place": self.MINDSET, "names": ["A.TXT"]})

    def test_mindset_errors(self):
        mindset = DriveA(room=2000)
        self.connect(mindset)
        self.assertIn("disk is full", self.copy(self.folder, self.MINDSET, ["one.txt"]))
        self.assertEqual(mindset.files, {})
        self.assertTrue(self.c.link)                            # the line itself is fine
        self.c.link.port.port.read = mock.Mock(side_effect=OSError("unplugged"))
        with self.assertRaisesRegex(ToolError, "unplugged"):
            self.c.do_list({"place": self.MINDSET})
        self.assertIsNone(self.c.link)

    def test_stop(self):
        mindset, c = DriveA(), self.c
        self.connect(mindset)
        self.write("big.bin", bytes(20000))
        take = mindset.take

        def stop_later(data):
            if len(mindset.files.get("BIG.BIN", (b"",))[0]) > 5000:
                c.do_cancel({})
                mindset.take = take
            return take(data)
        mindset.take = stop_later
        # What transfer.asm does with an unfinished file at the next H
        hello = mindset.do
        mindset.do = lambda command, data: (command == "H" and mindset.files.clear(), hello(command, data))[1]
        self.assertIn("Stopped", self.copy(self.folder, self.MINDSET, ["big.bin"]))
        self.assertEqual(mindset.files, {})
        self.assertEqual(self.copy(self.folder, self.MINDSET, ["one.txt"]), "Copied 1 file.")

    def test_one_at_a_time(self):
        self.connect(DriveA())
        with self.c.using(self.MINDSET):
            caught = []

            def other():
                try:
                    self.c.do_list({"place": self.MINDSET})
                except ToolError as e:
                    caught.append(str(e))
            t = threading.Thread(target=other)
            t.start()
            t.join()
        self.assertIn("busy", caught[0])

    def test_only_our_own_window(self):
        s = commander.server(self.c, "secret")
        t = threading.Thread(target=s.serve_forever)
        t.start()
        self.addCleanup(s.server_close)
        self.addCleanup(t.join)
        self.addCleanup(s.shutdown)
        self.assertEqual(s.server_address[0], "127.0.0.1")
        address = f"http://127.0.0.1:{s.server_address[1]}/"

        def get(path, data=None, **headers):
            headers = {k.replace("_", "-"): v for k, v in headers.items()}
            try:
                with urllib.request.urlopen(urllib.request.Request(address + path, data, headers), timeout=10) as r:
                    return r.status, r.read()
            except urllib.error.HTTPError as e:
                with e:
                    return e.code, e.read()
        self.assertIn(b"Mindset Commander", get("")[1])
        self.assertNotIn(b"secret", get("")[1])
        self.assertEqual(get("", Host="evil.example")[0], 403)
        self.assertEqual(get("start", b"{}")[0], 403)
        self.assertEqual(get("start", b"{}", X_Token="wrong")[0], 403)
        self.assertEqual(get("start", b"{}", X_Token="secret", Host="evil.example")[0], 403)
        self.assertEqual(get("start", b"{}", X_Token="secret")[0], 200)
        self.assertEqual(get("disconnect", b"[", X_Token="secret")[0], 400)
        for path in ("place", "__init__", "nothing", "../README.md"):
            self.assertEqual(get(path, b"{}", X_Token="secret")[0], 404)
        self.assertEqual(get("commander.py")[0], 404)
        drop = json.dumps({"place": self.folder, "name": "dropped.txt"})
        self.assertEqual(get("drop", b"abc", X_Token="secret", X_Drop=drop), (200, b"{}"))
        self.assertEqual(self.read("dropped.txt"), b"abc")
        self.assertEqual(get("drop", b"xyz", X_Token="secret", X_Drop=drop), (200, b'{"taken": ["dropped.txt"]}'))
        self.assertEqual(get("drop", b"x", X_Token="secret", X_Drop=drop.replace("dropped", "../dropped"))[0], 400)
        self.assertEqual(self.read("dropped.txt"), b"abc")

    def test_sides(self):
        self.disk()
        self.assertEqual(commander.side(self.dir)["kind"], "folder")
        self.assertEqual(commander.side(os.path.join(self.dir, "a.img"))["kind"], "disk")
        self.assertEqual(commander.side("tcp:2323")["port"], "tcp:2323")
        with self.assertRaises(ToolError):
            commander.side(os.path.join(self.dir, "one.txt"))


class DebuggerTest(unittest.TestCase):
    #   100 call 10A   103 inc bx   104 nop   105 jmp 103   107 int 20h   10A inc bx   10B ret
    CODE = bytes.fromhex("E80700 43 90 EBFC CD20 90 43 C3")

    def start(self, code=CODE, noise=0, **more):
        far, said = PretendRemote(noise, **more), []
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "p.com")
            with open(path, "wb") as f:
                f.write(code)
            link = debugger.Monitor(PretendPort(far))
            link.QUIET = 0
            link.hello()
            d = debugger.Debugger(link, path, ["B:one.txt", "x"], {"main": 0x100, "sub": 0x10A},
                                  said.append)
            d.load()
        return far, d, said

    def test_loading(self):
        far, d, _ = self.start()
        psp = far.PSP * 16
        self.assertEqual(far.memory[psp + 0x100:psp + 0x10C], self.CODE)
        self.assertEqual(far.memory[psp + 0x80:psp + 0x8E], b"\x0C B:one.txt x\r"[:14])
        self.assertEqual(far.memory[psp + 0x5C:psp + 0x68], b"\x02ONE     TXT")
        self.assertEqual((d.here, d.regs["sp"]), ((far.PSP, 0x100), 0xFFFE))

    def test_breakpoints(self):
        for noise in (0, 0.15):
            far, d, said = self.start(noise=noise)
            with mock.patch("time.sleep"):
                d.do("b sub")
                d.do("g")
                self.assertEqual(d.here, (far.PSP, 0x10A))
                self.assertIn("breakpoint", said)
                self.assertEqual(far.memory[far.PSP * 16 + 0x10A], 0x43)    # put back
                d.do("bc *")
                d.do("b 103")
                for want in (1, 2, 3):                  # the one we stand on must not hold us
                    d.do("g")
                    self.assertEqual((d.here[1], d.regs["bx"]), (0x103, want))
                self.assertTrue(d.regs["flags"] & debugger.IF)

    def test_steps(self):
        far, d, said = self.start()
        d.do("n")                                       # over the call
        self.assertEqual((d.here[1], d.regs["bx"]), (0x103, 1))
        self.assertNotIn("breakpoint", said)
        d.do("r ip=100")
        d.do("s 2")                                     # into it
        self.assertEqual((d.here[1], d.regs["bx"]), (0x10B, 2))
        d.do("r ip=107")
        d.do("s")
        self.assertIn("The program has ended, result 5.", said)
        with self.assertRaisesRegex(ToolError, "ended"):
            d.do("g")

    def test_flags(self):
        """Instructions that a single step would get wrong."""
        far, d, _ = self.start(bytes.fromhex("FA 9C FB 9D CD21") + b"\x90" * 10, rom=0x20000)
        far.memory[0x84:0x88] = struct.pack("<HH", 0x20, 0x2000)
        far.memory[0x20020] = 0xCF
        d.do("s 4")
        self.assertEqual((d.here[1], d.regs["flags"] & debugger.IF, far.traps), (0x104, 0, 0))
        d.imitate(d.code())                             # the INT, then its IRET
        self.assertEqual(d.here, (0x2000, 0x20))
        d.do("s")
        self.assertEqual((d.here, d.regs["sp"]), ((far.PSP, 0x106), 0xFFFE))

    def test_stopping(self):
        far, d, said = self.start()
        d.do("run 0")
        self.assertIn("stopped", said)
        d.do("q")
        self.assertFalse(far.loaded)

    def test_commands(self):
        far, d, said = self.start()
        d.do('e 200 41 "B C"')
        del said[:]
        d.do("m 200 5")
        self.assertEqual(said, ["1000:0200  41 42 20 43 00" + " " * 35 + "AB C."])
        d.do("r ah=12")
        self.assertEqual(d.regs["ax"], 0x1200)
        d.do("d sub 1")
        self.assertEqual(said[-2:], ["sub:", "1000:010A  43             inc bx"])
        for wrong in ("zz", "m nowhere", "r ax", "e 200 123", "g 1 2 3", "bc 5", "s x", "r al=100"):
            with self.assertRaises(ToolError, msg=wrong):
                d.do(wrong)
        far.rom = 0x10200
        with self.assertRaisesRegex(ToolError, "ROM"):
            d.do("b 200")

    def test_profile(self):
        #  100 mov ah,8   102 mov cx,1   105 int EF   107 jmp 100   109 int 21   10B nop
        far, d, said = self.start(bytes.fromhex("B408 B90100 CDEF EBF7 CD21 90"))
        d.names, d.by_offset = {}, {0x100: "main", 0x103: "main.in", 0x109: "sub"}
        psp, bios = far.PSP, 0xF800
        far.notes = [(0x103, psp, 0, 0)] * 5 + [(0x10B, psp, 0, 0)] + [(0x2000, bios, 0x107, psp)] * 3 \
            + [(7, bios, 0, 0)]
        far.memory[psp * 16 + 0x100:psp * 16 + 0x102] = b"\xEB\xFE"     # runs until it is stopped
        with mock.patch.object(d.link, "go") as go:
            found = d.link.profile(10)
            self.assertEqual(go.call_args.kwargs, {"seconds": 10})
        self.assertEqual(far.interval, 0)                               # switched off again
        self.assertEqual(found[0], ((psp, 0x103), None))
        self.assertEqual(found[6], ((bios, 0x2000), (psp, 0x107)))
        far.memory[psp * 16 + 0x100:psp * 16 + 0x102] = b"\xB4\x08"
        del said[:]
        d.report(found)
        text = "\n".join(said)
        for line in ("10 samples", "  80.0%  50.0%     30.0%  main", "  10.0%  10.0%      0.0%  sub",
                     "  30.0%  INT EFh AH=08h BLT Copy  at main.in+2", "  50.0%  1000:0103  main.in",
                     f"  10.0%  10.0%      0.0%  {debugger.ELSEWHERE}"):
            self.assertIn(line, text)
        self.assertEqual(d.service((psp, 0x10B)), "INT 21h DOS")        # nothing says what is in AH
        with self.assertRaises(ToolError):
            d.do("profile 0")
        d.report([])
        self.assertIn("Nothing", said[-1])

    def test_sampling_fits(self):
        """The samples of the whole time must fit into the Mindset's list."""
        far, d, _ = self.start()
        for seconds in (1, 5, 60, 900):
            asked = []
            with mock.patch.object(d.link, "go"), mock.patch.object(
                    d.link, "ask", lambda c, data=b"": asked.append(data) or struct.pack("<4H", 0, 0, 0, 0)):
                d.link.profile(seconds)
            interval, = struct.unpack("<H", asked[0])
            self.assertGreaterEqual(interval, 326)                      # never over 200 a second
            if interval < 0xFFFF:
                self.assertLessEqual(debugger.TIMER / interval * seconds, 1024)

    def test_screen(self):
        """Every way the display works, against the same picture made by makeimage.py."""
        #   control, mode, buffer, palette entry of each color, offset of line y
        plain = [(0x0500, 0), (0x0300, 1), (0x0100, 2), (0x0200, 3), (0x0000, 4), (0x0B00, 5), (0x0A00, 6)]
        for control, mode in plain:
            w, h, bpp = MODES[mode]
            hard = {(320, 1): (0, 1), (320, 2): (0, 1, 4, 5), (320, 4): range(16), (640, 1): (0, 4),
                    (640, 2): (0, 4, 8, 12)}[w, bpp]
            for second in (False, True) if w * h * bpp // 8 <= 16000 else (False,):
                pixels = random.Random(mode).randbytes(w * h * bpp // 8)
                rows = unpack_rows(pixels, w, h, bpp)
                self.see(control | (0x4000 if second else 0), 0xB8000 + 16000 * second, pixels,
                         rows, hard)
        for control, w, bpp, hard in ((0x2100, 320, 2, (0, 1, 4, 5)), (0x2000, 640, 1, (0, 4))):
            even, odd = random.Random(1).randbytes(8000), random.Random(2).randbytes(8000)
            rows = [None] * 200
            rows[0::2], rows[1::2] = unpack_rows(even, w, 100, bpp), unpack_rows(odd, w, 100, bpp)
            self.see(control, 0xB8000, even + bytes(192) + odd, rows, hard)
        pixels = random.Random(9).randbytes(32000)      # Mindset II, second big buffer
        self.see(0x0100, 0xB0000, pixels, unpack_rows(pixels, 320, 200, 4), range(16), flags=0x480)
        with self.assertRaisesRegex(ToolError, "unknown"):
            debugger.layout(0x0700)

    def see(self, control, at, pixels, rows, hard, flags=0x408):
        far = PretendRemote()
        far.control = control
        far.memory[at:at + len(pixels)] = pixels
        far.memory[0x415:0x417] = struct.pack("<H", flags)
        words = [0x1FF & 37 * i for i in range(16)]
        far.memory[0xBBE80 + 0x3E90:0xBBE80 + 0x3EB0] = struct.pack(">16H", *words)
        if len(pixels) > 0x7D10:
            self.fail("this would overwrite the colors")
        got = debugger.picture(debugger.Monitor(PretendPort(far)))
        self.assertEqual((len(got), len(got[0])), (400, 640))
        wide, high = 640 // len(rows[0]), 400 // len(rows)
        for y in range(0, 400, 7):
            want = [word_rgb(words[hard[p]]) for p in rows[y // high] for _ in range(wide)]
            self.assertEqual(got[y], want, f"control {control:04X}, line {y}")

    def test_screen_of_a_running_program(self):
        for running in (True, False):
            far, d, _ = self.start()
            if running:
                d.do("detach")
            self.assertEqual(far.running, running)
            with tempfile.TemporaryDirectory() as folder:
                path = os.path.join(folder, "s.png")
                with mock.patch("transfer.SerialPort", lambda *_: PretendPort(far)), \
                        mock.patch("sys.argv", ["debugger.py", "screen", "x", path]), \
                        mock.patch("sys.stdout"), mock.patch("sys.stderr"), \
                        mock.patch.object(PretendPort, "close", lambda _: None, create=True):
                    debugger.main()
                    self.assertEqual(far.running, running)      # as it was before
                    with self.assertRaisesRegex(ToolError, "exists"):
                        debugger.main()
                self.assertEqual(len(read_png(path)), 400)

    def test_exe(self):
        header = struct.pack("<14H", 0x5A4D, 32 + 8, 1, 1, 2, 16, 0xFFFF, 3, 0x80, 0, 2, 1, 28, 0)
        exe = header + struct.pack("<HH", 4, 0) + b"abcd\x05\x00gh"
        image, regs, need = debugger.image_of(exe, 0x1000)
        self.assertEqual(image, b"abcd\x15\x10gh")
        self.assertEqual((regs, need), (dict(cs=0x1011, ss=0x1013, ip=2, sp=0x80), 16 + 1 + 16))
        for bad in (exe[:20], exe[:-1], b""):
            with self.assertRaises(ToolError):
                debugger.image_of(bad, 0)

    def test_maps(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "x.map")
            for text in ("Real      Virtual   Name\n00000100  00000100  main\n0000010A  0000010A  main.x\n",
                         "00000100 T main\n0000010a t main.x\n",
                         " .text  0x00000100  0x35 a.o\n   0x00000100       main\n   0x0000010a   main.x\n"):
                with open(path, "w") as f:
                    f.write(text)
                self.assertEqual(debugger.read_map(path), {"main": 0x100, "main.x": 0x10A})
            with open(path, "w") as f:                  # constants are not places in the program
                f.write("---- No Section ----\n00000102  SIZE\n---- Section .text ----\n"
                        "00000100  00000100  main\n")
            self.assertEqual(debugger.read_map(path), {"main": 0x100})
            with open(path, "w") as f:
                f.write("nothing\n")
            with self.assertRaises(ToolError):
                debugger.read_map(path)


class Transfer(unittest.TestCase):
    DATA = random.Random(2).randbytes(5000) + b"\xA5\x5A" * 500

    def test_there_and_back(self):
        for noise in (0, 0.2):
            far = PretendMindset(noise)
            link = transfer.Link(PretendPort(far))
            link.hello()
            for name, data in (("A.BIN", self.DATA), ("B.BIN", b""), ("C.BIN", self.DATA[:1024])):
                link.send(data, name, (0x1234, 0x5A21))
                self.assertEqual(far.files[name], (data, (0x1234, 0x5A21)))
                self.assertEqual(link.get(name), (data, 0x1234, 0x5A21))
            self.assertEqual(link.list("*.*")[0], ("A.BIN", 6000, 0x1234, 0x5A21))
            self.assertEqual(link.repeats > 0, noise > 0)

    def test_long_lists(self):
        far = PretendMindset()
        far.files = {f"F{i}.TXT": (b"", (0, 33)) for i in range(100)}
        self.assertEqual(len(transfer.Link(PretendPort(far)).list("*.*")), 100)

    def test_problems(self):
        far = PretendMindset(room=3000)
        link = transfer.Link(PretendPort(far))
        with self.assertRaisesRegex(ToolError, "full"):
            link.send(self.DATA, "A.BIN", (0, 33))
        self.assertEqual(far.files, {})                         # nothing half-finished stays
        link.send(b"old", "A.BIN", (0, 33))
        with self.assertRaisesRegex(ToolError, "--force"):
            link.send(b"new", "A.BIN", (0, 33))
        self.assertEqual(far.files["A.BIN"][0], b"old")
        link.send(b"new", "A.BIN", (0, 33), force=True)
        self.assertEqual(far.files["A.BIN"][0], b"new")
        with self.assertRaisesRegex(ToolError, "no such file"):
            link.get("NOPE")

    def test_silence(self):
        port = PretendPort(None)
        port.write = lambda data: None
        with self.assertRaisesRegex(ToolError, "no answer"):
            transfer.Link(port, patience=0.01).ask(b"H", patience=0.01)

    def test_names(self):
        self.assertEqual(transfer.dos_path("b:sub/x.txt"), b"B:SUB\\X.TXT")
        self.assertEqual(transfer.folder_of("B:SUB\\X.TXT"), "B:SUB\\")
        self.assertEqual(transfer.local_name("A-1.TXT"), "A-1.TXT")
        for bad in ("..", ".", "../X", "A/B", "A\\B", "C:X", "TOOLONGNAME", "A.B.C", "", "A\n"):
            with self.assertRaises(ToolError):
                transfer.local_name(bad)
        with self.assertRaises(ToolError):
            transfer.dos_path("a b")

    def test_baud(self):
        self.assertIsNone(transfer.check_baud(2400))
        self.assertIsNone(transfer.check_baud(93750))
        self.assertEqual(transfer.check_baud(9600), 9375)
        for bad in (0, 38400, 57600, 115200):
            with self.assertRaises(ToolError):
                transfer.check_baud(bad)

    def test_install_script(self):
        lines, memory = transfer.script(transfer.PROGRAM), {}
        for line in lines:
            self.assertLess(len(line), 80)
            if line.startswith("E "):
                at, *data = [int(x, 16) for x in line.split()[1:]]
                memory.update(enumerate(data, at))
        self.assertEqual(bytes(memory[i] for i in sorted(memory)), transfer.PROGRAM)
        self.assertEqual((min(memory), len(memory)), (0x100, len(transfer.PROGRAM)))
        self.assertIn(f"{len(transfer.PROGRAM):X}", lines)

    @unittest.skipIf(os.name == "nt", "needs a pseudo terminal")
    def test_serial_port(self):
        """Through the real port code: every byte value must get through unchanged."""
        far, near = os.openpty()
        port = transfer.SerialPort(os.ttyname(near), 9600)
        try:
            every = bytes(range(256))
            port.write(every)
            got = b""
            while len(got) < 256:
                got += os.read(far, 256)
            self.assertEqual(got, every)
            threading.Thread(target=os.write, args=(far, every)).start()
            got = b""
            while len(got) < 256 and (part := port.read(5)):
                got += part
            self.assertEqual(got, every)
            self.assertEqual(port.read(0.01), b"")
        finally:
            port.close()
            os.close(far)
            os.close(near)
        with tempfile.NamedTemporaryFile() as f, self.assertRaises(ToolError):
            transfer.SerialPort(f.name, 9600)


class CStarterKit(unittest.TestCase):
    @unittest.skipUnless(shutil.which("ia16-elf-gcc") and shutil.which("make"),
                         "needs ia16-elf-gcc and make")
    def test_it_builds(self):
        with tempfile.TemporaryDirectory() as d:
            kit = os.path.join(d, "kit")
            shutil.copytree(os.path.join(TOOLS, "..", "examples", "c-starter"), kit,
                            ignore=shutil.ignore_patterns("*.o", "*.com", "*.bin", "*.img"))
            subprocess.run(["make", "-C", kit, "CC=ia16-elf-gcc -Werror"], check=True,
                           capture_output=True)
            with open(os.path.join(kit, "bricks.com"), "rb") as f:
                program = f.read()
            self.assertEqual(makecart.missing_calls(program), [])


class Basic(unittest.TestCase):
    # typed text and the bytes that Mindset GW-BASIC 2.01 itself saved for it
    REAL = {
        "IF A=5 THEN 100 ELSE PRINT 10": "8b2041e71620cd200e6400203aa12091200f0a",
        "OPTION BASE 1:WAIT 5,5": "b820424153452031 3a9620162c16",
        "A=+5:B=- 5:C=5-3:D=5 5:E=1 000": "41e7e9163a42e7ea20163a43e716ea143a44e70f373a45e71ce803",
        "AUTO 10,20:AUTO .,5:DELETE .-5": "aa200e0a002c0e14003aaa202e2c0e05003aa9202eea0e0500",
        "IF ERL=100 THEN PRINT ERL": "8b20d4e70e640020cd209120d4",
        "A=.:C=1.5.5:G=1E 5": "41e71d000000003a43e71d000040811d000000803a47e71d00504391",
        "E=1E5#": "45e71d0050439123",
        'PRINT A$ B$ 5 "X" 6': "9120412420422420162022582220 17",
        "A=7098.4228730811E11": "41e71f80536b58426621b2",
        "OBJECT 1,3=300": "fa8120122c14e71c2c01",
    }

    def test_same_bytes_as_basic(self):
        for text, data in self.REAL.items():
            self.assertEqual(basic.pack_line(text.encode()), bytes.fromhex(data), text)
            self.assertEqual(basic.pack_line(basic.list_line(bytes.fromhex(data))),
                             bytes.fromhex(data), text)

    def test_listing(self):
        for typed, shown in {"?a;1.50": "PRINT A;1.5", "x=1'Hi": "X=1'Hi", "while a:wend": "WHILE A:WEND",
                             "a=&hff:b=&17": "A=&HFF:B=&O17", "a=1e-5:b=1d5:c=5!": "A=.00001:B=100000#:C=5!",
                             "go to 10": "GOTO 10", 'print "aB":rem cD': 'PRINT "aB":REM cD',
                             "data x, y:score=1": "DATA x, y:SCORE=1", "a=1e10:b=0!": "A=1E+10:B=0!",
                             "on collision(1) gosub 5": "ON COLLISION(1) GOSUB 5"}.items():
            self.assertEqual(basic.list_line(basic.pack_line(typed.encode())).decode(), shown)

    def test_numbers(self):
        values = random.Random(3)
        for _ in range(500):
            text = f"{values.randrange(1, 10 ** 6)}E{values.randrange(-30, 30)}".encode()
            data = basic.pack_line(text)
            self.assertEqual(basic.pack_line(basic.list_line(data)), data, text)

    def test_programs(self):
        data, warnings = basic.to_program(b"20 GOTO 30\r\n10 CLS\n")
        self.assertEqual(basic.to_text(data), [b"10 CLS", b"20 GOTO 30"])
        self.assertEqual(warnings, ["line 20 uses line 30, which does not exist"])
        self.assertEqual((data[:1], data[-4:]), (b"\xFF", b"\0\0\0\x1A"))
        self.assertEqual(basic.to_program(b"10 ON ERROR GOTO 0:REM GOTO 5")[1], [])

    # programs with a mistake, and a part of the hint. None: this one is right
    WRONG = [
        ('10 PRNT "X"', "PRNT is no word"), ("10 PCOPY 0,1", "has no PCOPY"), ("10 GOTO100", "Put a space after GOTO"),
        ("10 FORI=1 TO 9", "Put a space after FOR"), ("10 COLOR=1", "another name"), ("10 A(1)=2:LET B$=A$", None),
        ('10 TIME$="12:00":MID$(A$,2,1)="X"', None), ("10 A=(1+2", "a ) is missing"), ("10 PRINT TAB(5);1+2)", "a ( is missing"),
        ('10 PRINT ")":\' (', None), ("10 SCREEN 8", "0 to 7"), ("10 SCREEN 1\n20 LINE (0,0)-(9,9),4,BF", "color 4 is too high"),
        ("10 SCREEN 1\n20 LINE (0,0)-(9,9),3,BF:CIRCLE (9,9),9,3", None), ("10 SCREEN 1:SCREEN 4\n20 PSET (1,1),9", None),
        ("10 SCREEN 3:CIRCLE (9,FN A(1,2)),9,2", "color 2"), ("10 IF STICK(0)>100 THEN 10", "not the large numbers"),
        ("10 J=STICK(1)", "read STICK(0) first"), ("10 J=STICK(1):J=STICK(0)", None), ("10 J=STICK(1):J=STICK(I)", None),
        ("10 J=STICK(0)\n20 IF 42>J THEN 10", "not the large numbers"), ("10 J=STICK(0):IF J>0 THEN 10", None),
        ("10 J=STICK(0):J=J*50:IF J>42 THEN 10", None), ("10 A=INP(&H201)", "Use STICK"), ("10 WAIT &H3DA,8", "does not wait"),
        ('10 PLAY "C","E+"', "Write F"), ('10 PLAY "CD-E-F+"', None), ('10 PLAY A$,B$,C$,D$,E$', "four voices"),
        ('10 ON PLAY(1) GOSUB 20:PLAY ON:SOUND 440,1\n20 RETURN', "never does"), ("10 SOUND 440,1", None),
        ("10 ON ARRIVAL(1) GOSUB 20\n20 RETURN", "without ARRIVAL ON"), ("10 OBJECT 17,1=5", "1 to 16"),
        ("10 DIM OBJECT A(9,9)\n20 SCREEN 4", "SCREEN before"), ('10 DEF SEG=&HB800\n20 BLOAD "A",0', "POKE &H774"),
        ('10 DEF SEG=&HB800:POKE &H774,1:BLOAD "A",0:DEF SEG:BLOAD "B",VARPTR(A(0))', None),
        ("10 FOR I=1 TO 9", "FOR I has no NEXT"), ("10 FOR I=1 TO 9:FOR J=1 TO 2:NEXT J,I", None), ("10 NEXT K", "no FOR"),
        ("10 WHILE A\n20 WEND:WEND", "1 WHILE and 2 WEND"), ("10 DIM S(9)\n20 S=VARPTR(S(0))\n30 CLS\n40 CALL S", "right before CALL"),
        ("10 DIM S(9),T(9)\n20 S=VARPTR(S(0)):X=1:CALL S(T(0))", "X is new"), ("10 DIM S(9),T(9):X=0\n20 S=VARPTR(S(0)):X=1:CALL S(T(0))", None),
    ]

    def test_hints(self):
        for text, part in self.WRONG:
            hints = basic.to_program(text.encode())[1]
            self.assertEqual(len(hints), part is not None, (text, hints))
            if part:
                self.assertIn(part, hints[0])

    def test_mistakes(self):
        for text in (b"PRINT", b"10 CLS\n10 CLS", b"65530 CLS", b"10 GOTO 70000", b"10 A=&8",
                     b"10 A=&H12345", b"10 A=1E99", b"", b"10 " + b"A" * 300):
            with self.assertRaises(ToolError, msg=text):
                basic.to_program(text)
        whole = basic.to_program(b"10 A=1.5")[0]
        for data in (b"\xFE12", b"MZ", whole[:-5], whole[:8], whole.replace(b"A", b"\x80")):
            with self.assertRaises(ToolError, msg=data):
                basic.to_text(data)

    def test_examples_and_guide(self):
        with open(os.path.join(TOOLS, "examples", "catch.txt"), "rb") as f:
            programs = [f.read()]
        with open(os.path.join(TOOLS, "..", "docs", "basic-guide.md"), "rb") as f:
            programs += re.findall(rb"```basic\n(.*?)```", f.read(), re.S)
        self.assertGreater(len(programs), 6)
        for text in programs:
            data, warnings = basic.to_program(text)
            self.assertEqual(warnings, [])
            self.assertEqual(basic.to_text(data), text.strip().splitlines())

    def test_command_line(self):
        with tempfile.TemporaryDirectory() as d, mock.patch("sys.stdout"):
            a, b, c = (os.path.join(d, n) for n in ("a.txt", "b.bas", "c.txt"))
            with open(a, "w", encoding="utf-8", newline="") as f:
                f.write('10 PRINT "\u00e9\u2591"\r\n')
            for args in ([a, "-o", b], [b, "-o", c], [b], [a]):
                with mock.patch("sys.argv", ["basic.py", *args]):
                    basic.main()
            with open(b, "rb") as f:
                self.assertIn(b'"\x82\xB0"', f.read())
            with open(c, encoding="utf-8") as f:
                self.assertEqual(f.read(), '10 PRINT "\u00e9\u2591"\n')
            with mock.patch("sys.argv", ["basic.py", a, "-o", b]), self.assertRaises(ToolError):
                basic.main()


class BasicEditor(unittest.TestCase):
    """basiceditor.html has its own copy of basic.py; the programs must be the same."""
    @classmethod
    def setUpClass(cls):
        cls.core = page_core("basiceditor.html") + "\nconst fail = f => { try { return f(); } catch (e) { return {error: e.message}; } };"

    def js(self, body, **data):
        return run_js(self, self.core + "\nconst D = %s;" % json.dumps(data), body)

    def python(self, text):
        try:
            data, warnings = basic.to_program(text)
            return {"data": list(data), "text": [line.decode("cp437") for line in basic.to_text(data)], "warnings": warnings}
        except ToolError as e:
            return {"error": str(e)}

    def compare(self, texts):
        """All programs, one after the other, must give the same bytes, listing, warnings or error."""
        got = self.js("""return D.texts.map(t => fail(() => { const data = Basic.toProgram(t);
            return {data: Array.from(data), text: Basic.toText(data).map(Basic.toUnicode), warnings: Basic.build(t).problems.map(p => p.text)}; }));""", texts=texts)
        for text, page in zip(texts, got):
            want = self.python(text.encode("cp437"))
            if "warnings" in want:                          # the page sorts by row, basic.py by number
                want["warnings"].sort()
                page.get("warnings", []).sort()
            self.assertEqual(page, want, text)

    def test_same_programs(self):
        with open(os.path.join(TOOLS, "examples", "catch.txt"), encoding="utf-8") as f:
            texts = [f.read()]
        with open(os.path.join(TOOLS, "..", "docs", "basic-guide.md"), encoding="utf-8") as f:
            texts += re.findall(r"```basic\n(.*?)```", f.read(), re.S)
        texts += ["".join("%d %s\n" % (i * 10, t) for i, t in enumerate(Basic.REAL)), "30 GOTO 10\r\n20 GOSUB 99\r\n", '10 PRINT "\u00e9\u2591"']
        self.compare(texts)

    def test_same_mistakes(self):
        for text, page in (("10 CLS\nPRINT", None), ("10 CLS\n10 CLS", None), ("65530 CLS", None), ("10 GOTO 70000", None), ("10 A=&8", None),
                           ("10 A=&H12345", None), ("10 A=1E99", None), ("10 " + "A" * 300, None), ("10 A=1E99999999", None), ("10 A=1E99:B=1D-99999999", None)):
            got = self.js("return fail(() => Basic.toProgram(D.text));", text=text)
            self.assertEqual(got["error"], page or self.python(text.encode())["error"])

    def test_random_lines(self):
        """Lines put together from pieces, most of them nonsense that BASIC would still store."""
        dice = random.Random(7)
        pieces = list(basic.TOKENS) + [" ", " ", " ", ":", ",", ";", "(", ")", "$", "%", "!", "#", '"', '"a: b"', "'", "?", "&H1F", "&17", "&", "GO TO ", "go sub",
                                       "x", "Score.1", "AB 12", "fnA", "10", "100", " 20", "1 000", "32768", "255", "256", "1.5", ".", "1.2.3", "1E5", "2d-3", "1E", "3 E",
                                       "12345678", "0.000012", "7#", "8!", "9%", "\u00e9", "\u2592", "print", "Rem"]
        texts = []
        for _ in range(40):
            texts.append("".join("%d %s\n" % (10 * i, "".join(dice.choices(pieces, k=dice.randrange(1, 9)))) for i in range(1, 60)))
        self.compare(texts)
        numbers = ["%d%s%d" % (dice.randrange(1, 10 ** dice.randrange(1, 18)), dice.choice("ED"), dice.randrange(-36, 20)) for _ in range(600)]
        self.compare(["".join("%d A=%s\n" % (i + 1, n) for i, n in enumerate(numbers))])

    def test_saved_programs(self):
        whole = basic.to_program(b"10 A=1.5")[0]
        bad = [b"\xFE12", b"MZ", whole[:-5], whole[:8], whole.replace(b"A", b"\x80")]
        got = self.js("return D.bad.map(d => fail(() => Basic.toText(Uint8Array.from(d))));", bad=[list(d) for d in bad])
        for data, page in zip(bad, got):
            with self.assertRaises(ToolError) as e:
                basic.to_text(data)
            self.assertEqual(page, {"error": str(e.exception)})

    def test_renumber(self):
        text = """5 ON A GOTO 7, 30,99:rem goto 7
7 IF A=7 THEN 30 ELSE PRINT 7:GO SUB  30
30 'Hi 7
31 DATA 7, 30: RESTORE 30:ON ERROR GOTO 0:PRINT "GOTO 7":IF ERL=7 THEN  5
"""
        got = self.js("""return [Basic.renumber(D.text), Basic.renumber(D.text, 1000, 5), [5, 7, 30, 31, 65529].map(n => Basic.between(D.text, n)),
            fail(() => Basic.renumber("1 A=&8")), fail(() => Basic.renumber(D.text, 65520)), fail(() => Basic.renumber(""))];""", text=text)
        self.assertEqual(got[0], """10 ON A GOTO 20, 30,99:rem goto 7
20 IF A=7 THEN 30 ELSE PRINT 7:GO SUB  30
30 'Hi 7
40 DATA 7, 30: RESTORE 30:ON ERROR GOTO 0:PRINT "GOTO 7":IF ERL=20 THEN  10
""")
        self.assertTrue(got[1].startswith("1000 ON A GOTO 1005, 1010,99:"))
        self.assertEqual(got[2], [6, 17, None, 41, None])
        self.assertTrue(all("error" in x for x in got[3:]), got[3:])

    def test_editor(self):
        got = self.js("""const rows = ["10 PRINT \\"A\\":GOTO 20 'x", "  20 OBJECT 1,3=X", "PRINT", "", "30 A=&9", "40 A=\u201Chi\u201D"];
            return [rows.map(r => Basic.parts(r).map(([k, a, b]) => k + "=" + r.slice(a, b))), Basic.build(rows.join("\\n")).problems, Basic.fromUnicode("\u201Chi\u201D"),
                    Basic.read(Uint8Array.from([49, 32, 63, 0xC3, 0xA9, 13, 10, 0x1A, 0])), Basic.read(Uint8Array.from([49, 32, 63, 0x82, 13, 10])),
                    fail(() => Basic.read(Uint8Array.from([77, 90, 0, 1]))), Basic.build("").lines];""")
        self.assertEqual(got[0], [["line=10", "sign= ", "word=PRINT", "sign= ", 'string="A"', "sign=:", "word=GOTO", "sign= ", "jump=20", "sign= ", "remark='x"],
                                  ["line=  20", "sign= ", "own=OBJECT", "sign= ", "number=1", "sign=,", "number=3", "sign==", "name=X"], ["wrong=PRINT"], [],
                                  ["line=30", "sign= ", "name=A", "sign==", "wrong=&9"], ["line=40", "sign= ", "name=A", "sign==", "string=\u201chi\u201d"]])
        self.assertEqual([(p["row"], p["bad"]) for p in got[1]], [(3, True), (5, True)])
        self.assertEqual(got[2:5], ['"hi"', "1 ?\u00e9\n", "1 ?\u00e9\n"])
        self.assertIn("error", got[5])
        self.assertEqual(got[6], 0)

    def test_parts_from_elsewhere(self):
        """The disk engine is the Disk Builder's, and the examples are those of the guide."""
        with open(os.path.join(TOOLS, "basiceditor.html"), encoding="utf-8") as f:
            page = f.read()
        self.assertEqual(re.search(r'<script id="disk-core">(.*?)</script>', page, re.S).group(1), page_core("diskbuilder.html"))
        with open(os.path.join(TOOLS, "examples", "catch.txt"), encoding="utf-8") as f:
            known = [f.read()]
        for game in ("wallball.txt", "dragon.txt", "swarm.txt", "reef.txt"):
            with open(os.path.join(TOOLS, "examples", game), encoding="utf-8") as f:
                known += [f.read()]
        with open(os.path.join(TOOLS, "..", "docs", "basic-guide.md"), encoding="utf-8") as f:
            known += re.findall(r"```basic\n(.*?)```", f.read(), re.S)
        examples = dict(re.findall(r'<script type="text/plain" id="ex-(\w+)">\n(.*?)</script>', page, re.S))
        self.assertEqual(set(examples), set(re.findall(r'<option value="(\w+)">', page)))
        for name, text in examples.items():
            self.assertIn(text, known, name)
        with open(os.path.join(TOOLS, "examples", "swarm.json"), encoding="utf-8") as f:
            sprites = run_js(self, page_core("spriteeditor.html"), "return Array.from(Mindset.toSprites(Mindset.parse(%s), 10));" % f.read())
        self.assertEqual(base64.b64decode(re.search(r'id="SWARM.SPR">(.*?)<', page)[1]), bytes(sprites))
        self.assertIn(f"DIM S({(len(sprites) - 7) // 2 - 1})", examples["swarm"])
        with open(os.path.join(TOOLS, "examples", "reef-level.json"), encoding="utf-8") as f, \
                open(os.path.join(TOOLS, "examples", "reef.json"), encoding="utf-8") as g:
            level, words = run_js(self, page_core("leveleditor.html"), """const v = Mindset.parse(%s), s = Mindset.parseSprite(%s, v.palette),
                r = Mindset.toScroller(v, s, 6, 128, 24); return [Array.from(r.file), r.words];""" % (json.dumps(f.read()), json.dumps(g.read())))
        self.assertEqual(base64.b64decode(re.search(r'id="REEF.LVL">(.*?)<', page)[1]), bytes(level))
        self.assertIn(f"DIM S({words - 1})", examples["reef"])

    def test_same_hints(self):
        """The list of mistakes is that of basic.py, also for damaged programs."""
        programs = [text for text, _ in Basic.WRONG]
        for name in ("catch", "wallball", "dragon", "swarm", "reef"):
            with open(os.path.join(TOOLS, "examples", name + ".txt"), encoding="utf-8") as f:
                programs.append(f.read())
        lines = [line.split(" ", 1)[1] for text in programs for line in text.splitlines()]
        pick = random.Random(5)
        for _ in range(2000):
            some = [pick.choice(lines) for _ in range(pick.randrange(1, 9))]
            for _ in range(pick.randrange(3)):          # something is lost, or stands somewhere else
                i = pick.randrange(len(some))
                a, b = sorted(pick.randrange(len(some[i]) + 1) for _ in range(2))
                some[i] = some[i][:a] + pick.choice(["", " ", some[i][a:b] * 2, pick.choice(lines)[:9]]) + some[i][b:]
            programs.append("".join(f"{10 * n} {line}\n" for n, line in enumerate(some, 1)))
        want = []
        for text in programs:
            try:
                want.append(basic.to_program(text.encode())[1])
            except ToolError:
                want.append(None)
        got = self.js("return %s.map(t => { const b = Basic.build(t); return b.data && b.problems.map(p => p.text); });" % json.dumps(programs))
        self.assertGreater(sum(len(w) for w in want if w), 2000)
        for text, a, b in zip(programs, want, got):
            self.assertEqual(a, b, text)


class GameLoader(unittest.TestCase):
    def disk(self):
        """A made-up game disk: a boot sector, other sectors and a second track."""
        image = b"".join(bytes([n % 251]) * 512 for n in range(1, 721))
        return image, imd.encode(image, imd.header("test"))

    @unittest.skipUnless(shutil.which("yasm") or shutil.which("nasm"), "needs yasm or nasm")
    def test_program_matches_its_source(self):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "l.bin")
            for name, program in (("pcload", gameloader.PROGRAM), ("pcgame", gameloader.DOS_PROGRAM)):
                subprocess.run([shutil.which("yasm") or shutil.which("nasm"), "-f", "bin",
                                os.path.join(TOOLS, "examples", name + ".asm"), "-o", out], check=True)
                with open(out, "rb") as f:
                    self.assertEqual(f.read(), program, name)

    def test_dos_program(self):
        with tempfile.TemporaryDirectory() as d:
            for name, good in (("PCGAME.COM", True), ("pcgame.exe", False)):
                out = os.path.join(d, name)
                done = subprocess.run([sys.executable, os.path.join(TOOLS, "gameloader.py"), "dos", out], capture_output=True, text=True)
                self.assertEqual((done.returncode == 0, os.path.exists(out)), (good, good), done.stderr)
            with open(os.path.join(d, "PCGAME.COM"), "rb") as f:
                self.assertEqual(f.read(), gameloader.DOS_PROGRAM)

    def test_program_is_a_boot_sector(self):
        for ask, sector in ((True, 1), (False, 77)):
            code = gameloader.program(ask, sector)
            self.assertEqual((len(code), code[-2:], code[506]), (512, b"\x55\xAA", ask))
            self.assertEqual(struct.unpack_from("<H", code, 508)[0], sector)

    def test_patch_changes_only_the_first_track(self):
        image, disk = self.disk()
        before, after = list(imd.tracks(disk)), list(imd.tracks(gameloader.patch(disk)))
        self.assertEqual(before[1:], after[1:])
        old, new = before[0][3], after[0][3]
        self.assertEqual(new[1], gameloader.program(ask=False, sector=77))
        self.assertEqual(new[77], image[:512])
        self.assertEqual({n: d for n, d in new.items() if n not in (1, 77)},
                         {n: d for n, d in old.items() if n != 1})
        with self.assertRaises(ToolError):
            gameloader.patch(gameloader.patch(disk))

    def test_command_line(self):
        def make(*args):
            return subprocess.run([sys.executable, os.path.join(TOOLS, "gameloader.py"), *args],
                                  capture_output=True, text=True).returncode
        with tempfile.TemporaryDirectory() as d:
            game, out = os.path.join(d, "g.img"), os.path.join(d, "o.imd")
            with open(game, "wb") as f:
                f.write(self.disk()[0])
            self.assertEqual(make("patch", game, "-o", out), 0)
            with open(out, "rb") as f:
                self.assertEqual(f.read(3), b"IMD")
            self.assertNotEqual(make("patch", game, "-o", out), 0)       # exists
            self.assertNotEqual(make("patch", game, "-o", os.path.join(d, "o.img")), 0)
            for name, size in (("l.img", 368640), ("l.bin", 0x4000)):
                self.assertEqual(make("boot", os.path.join(d, name)), 0)
                self.assertEqual(os.path.getsize(os.path.join(d, name)), size)


class PcChecker(unittest.TestCase):
    def check(self, code):
        scan = pccheck.check_program(bytes.fromhex(code), "T.COM")
        return scan.verdict(), set(scan.sure)

    def test_programs(self):
        end = " B8004C CD21"
        for code, verdict, rules in (
                ("B409 BA0002 CD21" + end, "nothing found against it", set()),
                ("B80F25 BA0002 CD21" + end, "needs help: try it with PCGAME", {"keyboard"}),
                ("31C0 8ED8 C70634000002" + end, "needs help: try it with PCGAME", {"hardware"}),
                ("31C0 8EC0 BF3C00 AB" + end, "needs help: try it with PCGAME", {"keyboard"}),
                ("B80C25 BA0002 CD21" + end, "runs with limits", {"serial"}),
                ("BA0102 EC" + end, "runs with limits", {"joystick"}),
                ("BADA03 EC" + end, "nothing found against it", {"retrace"}),
                ("B80F25 BA0002 CD21 BAF203 B01C EE" + end, "probably does not run", {"keyboard", "floppy"}),
                ("B005 E60A 28C0 E60C B049 E60B" + end, "nothing found against it", {"sound"}),       # DMA channel 1
                ("B006 E60A 28C0 E60C B046 E60B" + end, "probably does not run", {"floppy"}),         # channel 2
                ("BAF203 B01C EE" + end, "probably does not run", {"floppy"}),
                ("B80825 BA0002 CD21 B020 E620" + end, "runs with limits", {"timer"}),
                ("B81300 CD10" + end, "runs with limits", {"mode"}),
                ("B430 CD21 3D031E" + end, "probably does not run", {"version"}),
                ("B430 CD21 86C4 3D0A03" + end, "probably does not run", {"version"}),
                ("B430 CD21 3D0400" + end, "probably does not run", {"version"}),
                ("B430 CD21 86C4 3D0002" + end, "nothing found against it", set()),
                ("B430 CD21 3C03" + end, "nothing found against it", set()),
                ("B80012 CD2F" + end, "probably does not run", {"int2f"}),
                ("B82F35 CD21 B80012 CD2F" + end, "nothing found against it", set()),
                ("BE00F6 B800F6 EA000000F6", "probably does not run", {"rombasic"}),
                ("B003 B400 CDEF" + end, "made for the Mindset, or knows it", set())):
            with self.subTest(code=code):
                self.assertEqual(self.check(code), (verdict, rules))

    def test_unknown_registers_are_not_guessed(self):
        self.assertEqual(self.check("B80F25 E80000 CD21 C3")[1], set())
        self.assertEqual(self.check("8B160002 EC C3")[1], set())

    def test_com_made_from_an_exe(self):
        exe = bytearray(32) + bytes.fromhex("B430 CD21 3D031E B8004C CD21")
        struct.pack_into("<12H", exe, 2, len(exe), 1, 0, 2, 0, 0xFFFF, 0, 256, 0, 0, 0, 28)
        exe[:2] = b"MZ"
        scan = pccheck.check_program(b"\xE9\0\0Converted\0\0\0\0" + bytes(exe), "T.COM")
        self.assertEqual(set(scan.sure), {"version"})

    def exe(self, code, least=0):
        head = bytearray(32)
        struct.pack_into("<2s12H", head, 0, b"MZ", (32 + len(code)) % 512, -(-(32 + len(code)) // 512), 0,
                         2, least, 0xFFFF, 0, 256, 0, 0, 0, 28)
        return bytes(head) + code

    def test_memory(self):
        end = bytes.fromhex("B8004C CD21")
        for kb, verdict in ((100, "nothing found against it"), (300, "runs with limits"),
                            (600, "probably does not run")):
            scan = pccheck.check_program(self.exe(end, kb * 64), "T.EXE")
            self.assertEqual(scan.verdict(), verdict)

    def test_other_processors_and_systems(self):
        end = "B8004C CD21"
        self.assertEqual(self.check("90 0F01E0" + end), ("may not run", set()))
        self.assertEqual(self.check("90 66B800000000" + end)[0], "may not run")
        self.assertEqual(self.check("54 58 0F01E0" + end)[1], {"cputest"})     # looks at the processor
        new = bytearray(self.exe(bytes(96)))
        struct.pack_into("<I", new, 60, 64)
        for mark, rule in ((b"NE", {"windows"}), (b"PE\0\0", {"windows"}), (b"LE", {"protected"})):
            new[64:68] = mark.ljust(4, b"\0")
            self.assertEqual(pccheck.other_system(bytes(new)), *rule)

    def test_gem_is_not_the_mindset(self):
        self.assertEqual(self.check("B97304 CDEF B8004C CD21"), ("probably does not run", {"gem"}))

    def test_own_text(self):
        scan = pccheck.check_program(b"\xC3\0This program requires DOS 3.0 or later\0", "T.COM")
        self.assertEqual((scan.verdict(), len(scan.says)), ("may not run", 1))

    def test_packed_programs(self):
        noise = random.Random(1).randbytes(4000)
        scan = pccheck.check_program(b"\xE9\0\0\xC3" + noise, "T.COM")
        self.assertEqual(scan.verdict(), "cannot tell, it is packed")
        self.assertIn("unknown packer", scan.lines()[-1])
        plain = pccheck.check_program(b"\xE9\0\0\xC3" + b"plain text " * 400, "T.COM")
        self.assertEqual(plain.verdict(), "nothing found against it")

    def test_our_programs_know_the_mindset(self):
        self.assertTrue(pccheck.check_program(hwtest.PROGRAM, "H.COM").mindset)

    def test_disks(self):
        disk = makedisk.create([("a.com", b"\xC3", 0), ("b.txt", b"x", 0)])
        self.assertEqual([n for n, _ in pccheck.programs(disk)], ["A.COM"])
        game = bytes.fromhex("31C0 8ED8 C7063C000002 EBFE").ljust(512, b"\0") + bytes(368640 - 512)
        self.assertIsNone(pccheck.programs(game))
        for image in (game, imd.encode(game, imd.header("test"))):
            scan = pccheck.check_boot_disk(image)
            self.assertIn("keyboard", scan.sure)
            self.assertIn("try gameloader.py", scan.verdict(own_disk=True))
        with self.assertRaises(ToolError):
            pccheck.check_boot_disk(bytes([0xF6]) * 368640)


class CheckerPage(unittest.TestCase):
    """pcchecker.html has its own copy of pccheck.py; the answers must be the same."""
    @classmethod
    def setUpClass(cls):
        cls.core = page_core("pcchecker.html")

    def compare(self, files):
        """files: [(name, contents)]. An empty name is a disk that starts itself."""
        def answer(name, data):
            try:
                scan = pccheck.check_program(data, name) if name else pccheck.check_boot_disk(data)
                return [scan.verdict(not name), scan.lines(True), scan.lines()]
            except ToolError:
                return "error"
        got = run_js(self, self.core + "\nconst D = %s;" % json.dumps([[n, d.hex()] for n, d in files]), """return D.map(([name, hex]) => {
            const data = Uint8Array.from(hex.match(/../g) || [], h => parseInt(h, 16));
            try { const s = name ? Check.program(data, name) : Check.bootDisk(data); return [s.verdict(!name), s.lines(true), s.lines()]; }
            catch (e) { return e.constructor === Error ? "error" : "crash: " + e; } });""")
        for (name, data), page in zip(files, got):
            self.assertEqual(page, answer(name, data), (name, data[:80].hex()))

    def test_same_parts(self):
        with open(os.path.join(TOOLS, "pcchecker.html"), encoding="utf-8") as f:
            page = f.read()
        disk = re.search(r'<script id="disk-core">(.*?)</script>', page, re.S).group(1)
        self.assertEqual(disk, page_core("diskbuilder.html"))
        got = run_js(self, self.core, "return Check.RULES;")
        self.assertEqual({k: tuple(v) for k, v in got.items()}, pccheck.RULES)
        place = re.search(r"const PLACE = (\{.*?\});", page, re.S).group(1)
        for rule in re.findall(r'"(\w+)"[,\]]', place):
            self.assertIn(rule, pccheck.RULES)
        with open(os.path.join(TOOLS, "..", "docs", "pc-compatibility.md"), encoding="utf-8") as f:
            heads = [re.sub(r"[^a-z0-9 -]", "", h.lower()).replace(" ", "-") for h in re.findall(r"^#+ (.+)$", f.read(), re.M)]
        for anchor in re.findall(r'"?([\w-]+)"?: \[', place):
            self.assertIn(anchor, heads)

    def test_every_byte(self):
        """Every instruction, also with a prefix, in front of a call that shows what became of the registers."""
        dice, files = random.Random(3), []
        for op in range(256):
            for before in ("", "26", "F3"):
                tail = dice.randbytes(3)
                files.append(("A.COM", bytes.fromhex("B80F25 BA0102 %s%02X" % (before, op)) + tail + bytes.fromhex("90909090 CD21 EC B8004C CD21")))
        self.compare(files)

    def test_random_code(self):
        dice, pieces = random.Random(4), [bytes.fromhex(h) for h in (
            "B80F25 B80825 B80C25 B80A25 B430 B82F35 B80012 B81300 BA0102 BADA03 BAF203 BAD403 BA8803 B020 B006 CD21 CD10 CD2F CD33 CD67 CDEF CDEE EC EE E620 E643 E440 E621 E60A "
            "E60B E60C 31C0 8ED8 8EC0 BF3C00 AB C70634000002 A33C00 86C4 3D031E 3C03 3D0A03 750A 7405 E80300 EB02 C3 50 58 53 5B 5458 9C 509D 0F01E0 66B80000 B97304 BE00F6 B800F6 "
            "EA000000F6 D9C0 DBE3 2EFFA70001 FFA71001 A30002 A10002 43 4A 81C20100 83EA01 87D0 C51E0002 B8004C").split()]
        files = [("A.COM", b"".join(dice.choices(pieces, k=dice.randrange(5, 120)))) for _ in range(300)]
        files += [("A.COM", dice.randbytes(dice.randrange(1, 3000))) for _ in range(40)]
        self.compare(files)

    def test_files(self):
        dice, packs = random.Random(5), Unpack()
        code = bytes.fromhex("B80F25 CD21 B430 CD21 3D031E B8004C CD21")
        exe = PcChecker().exe
        new = [bytearray(exe(bytes(200) + b"Not enough memory to load program"[:k])) for k in (0, 40)]
        files = [("A.EXE", exe(code)), ("A.EXE", exe(code, 300 * 64)), ("A.EXE", exe(code, 600 * 64)), ("A.EXE", packs.exepack()), ("A.EXE", packs.lzexe()),
                 ("A.EXE", packs.exepack() + b"behind"), ("A.COM", b"\xE9\0\0Converted\0\0\0\0" + exe(code)), ("A.COM", hwtest.PROGRAM), ("A.COM", accuracy.PROGRAM),
                 ("A.COM", b"\xE9\0\0\xC3" + dice.randbytes(4000)), ("A.COM", b"\xE9\0\0\xC3" + b"plain text " * 400), ("A.COM", b"\xC3 PKLITE Copr."), ("A.EXE", exe(code + b"DOS/4G")),
                 ("A.COM", b"\xC3\0This program requires DOS 3.0 or later\0You must have a 286\0 needs EGA \0MS DOS Version 4.01\0"), ("A.COM", b""), ("A.EXE", b"MZ"), ("A.TXT", b"abc")]
        for mark in (b"NE", b"LE", b"PE\0\0", b"LX"):
            for n in new:
                struct.pack_into("<I", n, 60, 100)
                n[100:104] = mark.ljust(4, b"\0")
                files.append(("A.EXE", bytes(n)))
        for good in (packs.exepack(), packs.lzexe(), exe(code)):         # damaged ones
            for _ in range(40):
                bad = bytearray(good[:dice.choice((len(good), dice.randrange(1, len(good))))])
                for _ in range(dice.randrange(1, 4)):
                    bad[dice.randrange(len(bad))] = dice.randrange(256)
                files.append(("A.EXE", bytes(bad)))
        self.compare(files)

    def test_disks_that_start_themselves(self):
        game = bytes.fromhex("31C0 8ED8 C7063C000002 BA0102 EC EBFE").ljust(512, b"\0") + bytes(163840 - 512)
        whole = imd.encode(game, imd.header("test"))
        self.compare([("", game), ("", whole), ("", whole[:-300]), ("", bytes([0xF6]) * 163840)])


class DiskCheckerPage(unittest.TestCase):
    """diskchecker.html has its own copy of diskcheck.py; the reports and disks must be the same."""
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(TOOLS, "diskchecker.html"), encoding="utf-8") as f:
            cls.disk = re.search(r'<script id="disk-core">(.*?)</script>', f.read(), re.S).group(1)
        cls.core = cls.disk + page_core("diskchecker.html")

    def compare(self, images, jobs):
        """images: {name: contents}; jobs: [(command, names)]"""
        def answer(what, names):
            text, error, data = io.StringIO(), "", None
            with contextlib.redirect_stdout(text):
                try:
                    if what == "merge":
                        diskcheck.merge(names, "out.imd", True)
                        with open("out.imd", "rb") as f:
                            data = f.read().split(b"\r\n", 1)[1].hex()         # without the time
                    elif what == "recover":
                        diskcheck.recover(names[0], None)
                    else:
                        getattr(diskcheck, what)(*names)
                except ToolError as e:
                    error = str(e)
            lines = text.getvalue().splitlines()
            return [lines[:-1] if what == "recover" and not error else lines, error, data]
        before = os.getcwd()
        with tempfile.TemporaryDirectory() as d:
            os.chdir(d)
            try:
                for name, data in images.items():
                    with open(name, "wb") as f:
                        f.write(data)
                want = [answer(*job) for job in jobs]
            finally:
                os.chdir(before)
        got = run_js(self, self.core + "\nconst D = %s;" % json.dumps({"images": {n: d.hex() for n, d in images.items()}, "jobs": jobs}), """
            const c = {};
            for (const n in D.images) c[n] = Uint8Array.from(D.images[n].match(/../g) || [], h => parseInt(h, 16));
            return D.jobs.map(([what, names]) => { try {
                const i = names.map(n => new Floppy.Image(c[n], n));
                if (what === "merge") { const r = Floppy.merge(i, new Date(), "out.imd"); return [r.lines, "", Array.from(r.data.subarray(r.data.indexOf(10) + 1), b => b.toString(16).padStart(2, "0")).join("")]; }
                return [(what === "check" ? Floppy.check(i[0]) : what === "recover" ? Floppy.recover(i[0]) : Floppy.compare(...i)).lines, "", null];
            } catch (e) { return e.constructor === Error ? [e.lines || [], e.message, null] : ["crash: " + e]; } });""")
        for job, page, tool in zip(jobs, got, want):
            self.assertEqual(page, tool, job)

    def test_same_disk_engine(self):
        self.assertEqual(self.disk, page_core("diskbuilder.html"))

    def test_same_reports(self):
        dice, disk = random.Random(6), makedisk.Disk(DiskCheck.IMG)
        disk.delete("A.COM")
        disk.link(disk.free()[-3:])
        disk.save_fat()
        good, images, jobs = [DiskCheck.IMG, disk.image()], {}, []
        good += [imd.encode(i, imd.header("x")) for i in good]
        for i in range(70):
            bad = bytearray(good[i % 4])
            for _ in range((0, 1, 20, 200)[i // 4 % 4]):
                bad[dice.randrange(dice.choice((60, 7000)))] = dice.randrange(256)
            if i % 7 == 0:
                bad[9216:9728] = b"-=[BAD SECTOR]=-" * 32
            if i % 9 == 0:
                bad = bad[:dice.randrange(1, len(bad))]
            images["i%d" % i] = bytes(bad)
            jobs += [("check", ["i%d" % i]), ("recover", ["i%d" % i])]
            if i % 5 == 0 and i:
                jobs += [("compare", ["i%d" % (i - 4), "i%d" % i]), ("merge", ["i%d" % (i - 4), "i%d" % i])]
        images.update(empty=b"", other=b"SCP" + bytes(99), zeros=bytes(368640), short=DiskCheck.IMG[:200000])
        jobs += [(what, [n]) for n in ("empty", "other", "zeros", "short") for what in ("check", "recover")]
        self.compare(images, jobs)

    def test_same_merged_disks(self):
        dice, images = random.Random(7), {}
        tracks = list(imd.records(imd.encode(DiskCheck.IMG, imd.header("x"))))
        tracks.append(imd.Track(5, 40, 0, 512, [imd.Sector(144, 9, 1, 3, dice.randbytes(512))]))      # protection
        for n in "abc":
            images[n] = imd.header("x") + b"\x1A" + b"".join(
                imd.pack(t._replace(sectors=[s._replace(kind=0, data=None) if dice.random() < .1 else s for s in t.sectors]))
                for t in tracks if dice.random() < .9)
        images["raw"], images["new"] = DiskCheck.IMG, DiskCheck.IMG[:9216] + b"?" + DiskCheck.IMG[9217:]
        self.compare(images, [("merge", ["a", "b"]), ("merge", ["a", "b", "c"]), ("merge", ["c", "raw"]), ("merge", ["raw", "new"]),
                              ("compare", ["a", "b"]), ("compare", ["raw", "new"]), ("compare", ["raw", "raw"])])

    def test_zip(self):
        got = run_js(self, self.core + "\nconst D = %s;" % json.dumps(DiskCheck.IMG.hex()), """
            const r = Floppy.recover(new Floppy.Image(Uint8Array.from(D.match(/../g), h => parseInt(h, 16)), "x"));
            return Array.from(Mindset.zip(r.ready));""")
        with zipfile.ZipFile(io.BytesIO(bytes(got))) as z:
            self.assertIsNone(z.testzip())
            self.assertEqual({n: z.read(n) for n in z.namelist()}, {"files/" + n.upper(): d for n, d, _ in DiskCheck.FILES})


class GameLoaderPage(unittest.TestCase):
    """gameloader.html has its own copy of gameloader.py; the disks must be the same."""
    def test_same_disks(self):
        with open(os.path.join(TOOLS, "gameloader.html"), encoding="utf-8") as f:
            engine = re.search(r'<script id="disk-core">(.*?)</script>', f.read(), re.S).group(1)
        self.assertEqual(engine, page_core("diskbuilder.html"))
        dice, when = random.Random(8), (2020, 1, 2, 3, 4, 5, 3, 2, 0)
        image, disk = GameLoader().disk()
        disks = [image, disk, gameloader.patch(disk), image[:163840], b"", b"IMD ", b"IMD x\x1A", image[:99], disk[:-1], image[:512] * 2400]
        for _ in range(60):
            bad = bytearray(disk)
            for _ in range(dice.randrange(1, 4)):
                bad[dice.randrange(dice.choice((60, len(bad))))] = dice.randrange(256)
            disks.append(bytes(bad))

        def patch(data):
            try:
                return zlib.crc32(gameloader.patch(data if imd.is_imd(data) else imd.encode(data, imd.header("PC game disk", when))))
            except ToolError as e:
                return str(e).split(" (160")[0]
        got = run_js(self, engine + page_core("gameloader.html") + "\nconst D = %s;" % json.dumps([d.hex() for d in disks]), """
            const T = Array.from({length: 256}, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? n >>> 1 ^ 0xEDB88320 : n >>> 1; return n; });
            const crc = d => { let c = -1; for (const b of d) c = T[(c ^ b) & 255] ^ c >>> 8; return ~c >>> 0; };
            return [[Loader.disk(), Loader.cartridge(), Loader.dos()].map(crc), D.map(h => { const d = Uint8Array.from(h.match(/../g) || [], x => parseInt(x, 16));
                Loader.hints(d);
                try { return crc(Loader.patch(d, new Date(2020, 0, 2, 3, 4, 5))); } catch (e) { return e.constructor === Error ? e.message : "crash: " + e; } })];""")
        self.assertEqual(got[0], [zlib.crc32(gameloader.program() + bytes([imd.FILL]) * (368640 - 512)), zlib.crc32(makecart.build(gameloader.program())),
                                  zlib.crc32(gameloader.DOS_PROGRAM)])
        self.assertEqual(got[1], [patch(d) for d in disks])


class BasicGame(unittest.TestCase):
    """The steps of a BASIC tutorial, one after the other, are the finished game in tools/examples."""
    def check(self, guide, example, steps):
        with open(os.path.join(TOOLS, "..", "docs", guide), encoding="utf-8") as f:
            blocks = re.findall(r"```basic\n(.*?)```", f.read(), re.S)
        lines = {}
        for block in blocks[:steps]:
            for line in block.splitlines():
                number = int(line.split()[0])
                self.assertNotIn(number, lines)                         # nothing has to be replaced
                lines[number] = line
            text = "".join(lines[n] + "\n" for n in sorted(lines))
            self.assertEqual(basic.to_program(text.encode())[1], [])     # no jump to a line of a later step
        with open(os.path.join(TOOLS, "examples", example), encoding="utf-8") as f:
            self.assertEqual(text, f.read())
        return lines, blocks[steps:]

    def test_first(self):
        lines, ideas = self.check("basic-game.md", "wallball.txt", 5)
        lines.update((int(line.split()[0]), line) for line in ideas[0].splitlines())
        self.assertEqual(basic.to_program("\n".join(lines.values()).encode())[1], [])

    def test_second(self):
        lines, _ = self.check("second-basic-game.md", "dragon.txt", 6)
        rows = [line.split('"')[1] for n, line in sorted(lines.items()) if 2000 < n < 2600 and "DATA" in line]
        sizes = [(int(w), int(h)) for w, h in re.findall(r"W=(\d+):H=(\d+)", "".join(lines.values()))]
        for (width, height), pictures in zip(sizes, (2, 2, 1)):          # every picture has the size that GET takes
            for row in rows[:height * pictures]:
                self.assertRegex(row, r"^[.123]{%d}$" % width)
            del rows[:height * pictures]
        self.assertEqual(rows, [])

    def test_third(self):
        self.check("third-basic-game.md", "swarm.txt", 6)

    def test_fourth(self):
        lines, _ = self.check("fourth-basic-game.md", "reef.txt", 6)
        things = [int(n) for line in sorted(k for k in lines if k > 2005) for n in lines[line].split("DATA ")[1].split(",")]
        things = [tuple(things[i:i + 3]) for i in range(0, len(things), 3)]
        self.assertIn(f"2005 DATA {len(things)}", lines.values())
        self.assertEqual(things, sorted(things, key=lambda t: t[0]))         # the game takes them one after the other
        with open(os.path.join(TOOLS, "examples", "reef-level.json"), encoding="utf-8") as f:
            level = json.load(f)
        self.assertEqual((level["width"] * level["tile"] - 320, "485 IF T(1,0)=1728 THEN 900"), (1728, lines[485]))
        solid = lambda x, y: level["types"][int(level["map"][y // 16][x // 16 * 2:x // 16 * 2 + 2], 16)] == 1
        for column, y, picture in things:
            near = sum(1 for c, _, p in things if p and column <= c <= column + 20)
            self.assertLessEqual(near, 5)                                    # there are five sprites for them
            x = column * 16 - (0 if picture else 256)
            self.assertFalse(any(solid(x + i, y + j) for i in (0, 15) for j in (0, 15)), (column, y))


class BasicCookbook(unittest.TestCase):
    def test_games(self):
        files = dict(cookdisk.game_files())
        self.assertEqual(sorted(files), ["CATCH.BAS", "DRAGON.BAS", "GAMES.TXT", "MENU.BAS", "REEF.BAS", "REEF.LVL", "SWARM.BAS", "SWARM.SPR", "WALLBALL.BAS"])
        listing = lambda name: b"\n".join(basic.to_text(files[name])).decode()
        self.assertIn("MINDSET BASIC GAMES", listing("MENU.BAS"))
        self.assertIn("1010 DATA 5\n", listing("MENU.BAS"))
        for name in ("CATCH", "WALLBALL", "DRAGON", "SWARM", "REEF"):
            self.assertIn(f"DATA {name},", listing("MENU.BAS"))
            text = listing(name + ".BAS")
            self.assertTrue(text.rstrip().endswith('RUN "MENU"'), name)
            self.assertNotRegex(re.sub(r'"[^"\n]*"?|\'.*', "", text), r"\bEND\b", name)
        self.assertIn(f"S({(len(files['SWARM.SPR']) - 7) // 2 - 1})", listing("SWARM.BAS"))
        self.assertTrue(all(len(line) < 80 for line in cookdisk.GAMES_README.splitlines()))
        disk = {e[0]: e[3] for e in makedisk.Disk(bytearray(cookdisk.basic_image(list(files.items())))).walk()}
        self.assertEqual(disk, files)

    def test_disk(self):
        with tempfile.TemporaryDirectory() as d, mock.patch("sys.stdout"):
            path = os.path.join(d, "b.img")
            with mock.patch("sys.argv", ["cookdisk.py", "--basic", path]):
                cookdisk.main()
                with self.assertRaises(ToolError):
                    cookdisk.main()                             # never replaces a file unasked
            with open(path, "rb") as f:
                files = {e[0]: e[3] for e in makedisk.Disk(f.read()).walk()}
        self.assertEqual(files.pop("COOKBOOK.TXT").decode().replace("\r\n", "\n"), cookdisk.BASIC_README)
        listing = lambda data: b"\n".join(basic.to_text(data)).decode()
        menu = listing(files.pop("MENU.BAS"))
        listed = re.findall(r'^10[2-9]\d DATA (\w+),"(.*)"|^11\d\d DATA (\w+),"(.*)"', menu, re.M)
        listed = {(a or c) + ".BAS": b or d for a, b, c, d in listed}
        self.assertEqual(set(listed), set(files))
        self.assertIn(f"1010 DATA {len(files)}\n", menu)
        self.assertLess(len(files), 17)                         # lines 3 to 18 of the menu
        for name, program in files.items():
            text = listing(program)
            self.assertTrue(text.rstrip().endswith('RUN "MENU"'), name)
            code = re.sub(r'"[^"\n]*"?|\'.*', "", text)
            self.assertNotRegex(code, r"\bEND\b", name)         # every way out leads to the menu
        self.assertIn('ESC ENDS"', listing(files["EFFECTS.BAS"]))
        self.assertTrue(all(len(line) < 80 for line in cookdisk.BASIC_README.splitlines()))

    def test_music_guide(self):
        with open(os.path.join(TOOLS, "..", "docs", "music-guide.md"), encoding="utf-8") as f:
            for text in re.findall(r"```basic\n(.*?)```", f.read(), re.S):
                self.assertEqual(basic.to_program(text.encode())[1], [], text)

    def test_programs(self):
        with open(os.path.join(TOOLS, "..", "docs", "basic-cookbook.md"), encoding="utf-8") as f:
            programs = re.findall(r"```basic\n(.*?)```", f.read(), re.S)
        self.assertGreater(len(programs), 10)
        for text in programs:
            self.assertEqual(basic.to_program(text.encode())[1], [], text)
            numbers = [int(line.split()[0]) for line in text.splitlines()]
            self.assertEqual(numbers, sorted(set(numbers)))


class Unpack(unittest.TestCase):
    CODE = bytes.fromhex("B80F25 CD21 B8004C CD21")

    def file(self, image, ip, cs):
        head = bytearray(32)
        struct.pack_into("<2s13H", head, 0, b"MZ", (32 + len(image)) % 512, -(-(32 + len(image)) // 512),
                         0, 2, 64, 0xFFFF, 0, 256, 0, ip, cs, 28, 0)
        return bytes(head) + image

    def exepack(self):
        """32 bytes: the program, then 20 zeros, with one address to correct at 10."""
        packed = self.CODE.ljust(12, b"\x90") + b"\0" + struct.pack("<HB", 20, 0xB1)
        packed = packed.ljust(16, b"\xFF")
        stub = struct.pack("<8H", 0, 0, 0, 0, 128, 2, 2, 1) + b"RB" + b"Packed file is corrupt"
        return self.file(packed + stub + struct.pack("<2H", 1, 10) + bytes(30), 18, 1)

    def lzexe(self, version=b"LZ91"):
        """The same program: 12 plain bytes, the zeros as one plain and copies, then the end."""
        plain = self.CODE.ljust(12, b"\x90") + b"\0"
        bits, items = [], []
        for b in plain:
            bits, items = bits + [1], items + [(len(bits) + 1, bytes([b]))]
        bits += [0, 1]
        items.append((len(bits), bytes([0xFF, 0xF8, 18])))       # copy 19 from 1 back
        bits += [0, 1]
        items.append((len(bits), bytes([0xFF, 0xF8, 0])))        # the end
        out, used, fetched = bytearray(), 0, 0
        bits += [0] * (-len(bits) % 16 + 16)
        word = lambda k: struct.pack("<H", sum(b << i for i, b in enumerate(bits[k * 16:k * 16 + 16])))
        out += word(0)
        fetched = 1
        for upto, data in items:                 # the next word is read as soon as 16 bits are used up
            while upto >= fetched * 16:
                out += word(fetched)
                fetched += 1
            out += data
        out = bytes(out).ljust(32, b"\0")
        stub = struct.pack("<7H", 0, 0, 128, 2, len(out) // 16, 0, 0)
        stub = stub.ljust(0x158, b"\x90") + b"\x0A" + b"\0\1\0"
        file = bytearray(self.file(out + stub + bytes(16), 14, len(out) // 16))
        file[28:32] = version
        return bytes(file)

    def test_unpack(self):
        for packed, who in ((self.exepack(), "EXEPACK"), (self.lzexe(), "LZEXE")):
            with self.subTest(who=who):
                self.assertEqual(unpack.packer(packed), who)
                new = unpack.Exe(unpack.unpack(packed))
                self.assertEqual(new.image, self.CODE.ljust(12, b"\x90") + bytes(20))
                self.assertEqual((new.nrel, new.ip, new.cs, new.sp, new.ss), (1, 0, 0, 128, 2))
                self.assertEqual(struct.unpack_from("<2H", new.head, new.table), (10, 0))
                self.assertGreaterEqual(new.memory, unpack.Exe(packed).memory - 16)
                scan = pccheck.check_program(packed, "T.EXE")
                self.assertEqual((scan.verdict(), scan.opened), ("needs help: try it with PCGAME", True))

    def test_refuses(self):
        plain = self.file(self.CODE, 0, 0)
        for data in (plain, b"\xC3", self.exepack()[:60], plain[:28] + b"PKLITE" + plain[34:] + bytes(9)):
            with self.assertRaises(ToolError):
                unpack.unpack(data)
        text = plain + b"Packed file is corrupt"                 # LINK.EXE only knows the words
        self.assertIsNone(unpack.packer(text))


class HangFinderPage(unittest.TestCase):
    """The button "Why did it stop?" of emulator.html."""
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(TOOLS, "emulator.html"), encoding="utf-8") as f:
            cls.core = re.search(r'<script id="hang">(.*?)</script>', f.read(), re.S).group(1)

    def js(self, body):
        return run_js(self, self.core, body)

    def test_same_instructions(self):
        """The same as disasm.py for every first and second byte."""
        rest = bytes.fromhex("8234F6127B05")
        cases = [bytes([a, b]) + rest for a in range(256) for b in range(256)]
        cases += [bytes([p, a, b]) + rest for p in (0x26, 0x2E, 0xF0, 0xF2, 0xF3) for a in range(256) for b in (0x06, 0x47, 0xC1)]
        got = self.js("""const rest = [0x82, 0x34, 0xF6, 0x12, 0x7B, 5], out = [];
            const add = code => { const n = MindsetHang.decode(code, 0, 0xFFF0); out.push(n && [n.size, n.text]); };
            for (let a = 0; a < 256; a++) for (let b = 0; b < 256; b++) add([a, b, ...rest]);
            for (const p of [0x26, 0x2E, 0xF0, 0xF2, 0xF3]) for (let a = 0; a < 256; a++) for (const b of [0x06, 0x47, 0xC1]) add([p, a, b, ...rest]);
            return out;""")
        self.assertEqual(len(got), len(cases))
        for code, mine in zip(cases, got):
            n = disasm.decode(code, 0, 0xFFF0)
            self.assertEqual(mine, n and [n.size, n.text], code.hex())

    def test_same_names(self):
        got = self.js("""const H = MindsetHang, all = n => [...Array(n).keys()];
            return [all(256).map(v => H.intName(v, 9)), all(128).map(a => [H.intName(0xEF, a), H.intName(0xEE, a)]), all(65536).map(H.portName).join("|")];""")
        self.assertEqual(got[0], [disasm.int_name(v, 9) for v in range(256)])
        self.assertEqual(got[1], [[disasm.int_name(0xEF, a), disasm.int_name(0xEE, a)] for a in range(128)])
        self.assertEqual(got[2].split("|"), [disasm.port_name(p) for p in range(65536)])

    def report(self, way, end, stray=(), memory=None):
        """way, end, stray: (offset, code, registers) in segment 1000h."""
        def pack(steps):
            out = b""
            for off, code, regs in steps:
                have = dict.fromkeys("ax cx dx bx sp bp si di es cs ss ds ip flags".split(), 0)
                have.update(cs=0x1000, ds=0x1000, ip=off, sp=0xFFFE, flags=0xF202)
                halted = regs.pop("halted", 0) if (regs := dict(regs)) else 0
                have.update(regs)
                out += struct.pack("<14H", *have.values()) + bytes.fromhex(code).ljust(8, b"\x90") + bytes([halted, 0])
            return list(out)
        blocks = json.dumps(memory or {})
        r = self.js("""const H = MindsetHang, mem = new Uint8Array(0x40000), put = %s;
            for (const at in put) mem.set(put[at], Number(at));
            const u = a => H.steps(Uint8Array.from(a)), r = H.report(u(%s), u(%s), u(%s), H.program(mem));
            return [r.stuck, r.title + "\\n" + r.lines.join("\\n")];""" % (blocks, pack(end), pack(way), pack(stray)))
        return r

    def test_answers(self):
        loop = [(0x103, "EC", {"dx": 0x3DA}), (0x104, "A801", {"dx": 0x3DA, "ax": 9}), (0x106, "75FB", {"dx": 0x3DA, "ax": 9})] * 50
        first = [(0x100, "BADA03", {})]
        stuck, text = self.report(first, loop)
        self.assertTrue(stuck)
        for part in ("small loop", "reads port 03DAh", "gets 09h", "50x  1000:0104  test al,1", "mov dx,0x3da", "finds 9h in al every time"):
            self.assertIn(part, text)
        self.assertNotIn("switched off", text)
        self.assertIn("switched off", self.report(first, [(o, c, {**r, "flags": 2}) for o, c, r in loop])[1])
        key = (0x102, "CD16", {"ax": 0})
        bios = [(0x607, "EBFE", {"cs": 0xF800})] * 50
        stuck, text = self.report([key], bios)
        self.assertEqual((stuck, "waits for a key" in text), (False, True))
        stuck, text = self.report([(0x102, "CD13", {"ax": 0x201})], bios)
        self.assertEqual((stuck, "INT 13h, AH=02h" in text), (True, True))
        self.assertIn("whether a key", self.report([], [(0x100, "CD16", {"ax": 0x100}), (0x102, "74FC", {})] * 30)[1])
        mouse = (0x103, "CD33", {"ax": 0})
        stuck, text = self.report([mouse], [(0, "B200", {"cs": 0})] * 40, [mouse, (0, "B200", {"cs": 0})])
        for part in ("got lost", "astray at 0000:0000", "INT 33h", "mouse.asm", "guard.asm"):
            self.assertIn(part, text)
        stuck, text = self.report(first, [(0x110, "0F840000", {})] * 40)
        for part in ("does not know", "0F 84 00 00", "386", "conditional jump"):
            self.assertIn(part, text)
        self.assertIn("empty memory", self.report(first, [(n, "0000", {}) for n in range(0x2000, 0x2080, 2)])[1])
        self.assertIn("has stopped", self.report(first, [(0x105, "90", {"flags": 2, "halted": 1})] * 40)[1])
        stuck, text = self.report(first, [(n, "90", {}) for n in range(0x100, 0x200)] * 4)
        self.assertEqual((stuck, "busy" in text), (False, True))
        self.assertEqual(self.report([], [])[0], False)

    def test_finds_the_program(self):
        """MS-DOS's list of memory blocks: its own, COMMAND.COM, and perhaps a program."""
        def chain(*owned):
            out, seg = {}, 0x700
            blocks = [(False, 0x40), *((True, 0x50) for _ in owned), (False, 0x100)]
            for i, (own, size) in enumerate(blocks):
                out[seg * 16] = list(struct.pack("<BHH", 0x5A if i == len(blocks) - 1 else 0x4D, seg + 1 if own else 8, size))
                if own:
                    out[seg * 16 + 16] = [0xCD, 0x20]
                seg += size + 1
            return out
        wait = [(0x607, "EBFE", {"cs": 0xF800})] * 50
        self.assertIn("No program is running", self.report([], wait, memory=chain(1))[1])
        self.assertNotIn("No program", self.report([(0x102, "CD13", {})], wait, memory=chain(1, 2))[1])


class HangFinder(unittest.TestCase):
    PSP = 0x84C
    BASE = PSP * 16 + 0x100

    def line(self, off, seg=None, **regs):
        seg = self.PSP if seg is None else seg
        have = dict.fromkeys(hangfind.REGS, 0)
        have.update(ds=seg, es=seg, ss=seg, sp=0xFFFE, flags=0xF202, cs=seg, ip=off)
        have.update(regs)
        have["at"] = (have["cs"] * 16 + have["ip"]) & 0xFFFFF
        return ("{at:05X} AX={ax:04X} BX={bx:04X} CX={cx:04X} DX={dx:04X} SP={sp:04X} BP={bp:04X} "
                "SI={si:04X} DI={di:04X} DS={ds:04X} ES={es:04X} SS={ss:04X} CS:IP={cs:04X}:{ip:04X} "
                "F={flags:04X}\n").format(**have).encode()

    def explain(self, program, end, start=None, bios=None, files=None):
        """Report on made-up logs: of the last pictures, and from the start."""
        tail = hangfind.Tail([b"OUT 9000.1 <- 084C\n"] + end)
        code = hangfind.Code(self.PSP, "T.COM", {"T.COM": program, **(files or {})}, bios)
        again = lambda: hangfind.approach([b"OUT 9000.1 <- 084C\n"] + (start or []) + end, tail)
        return "\n".join(hangfind.report(tail, again, code, 30))

    def test_waits_for_a_port(self):
        program = bytes.fromhex("BADA03 EC A801 75FB C3")       # until bit 0 of port 3DAh is clear
        loop = [self.line(0x103, dx=0x3DA), b"IN  03DA.1 -> 0009\n", self.line(0x104, dx=0x3DA, ax=9),
                self.line(0x106, dx=0x3DA, ax=9)] * 50
        text = self.explain(program, loop, [self.line(0x100)])
        for part in ("It hangs", "of T.COM", "reads port 03DAh", "gets 09h", "test al,1", "mov dx,0x3da",
                     "50x", "finds 9h in al every time"):
            self.assertIn(part, text)
        self.assertNotIn("switched off", text)
        self.assertIn("switched off", self.explain(program, [x.replace(b"F=F202", b"F=F002") for x in loop]))

    def test_waits_for_a_key(self):
        bios = disasm.Program(bytes(0x8000), 0xF8000, 0xF800, [], "bios")
        bios.names[0xF85F0] = "int16_keyboard"
        text = self.explain(bytes.fromhex("B400 CD16 EBFA"), [self.line(0x607, 0xF800)] * 50,
                            [self.line(0x100), self.line(0x102)], bios)
        self.assertIn("No hang: it waits for a key", text)
        polls = [self.line(0x100), self.line(0x102, ax=0x100), self.line(0x104, ax=0x100)] * 30
        self.assertIn("whether a key was pressed", self.explain(bytes.fromhex("B401 CD16 74FA"), polls))

    def test_missing_driver(self):
        lost = [self.line(n, 0) for n in range(0, 40, 2)]
        text = self.explain(bytes.fromhex("33C0 90 CD33 C3"), lost,
                            [self.line(0x100), self.line(0x102), self.line(0x103)])
        for part in ("left the program", "astray at 0000:0000", "INT 33h", "mouse.asm", "guard.asm"):
            self.assertIn(part, text)

    @unittest.skipUnless(shutil.which("yasm") or shutil.which("nasm"), "needs yasm or nasm")
    def test_nomouse(self):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "n.com")
            subprocess.run([shutil.which("yasm") or shutil.which("nasm"), "-f", "bin",
                            os.path.join(TOOLS, "examples", "nomouse.asm"), "-o", out], check=True)
            with open(out, "rb") as f:
                data = f.read()
        dx = struct.unpack_from("<H", data, 4)[0] - 0x100
        self.assertEqual((data[:3], data[dx:][:1], data[-1:], len(data)), (b"\xB8\x33\x25", b"\x31", b"\xCF", 16))

    def test_program_that_changes_itself(self):
        program = bytes.fromhex("90 90 90 90 E90001 90")        # the jmp became something else
        text = self.explain(program, [self.line(0, 0)] * 9, [self.line(n) for n in range(0x100, 0x105)] +
                            [self.line(0x107)])
        self.assertIn("the program has changed it", text)

    def test_ended_and_never_started(self):
        end = [b"OUT 9002.1 <- 084C\n", self.line(0x104)]
        self.assertIn("ended by itself", self.explain(b"\xC3", end))
        tail = hangfind.Tail([self.line(0, 0x700)])
        self.assertIn("never started", hangfind.report(tail, None, None, 30)[0])

    def test_finds_code_loaded_anywhere(self):
        driver = bytes(random.Random(1).randrange(256) for _ in range(300)) + bytes.fromhex(
            "8B4606 3D0100 7409 D17E06 FF060221 EBEF")
        at = 0x3000
        loop = [self.line(at + n, bp=0x100) for n in (0, 3, 6, 8, 11, 15)] * 20
        text = self.explain(b"\xC3", loop, files={"X.SYS": driver})
        self.assertIn("of X.SYS", text)
        self.assertIn("finds 0h in ax", text)

    def test_start_disk(self):
        dos = makedisk.create([("COMMAND.COM", b"x", 0), ("IBM80.COM", b"y", 0), ("AUTOEXEC.BAT", b"z", 0)])
        got = {p: d for p, _, _, d in makedisk.read(hangfind.start_disk(dos, "list a.txt"))}
        self.assertEqual(got["AUTOEXEC.BAT"].split(),
                         b"echo off a:IBM80 b: a:hf1 list a.txt a:hf2".split())
        with self.assertRaisesRegex(ToolError, "COMMAND.COM"):
            hangfind.start_disk(makedisk.blank(), "x")

    @unittest.skipIf(os.name == "nt", "uses a script as the emulator")
    def test_command_line(self):
        with tempfile.TemporaryDirectory() as d:
            def put(name, data):
                with open(os.path.join(d, name), "wb") as f:
                    f.write(data)
                return os.path.join(d, name)
            fake = put("emulator", b"#!/bin/sh\ncat '%s' >&2\n" % os.path.join(d, "log").encode())
            os.chmod(fake, 0o755)
            put("log", b"OUT 9000.1 <- 084C\n" + (self.line(0x100) * 20))
            args = [put("T.COM", b"\xEB\xFE"), "--bios", put("b.rom", bytes(64)), "--emulator", fake,
                    "--dos", put("d.img", makedisk.create([("COMMAND.COM", b"x", 0)]))]
            out = io.StringIO()
            with mock.patch.object(sys, "argv", ["hangfind.py"] + args), contextlib.redirect_stdout(out):
                hangfind.main()
            self.assertIn("jmp 0x100", out.getvalue())
            self.assertIn("never end by itself", out.getvalue())
            put("emulator", b"#!/bin/sh\necho no such ROM >&2; exit 1\n")
            with mock.patch.object(sys, "argv", ["hangfind.py"] + args), \
                    self.assertRaisesRegex(ToolError, "no such ROM"):
                hangfind.main()


class SmallCpu:
    """Just enough of an 80186 to run mouse.asm and guard.asm, through the disassembler's text. INT 21h, INT EEh
    and everything in segment F000 are Python functions."""
    WORDS = ("ax", "cx", "dx", "bx", "sp", "bp", "si", "di")

    def __init__(self, program, seg=0x1000):
        self.mem = bytearray(1 << 20)
        self.r = dict.fromkeys(self.WORDS + ("ip", "cf", "zf", "sf", "of"), 0)
        self.r.update(dict.fromkeys(("cs", "ds", "es", "ss"), seg), sp=0xFFF0)
        self.mem[seg * 16 + 256:seg * 16 + 256 + len(program)] = program
        self.mouse, self.vectors, self.printed, self.events = [], {}, "", []
        self.ended = None

    def word(self, at, value=None):
        if value is None:
            return struct.unpack_from("<H", self.mem, at)[0]
        struct.pack_into("<H", self.mem, at, value & 0xFFFF)

    def push(self, value):
        self.r["sp"] = (self.r["sp"] - 2) & 0xFFFF
        self.word(self.r["ss"] * 16 + self.r["sp"], value)

    def pop(self):
        value = self.word(self.r["ss"] * 16 + self.r["sp"])
        self.r["sp"] = (self.r["sp"] + 2) & 0xFFFF
        return value

    def address(self, text):
        seg, body = re.fullmatch(r"\[(?:(\w\w):)?(.+)\]", text).groups()
        off = sum(int(sign + "1") * (self.r[t] if t in self.r else int(t, 0))
                  for sign, t in re.findall(r"([+-]?)(\w+)", body))
        return self.r[seg or ("ss" if "bp" in body else "ds")] * 16 + (off & 0xFFFF)

    def size(self, *args):
        return 1 if any(a.startswith("byte") or a in ("al", "ah", "bl", "bh", "cl", "ch", "dl", "dh")
                        for a in args) else 2

    def get(self, a, size=2):
        a = a.split(" ")[-1]
        if a in self.r:
            return self.r[a]
        if a[0] == "[":
            at = self.address(a)
            return self.mem[at] if size == 1 else self.word(at)
        if a[0].isdigit() or a[0] == "-":
            return int(a, 0) & (0xFF if size == 1 else 0xFFFF)
        return self.r[a[0] + "x"] >> (8 if a[1] == "h" else 0) & 0xFF

    def put(self, a, value, size=2):
        a = a.split(" ")[-1]
        if a in self.r:
            self.r[a] = value & 0xFFFF
        elif a[0] == "[" and size == 1:
            self.mem[self.address(a)] = value & 0xFF
        elif a[0] == "[":
            self.word(self.address(a), value)
        else:
            shift = 8 if a[1] == "h" else 0
            old = self.r[a[0] + "x"]
            self.r[a[0] + "x"] = old & ~(0xFF << shift) | (value & 0xFF) << shift

    def flags(self, value, size, **more):
        self.r.update(zf=int(not value & (1 << 8 * size) - 1), sf=value >> 8 * size - 1 & 1, **more)

    def service(self, vector):
        r, ah = self.r, self.r["ax"] >> 8
        if vector == 0xEE and ah == 0x1F:
            for name, value in zip(("ax", "bx", "cx", "dx", "si"),
                                   self.mouse.pop(0) if self.mouse else (self.still, 0, 0, 0, 0)):
                r[name] = value & 0xFFFF
            self.still = r["ax"]
        elif vector == 0x21 and ah == 0x35:
            r["es"], r["bx"] = self.vectors.get(r["ax"] & 0xFF, (0, 0))
        elif vector == 0x21 and ah == 0x25:
            self.vectors[r["ax"] & 0xFF] = r["ds"], r["dx"]
        elif vector == 0x21 and ah == 9:
            at = r["ds"] * 16 + r["dx"]
            self.printed += self.mem[at:self.mem.index(b"$", at)].decode()
        elif vector == 0x21 and ah in (0x31, 0x4C):
            self.ended = r["ax"], r["dx"]
        elif vector == 0x27:
            self.ended = 0x3100, r["dx"]
        elif vector == 0x10 and ah == 0x0E:
            self.printed += chr(r["ax"] & 0xFF)
        elif (vector, ah) != (0x21, 0x49):
            raise AssertionError(f"INT {vector:02X}h, AH={ah:02X}h")
    still = 0xFFFF

    def interrupt(self, vector, **regs):
        """Call it as a program would. All registers must survive, apart from ax to dx after INT 33h."""
        self.ended = None
        self.r.update(cs=0x5000, ds=0x5000, es=0x5000, ss=0x5000, sp=0x800, bp=0x77, si=0x88, di=0x99)
        self.r.update(regs)
        before = dict(self.r)
        for value in (0, 0xF000, 0):
            self.push(value)
        self.r["cs"], self.r["ip"] = self.vectors[vector]
        self.run()
        keep = ("sp", "bp", "si", "di", "ds", "es", "ss") + (("ax", "bx", "cx", "dx") if vector == 8 else ())
        assert all(self.r[k] == before[k] for k in keep), (before, self.r)
        return tuple(self.r[k] for k in ("ax", "bx", "cx", "dx"))

    def run(self):
        for _ in range(100000):
            if self.ended or (self.r["cs"], self.r["ip"]) == (0xF000, 0):
                return
            self.step()
        raise AssertionError("it does not end")

    def step(self):
        r = self.r
        at = r["cs"] * 16 + r["ip"]
        n = disasm.decode(bytes(self.mem[at:at + 12]), 0, r["ip"])
        r["ip"] += n.size
        name, args = n.name, [a for a in n.args.split(",") if a]
        size = self.size(*args)
        bits = 8 * size
        a = args[0] if args else ""
        if name in ("add", "sub", "cmp", "sbb"):
            x, y = self.get(a, size), self.get(args[1], size)
            whole = x + y if name == "add" else x - y - (r["cf"] if name == "sbb" else 0)
            value = whole & (1 << bits) - 1
            over = (x ^ value) & ((y if name == "add" else ~y) ^ value) if name == "add" else (x ^ y) & (x ^ value)
            self.flags(value, size, cf=int(whole != value), of=over >> bits - 1 & 1)
            if name != "cmp":
                self.put(a, value, size)
        elif name in ("and", "or", "xor", "test"):
            x, y = self.get(a, size), self.get(args[1], size)
            value = {"or": x | y, "xor": x ^ y}.get(name, x & y)
            self.flags(value, size, cf=0, of=0)
            if name != "test":
                self.put(a, value, size)
        elif name in ("inc", "dec"):
            value = self.get(a, size) + (1 if name == "inc" else -1) & (1 << bits) - 1
            self.flags(value, size)
            self.put(a, value, size)
        elif name in ("shl", "shr", "sar", "rcr"):
            value = self.get(a, size)
            for _ in range(self.get(args[1], 1)):
                top = {"rcr": r["cf"], "sar": value >> bits - 1}.get(name, 0)
                if name == "shl":
                    r["cf"], value = value >> bits - 1, value << 1 & (1 << bits) - 1
                else:
                    r["cf"], value = value & 1, value >> 1 | top << bits - 1
            if name != "rcr":
                self.flags(value, size)
            self.put(a, value, size)
        elif name == "mov":
            self.put(a, self.get(args[1], size), size)
        elif name == "lea":
            r[a] = self.address(args[1]) - r["ds"] * 16 & 0xFFFF
        elif name == "xchg":
            x, y = self.get(a, size), self.get(args[1], size)
            self.put(args[1], x, size)
            self.put(a, y, size)
        elif name == "not":
            self.put(a, ~self.get(a, size), size)
        elif name == "cmc":
            r["cf"] ^= 1
        elif name == "cwd":
            r["dx"] = 0xFFFF * (r["ax"] >> 15)
        elif name == "mul" and size == 1:
            r["ax"] = (r["ax"] & 0xFF) * self.get(a, 1)
        elif name == "idiv" and size == 2:
            x, y = disasm.signed(r["dx"] << 16 | r["ax"], 32), disasm.signed(self.get(a), 16)
            quotient = abs(x) // abs(y) * (1 if (x < 0) == (y < 0) else -1)
            assert -32768 <= quotient < 32768, "division overflow"
            r["ax"], r["dx"] = quotient & 0xFFFF, x - quotient * y & 0xFFFF
        elif name == "imul":
            r[a] = self.get(args[1]) * self.get(args[2]) & 0xFFFF
        elif name in ("push", "pop"):
            if name == "push":
                self.push(self.get(a))
            else:
                r[a] = self.pop()
        elif name == "pusha":
            sp = r["sp"]
            for reg in self.WORDS:
                self.push(sp if reg == "sp" else r[reg])
        elif name == "popa":
            for reg in reversed(self.WORDS):
                value = self.pop()
                if reg != "sp":
                    r[reg] = value
        elif name == "pushf":
            self.push(0)
        elif name in ("rep movsb", "rep movsw", "lodsb", "lodsw", "repe cmpsb"):
            size = 2 if name[-1] == "w" else 1
            while name[:4] == "lods" or r["cx"]:
                source = self.mem[(at := r["ds"] * 16 + r["si"]):at + size]
                target = r["es"] * 16 + r["di"]
                r["si"] += size
                if name[:4] == "lods":
                    self.put("al" if size == 1 else "ax", int.from_bytes(source, "little"), size)
                    break
                r["di"] = r["di"] + size & 0xFFFF
                r["cx"] -= 1
                if name == "repe cmpsb":
                    r["zf"] = int(source[0] == self.mem[target])
                    if not r["zf"]:
                        break
                else:
                    self.mem[target:target + size] = source
        elif name == "loop" or name[0] == "j" and name != "jmp":
            if name == "loop":
                r["cx"] = r["cx"] - 1 & 0xFFFF
            if {"loop": r["cx"], "jcxz": not r["cx"], "jz": r["zf"], "jnz": not r["zf"], "jb": r["cf"],
                    "jae": not r["cf"], "ja": not (r["cf"] or r["zf"]), "jge": r["sf"] == r["of"],
                    "jle": r["zf"] or r["sf"] != r["of"]}[name]:
                r["ip"] = n.target
        elif name == "call" and a.startswith("far"):
            at = self.address(a.split(" ")[1])
            assert self.word(at + 2) == 0xF000
            if self.word(at) == 0x10:                   # the BIOS's timer, which ends with iret
                self.pop()
            else:
                self.events.append(tuple(r[k] for k in ("ax", "bx", "cx", "dx")))
                r.update(dict.fromkeys(("ax", "bx", "cx", "dx", "si", "di", "bp", "ds", "es"), 0xDEAD))
        elif name in ("call", "jmp"):
            target = n.target if n.target is not None else self.get(a)
            if name == "call":
                self.push(r["ip"])
            r["ip"] = target
        elif name == "ret":
            r["ip"] = self.pop()
        elif name == "iret":
            r["ip"], r["cs"], _ = self.pop(), self.pop(), self.pop()
        elif name == "int":
            self.service(self.get(a, 1))
        elif name not in ("cli", "sti", "cld"):
            raise AssertionError(n.text)


@unittest.skipUnless(ASSEMBLER, "needs yasm or nasm")
class Guard(unittest.TestCase):
    """guard.asm itself, run by the small processor above."""

    def start(self, vectors):
        with tempfile.TemporaryDirectory() as d:
            com = os.path.join(d, "g.com")
            subprocess.run([ASSEMBLER, "-f", "bin", os.path.join(TOOLS, "examples", "guard.asm"), "-o", com],
                           check=True)
            with open(com, "rb") as f:
                cpu = SmallCpu(f.read())
        cpu.vectors = dict(vectors)
        cpu.r["ip"] = 0x100
        cpu.run()
        return cpu

    def test_fills_only_empty_ones(self):
        cpu = self.start({0x33: (0x1234, 0x10)})
        self.assertEqual(sorted(cpu.vectors), [0x29, 0x2A, 0x2F, 0x33])
        self.assertEqual(cpu.vectors[0x33], (0x1234, 0x10))
        self.assertIn("are guarded", cpu.printed)
        self.assertEqual(cpu.ended[0], 0x3100)
        for n in (0x29, 0x2A, 0x2F):
            self.assertLess(cpu.vectors[n][1], cpu.ended[1])            # inside the part that stays
        again = self.start(cpu.vectors)
        self.assertEqual(again.vectors, cpu.vectors)
        self.assertIn("not needed", again.printed)
        self.assertEqual(again.ended[0], 0x4C01)

    def test_answers(self):
        cpu = self.start({})
        self.assertEqual(cpu.interrupt(0x33, ax=0, bx=5)[:2], (0, 5))
        self.assertEqual(cpu.interrupt(0x2F, ax=0x122E, bx=1, cx=2, dx=3), (0x122E, 1, 2, 3))
        self.assertEqual(cpu.interrupt(0x2A, ax=0, bx=1, cx=2, dx=3), (0, 1, 2, 3))
        cpu.printed = ""
        self.assertEqual(cpu.interrupt(0x29, ax=0x1241, bx=7, cx=8, dx=9), (0x1241, 7, 8, 9))
        self.assertEqual(cpu.printed, "A")


@unittest.skipUnless(ASSEMBLER, "needs yasm or nasm")
class MouseDriver(unittest.TestCase):
    """mouse.asm itself, run by the small processor above."""
    EMPTY = 0xFFFF                                      # a socket without a mouse gives this for X and Y

    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as d:
            com = os.path.join(d, "m.com")
            subprocess.run([ASSEMBLER, "-f", "bin", os.path.join(TOOLS, "examples", "mouse.asm"), "-o", com],
                           check=True)
            with open(com, "rb") as f:
                cls.program = f.read()

    def start(self, options=b"", vectors=None, mode=3):
        cpu = SmallCpu(self.program)
        cpu.vectors = {8: (0xF000, 0x10), **(vectors or {})}
        cpu.mem[0x10080:0x10082 + len(options)] = bytes([len(options)]) + options + b"\r"
        cpu.mem[0x449], cpu.mem[0x44A], cpu.mem[0x44B] = mode, 80, 3    # BIOS 1.07 has no 0 in 44Bh
        cpu.r["ip"] = 0x100
        cpu.run()
        return cpu

    def tick(self, cpu, x, y, buttons=0, port="B", other=EMPTY):
        """The mouse moves by x, y; then the timer ticks."""
        switches = 0x30 & ~(buttons << 4)
        cpu.mouse.append((switches << 8 | 0x3F, other, other, x, y) if port == "B" else
                         (0x3F00 | switches, x, y, other, other))
        cpu.interrupt(8)

    def test_loading(self):
        cpu = self.start()
        self.assertEqual(sorted(cpu.vectors), [8, 0x33])        # not 09h or 0Fh, the keyboard's
        self.assertIn("ready", cpu.printed)
        code, paragraphs = cpu.ended
        self.assertEqual(code, 0x3100)
        self.assertLess(cpu.vectors[8][1], paragraphs * 16)
        self.assertLess(paragraphs * 16, 3000)
        again = self.start(vectors={0x33: (0x1000, cpu.vectors[0x33][1])})
        self.assertIn("already", again.printed)
        self.assertEqual((again.ended[0], again.vectors[8]), (0x4C01, (0xF000, 0x10)))
        wrong = self.start(b" /C")
        self.assertIn("Usage", wrong.printed)
        self.assertNotIn(0x33, wrong.vectors)

    def test_position_and_buttons(self):
        cpu = self.start(mode=6)
        self.assertEqual(cpu.interrupt(0x33, ax=0)[:2], (0xFFFF, 2))
        self.assertEqual(cpu.interrupt(0x33, ax=3), (3, 0, 320, 100))
        self.tick(cpu, 10, -5)                                  # one count is 2 across or 1 down
        self.tick(cpu, 0, 0, 1)
        self.assertEqual(cpu.interrupt(0x33, ax=3), (3, 1, 340, 95))
        self.tick(cpu, -100, 0, 2)
        self.assertEqual(cpu.interrupt(0x33, ax=5, bx=0), (2, 1, 340, 95))
        self.assertEqual(cpu.interrupt(0x33, ax=5, bx=0)[1], 0)         # asking sets it back to 0
        self.assertEqual(cpu.interrupt(0x33, ax=6, bx=0), (2, 1, 140, 95))
        self.assertEqual(cpu.interrupt(0x33, ax=5, bx=1), (2, 1, 140, 95))
        self.assertEqual(cpu.interrupt(0x33, ax=0x0B)[2:], (-180 & 0xFFFF, -10 & 0xFFFF))
        self.assertEqual(cpu.interrupt(0x33, ax=0x0B)[2:], (0, 0))
        self.assertEqual(cpu.interrupt(0x33, ax=0x21, bx=7, cx=8, dx=9), (0x21, 7, 8, 9))

    def test_limits(self):
        cpu = self.start(mode=6)
        cpu.interrupt(0x33, ax=0)
        cpu.interrupt(0x33, ax=7, cx=400, dx=50)                # either order
        cpu.interrupt(0x33, ax=8, cx=110, dx=150)
        self.assertEqual(cpu.interrupt(0x33, ax=3)[2:], (320, 110))
        self.tick(cpu, 30000, -30000)
        self.assertEqual(cpu.interrupt(0x33, ax=3)[2:], (400, 110))
        cpu.interrupt(0x33, ax=4, cx=0, dx=999)
        self.assertEqual(cpu.interrupt(0x33, ax=3)[2:], (50, 150))
        cpu.interrupt(0x33, ax=0x0F, cx=16, dx=64)              # slower
        for _ in range(4):
            self.tick(cpu, 1, -3)                               # what is left over counts next time
        self.assertEqual(cpu.interrupt(0x33, ax=3)[2:], (54, 147))
        cpu.mem[0x449] = 3                                      # text: corners of characters
        self.assertEqual(cpu.interrupt(0x33, ax=3)[2:], (48, 144))

    def test_event_handler(self):
        cpu = self.start(mode=6)
        cpu.interrupt(0x33, ax=0)
        cpu.interrupt(0x33, ax=0x0C, cx=0xFF, dx=0x20, es=0xF000)
        self.tick(cpu, 1, 0, 1)                                 # movement first, with the old buttons
        self.assertEqual(cpu.events, [(1, 0, 322, 100), (2, 1, 322, 100)])
        self.tick(cpu, 0, 0, 2)
        self.tick(cpu, 0, 0)
        self.tick(cpu, 0, 0)
        self.assertEqual(cpu.events[2:], [(0x0C, 2, 322, 100), (0x10, 0, 322, 100)])
        cpu.interrupt(0x33, ax=0x0C, cx=2, dx=0x20, es=0xF000)  # only "left pressed"
        for n in (0, 1, 0, 2, 0):
            self.tick(cpu, 5, 0, n)
        self.assertEqual([e[:2] for e in cpu.events[4:]], [(2, 1)])
        cpu.interrupt(0x33, ax=0)                               # this also takes the handler away
        self.tick(cpu, 5, 0, 1)
        self.assertEqual(len(cpu.events), 5)

    def test_finds_the_socket(self):
        for port in "AB":
            cpu = self.start(mode=6)
            cpu.interrupt(0x33, ax=0)
            self.tick(cpu, 3, 3, port=port)                     # could be a joystick: kept for later
            self.assertEqual(cpu.interrupt(0x33, ax=3)[2:], (320, 100))
            self.tick(cpu, 0, 0, 1, port=port)
            self.assertEqual(cpu.interrupt(0x33, ax=3), (3, 1, 326, 103), port)
            self.tick(cpu, 0, 0, port=port, other=-18 & 0xFFFF)         # a joystick in the other one
            self.tick(cpu, 4, 4, port=port)
            self.assertEqual(cpu.interrupt(0x33, ax=3), (3, 0, 334, 107), port)
        cpu = self.start(b" b", mode=6)
        self.tick(cpu, 9, 1, port="A", other=0)
        self.assertEqual(cpu.interrupt(0x33, ax=3)[2:], (320, 100))

    def test_text_pointer(self):
        cpu = self.start()
        screen = slice(0xB8000, 0xC0000)
        cpu.mem[screen] = blank = b"a\x07" * 0x4000
        cpu.interrupt(0x33, ax=0)
        self.assertEqual(cpu.mem[screen], blank)
        cpu.interrupt(0x33, ax=1)
        at = 0xB8000 + (12 * 80 + 40) * 2
        self.assertEqual(cpu.mem[at:at + 2], b"a\x70")
        self.tick(cpu, 4, 8)
        self.assertEqual(cpu.mem[at:at + 2], b"a\x07")
        self.assertEqual(cpu.mem[at + 162:at + 164], b"a\x70")
        cpu.interrupt(0x33, ax=2)
        cpu.interrupt(0x33, ax=2)
        self.assertEqual(cpu.mem[screen], blank)
        cpu.interrupt(0x33, ax=1)
        self.assertEqual(cpu.mem[screen], blank)                # hidden twice, shown once
        cpu.interrupt(0x33, ax=1)
        self.assertNotEqual(cpu.mem[screen], blank)

    def test_graphics_pointer(self):
        noise = bytes(random.Random(5).randrange(256) for _ in range(0x8000))
        for mode in (4, 6):
            cpu = self.start(mode=mode)
            cpu.mem[0xB8000:0xC0000] = noise
            cpu.interrupt(0x33, ax=0)
            cpu.interrupt(0x33, ax=1)
            # everything black, with one white line at the hot spot
            shape = struct.pack("<32H", *[0] * 16, *[0] * 3, 0xFFFF, *[0] * 12)
            cpu.mem[0x60000:0x60040] = shape
            cpu.interrupt(0x33, ax=9, bx=8, cx=3, dx=0, es=0x6000)
            at = 0xB8000 + 50 * 80 + 39                         # x 320 - 8, y 100
            self.assertEqual(cpu.mem[at:at + 2], b"\xFF\xFF")
            self.assertEqual(cpu.mem[at + 80:at + 82], b"\0\0")
            self.assertEqual(cpu.mem[at + 0x2000:at + 0x2002], b"\0\0")
            for x, y in ((3, 1), (-999, -999), (1, 0), (999, 999), (-2, -1)):      # edges too
                self.tick(cpu, x, y)
                changed = [i for i in range(0x8000) if cpu.mem[0xB8000 + i] != noise[i]]
                self.assertTrue(changed)
                self.assertLessEqual(len({i % 0x2000 // 80 for i in changed}), 9)
            cpu.interrupt(0x33, ax=2)
            self.assertEqual(cpu.mem[0xB8000:0xC0000], noise)   # nothing left behind


class GemCpu(SmallCpu):
    """The processor above with what gemdrv.asm needs on top, and a BIOS that knows a few calls of INT EFh."""
    SEG, SCREEN, ODD = 0x2000, 0x9000, 0x8000                   # ODD: the odd lines of the Mindset II's 640x400 mode
    second = True                                               # BIOS 2.10
    JUMPS = {"js": lambda r: r["sf"], "jns": lambda r: not r["sf"], "jl": lambda r: r["sf"] != r["of"],
             "jg": lambda r: not r["zf"] and r["sf"] == r["of"], "jbe": lambda r: r["cf"] or r["zf"]}

    def __init__(self, image):
        super().__init__(b"")
        self.mem[self.SEG * 16:self.SEG * 16 + len(image) - 32] = image[32:]
        self.mem[0xF8100:0xF810E] = bytes.fromhex("26C706BC03200026C706BE0300F0")   # its INT EFh is at F000:0020
        self.calls, self.told, self.keys, self.handler, self.ws, self.code = [], [], [], None, 0, {}
        self.system, self.target = [], self.SCREEN
        for n in range(256):                                    # characters: the same byte on all 8 lines
            self.mem[0xF9000 + 8 * n:0xF9008 + 8 * n] = bytes([n]) * 8

    def vdi(self, op, points=(), numbers=(), sub=0, pointers=(0, 0, 0, 0)):
        """Call the driver as GEMVDI does. Returns contrl, intout and ptsout."""
        data = 0x30000
        control = [op, len(points) // 2, 0, len(numbers), 0, sub, 0, *pointers, 0]
        for at, values in ((0x100, control), (0x200, numbers), (0x400, points)):
            for n, value in enumerate(values):
                self.word(data + at + 2 * n, value)
        for n, at in enumerate((0x100, 0x200, 0x400, 0x600, 0x800)):
            self.word(data + 4 * n, at)
            self.word(data + 4 * n + 2, 0x3000)
        self.r.update(cs=self.SEG, ip=0, ds=0x3000, dx=0, ax=self.ws, ss=0x5000, sp=0x800, es=0x1234, bp=0x77,
                      si=0x88, di=0x99)
        self.go()
        assert [self.r[k] for k in ("ds", "ss", "sp", "es", "bp", "si", "di")] == \
            [0x3000, 0x5000, 0x800, 0x1234, 0x77, 0x88, 0x99], self.r
        control, *answers = [[disasm.signed(self.word(data + at + 2 * n), 16) for n in range(count)]
                             for at, count in ((0x100, 12), (0x600, 128), (0x800, 32))]
        if op == 1:
            self.ws = control[7] & 0xFFFF
        return control, answers[0], answers[1]

    def go(self, returns=0xF000):
        self.push(returns)
        self.push(0)
        for _ in range(3000000):
            if (self.r["cs"], self.r["ip"]) == (0xF000, 0):
                return
            self.step()
        raise AssertionError("it does not end")

    def frame(self, status=0):
        """What the BIOS does 60 times a second."""
        self.r.update(cs=self.handler[0], ip=self.handler[1], ds=0x1111, es=0x2222, ss=0x5000, sp=0x900, ax=status)
        before = {k: v for k, v in self.r.items() if k not in ("cs", "ip", "cf", "zf", "sf", "of")}
        self.go()
        assert all(self.r[k] == v for k, v in before.items())

    def service(self, vector):
        r, ah = self.r, self.r["ax"] >> 8
        if vector == 0x10:
            self.calls.append((0x10, r["ax"]))
            if ah == 15:
                r["ax"] = 0x5003
        elif vector == 0x16:
            r["ax"] = 0 if ah == 2 else self.keys.pop(0) if not ah else self.keys[0] if self.keys else 0
            r["zf"] = int(ah == 1 and not r["ax"])
        elif vector == 0xEE and ah in (6, 0x40, 0x42):
            self.system.append(r["ax"])
            if ah == 0x40 and self.second:
                r["ax"] = 0x0A02
        else:
            super().service(vector)
            if self.ended:
                raise EOFError

    def bios(self):
        r, ah = self.r, self.r["ax"] >> 8
        self.calls.append((0xEF, r["ax"]))
        if ah == 0x0E:
            r["bx"] = self.SCREEN
        elif ah == 0x0F:
            self.handler = (r["es"], r["bx"]) if r["es"] else None
        elif ah == 0x25:
            r["es"], r["si"], r["di"] = 0xF000, 0x9000, 0x9400
        elif ah == 4:
            assert (r["cx"], r["dx"], r["bx"]) == (160, 200, 0)
            self.target = r["es"]
        elif ah == 0:
            self.row, self.depth = (160, 4) if r["ax"] == 2 else (160, 2) if r["ax"] == 4 else (80, 1)
        elif ah == 8:
            self.chip(r["es"] * 16 + r["bx"], r["dx"])

    def chip(self, block, flags):
        """BLT COPY to the screen, pixel for pixel in the order that the flags ask for."""
        offset, segment, row, sx, sy, x, y, width, height, mask = (self.word(block + 2 * n) for n in range(10))
        assert mask == 0xFFFF and flags in (0, 3, 12)
        depth, all_bits = self.depth, (1 << self.depth) - 1
        for line in range(height)[::-1 if flags & 3 else 1]:
            here, there = segment * 16 + offset + (sy + line) * row, self.target * 16 + (y + line) * self.row
            for n in range(width)[::-1 if flags & 12 else 1]:
                a, b = (sx + n) * depth, (x + n) * depth
                value = self.mem[here + a // 8] >> 8 - depth - a % 8 & all_bits
                shift = 8 - depth - b % 8
                self.mem[there + b // 8] = self.mem[there + b // 8] & ~(all_bits << shift) | value << shift

    def step(self):
        r = self.r
        at = r["cs"] * 16 + r["ip"]
        if at not in self.code:
            self.code[at] = disasm.decode(bytes(self.mem[at:at + 12]), 0, r["ip"])
        n = self.code[at]
        name, args = n.name, [a for a in n.args.split(",") if a]
        a = args[0] if args else ""
        size = self.size(a)
        top = 1 << 8 * size
        after = r["ip"] + n.size
        if name in self.JUMPS:
            r["ip"] = n.target if self.JUMPS[name](r) else after
        elif name in ("shl", "shr", "sar", "rcl", "rcr", "rol", "ror"):
            value, count = self.get(a, size), self.get(args[1], 1)
            for _ in range(count & 31):
                if name in ("shl", "rcl", "rol"):
                    out = value >> 8 * size - 1
                    value = value << 1 & top - 1 | {"shl": 0, "rcl": r["cf"], "rol": out}[name]
                else:
                    out = value & 1
                    value = value >> 1 | {"shr": 0, "sar": value & top >> 1, "rcr": r["cf"] * (top >> 1),
                                          "ror": out * (top >> 1)}[name]
                r["cf"] = out
            if name in ("shl", "shr", "sar") and count:
                self.flags(value, size)
            self.put(a, value, size)
        elif name == "adc" or name == "neg":
            x = self.get(a, size) if name == "adc" else 0
            y = self.get(args[1], size) if name == "adc" else self.get(a, size)
            whole = x + y + r["cf"] if name == "adc" else x - y
            value = whole & top - 1
            over = (x ^ value) & (y ^ value) if name == "adc" else y & value
            self.flags(value, size, cf=int(whole != value), of=over >> 8 * size - 1 & 1)
            self.put(a, value, size)
        elif name in ("mul", "div") and size == 2 or name == "imul" and len(args) == 1:
            y = self.get(a)
            if name == "div":
                quotient, r["dx"] = divmod(r["dx"] << 16 | r["ax"], y)
                assert quotient < 0x10000, "division overflow"
                r["ax"] = quotient
            else:
                value = r["ax"] * y if name == "mul" else disasm.signed(r["ax"], 16) * disasm.signed(y, 16)
                r["ax"], r["dx"] = value & 0xFFFF, value >> 16 & 0xFFFF
        elif name in ("lds", "les"):
            at = self.address(args[1])
            r[a], r[name[1:]] = self.word(at), self.word(at + 2)
        elif name == "cbw":
            r["ax"] = disasm.signed(r["ax"] & 0xFF, 8) & 0xFFFF
        elif name in ("clc", "stc"):
            r["cf"] = int(name == "stc")
        elif name == "pushf":
            self.push(r["cf"] | r["zf"] << 6 | r["sf"] << 7 | r["of"] << 11)
        elif name == "popf":
            value = self.pop()
            r.update(cf=value & 1, zf=value >> 6 & 1, sf=value >> 7 & 1, of=value >> 11 & 1)
        elif name == "pop":
            self.put(a, self.pop())
        elif name.split(" ")[-1] in ("stosb", "stosw", "movsb", "movsw", "scasb", "cmpsw"):
            rep, _, what = name.rpartition(" ")
            size = 2 if what[-1] == "w" else 1
            while not rep or r["cx"]:
                here, there = r["es"] * 16 + r["di"], r["ds"] * 16 + r["si"]
                if what[:4] == "stos":
                    self.mem[here:here + size] = r["ax"].to_bytes(2, "little")[:size]
                elif what[:4] == "movs":
                    self.mem[here:here + size] = self.mem[there:there + size]
                elif what == "scasb":
                    r["zf"] = int(r["ax"] & 0xFF == self.mem[here])
                else:
                    r["zf"] = int(self.mem[here:here + 2] == self.mem[there:there + 2])
                r["di"] = r["di"] + size & 0xFFFF
                if what[:4] in ("movs", "cmps"):
                    r["si"] = r["si"] + size & 0xFFFF
                if not rep:
                    break
                r["cx"] -= 1
                if rep == "repne" and r["zf"] or rep == "repe" and not r["zf"]:
                    break
        elif name == "call" and a.startswith("far"):
            at = self.address(a.split(" ")[1])
            target = self.word(at + 2), self.word(at)
            if target == (0xF000, 0x20):
                self.pop()                                      # the flags
                self.bios()
            elif target[0] == 0xF000:
                self.told.append((target[1], r["bx"], r["cx"]))
            else:
                self.push(r["cs"])
                self.push(after)
                r["cs"], r["ip"] = target
                return
        elif name == "retf":
            r["ip"], r["cs"] = self.pop(), self.pop()
            return
        else:
            super().step()
            return
        if name not in self.JUMPS:
            r["ip"] = after


@unittest.skipUnless(ASSEMBLER, "needs yasm or nasm")
class GemDriver(unittest.TestCase):
    """gemdrv.asm itself, all versions, run by the small processor above."""
    BUILDS = {"color": ("LINES=200", 640, 200, 2, 4), "high": ("LINES=400", 640, 400, 1, 6),
              "16": ("WIDTH=320", 320, 200, 4, 2),
              "second": ("LINES=400 DEEP=2", 640, 400, 2, 4)}  # options, width, lines, bits for a pixel, mode

    @classmethod
    def setUpClass(cls):
        cls.started, cls.listings = {}, {}
        for name, (option, *_) in cls.BUILDS.items():
            with tempfile.TemporaryDirectory() as d:
                path = os.path.join(d, "g.sys")
                subprocess.run([ASSEMBLER, "-f", "bin", *(a for o in option.split() for a in ("-D", o)),
                                os.path.join(TOOLS, "examples", "gemdrv.asm"), "-o", path, "-l", path + ".lst"], check=True)
                with open(path + ".lst") as f:
                    cls.listings[name] = f.read()
                with open(path, "rb") as f:
                    image = f.read()
            cpu = GemCpu(image)
            cls.started[name] = image, cpu, cpu.vdi(1, numbers=[1] * 10 + [2])

    def setUp(self):
        self.cpus = {name: copy.deepcopy(cpu) for name, (_, cpu, _) in self.started.items()}

    def pixel(self, name, x, y):
        cpu, (_, width, _, depth, _) = self.cpus[name], self.BUILDS[name]
        start = cpu.SCREEN
        if name == "second":
            start, y = cpu.ODD if y % 2 else start, y // 2
        byte = cpu.mem[start * 16 + (y * width + x) * depth // 8]
        return byte >> 8 - depth - x * depth % 8 & (1 << depth) - 1

    def dots(self, name, x1, y1, x2, y2):
        return {(x, y) for y in range(y1, y2 + 1) for x in range(x1, x2 + 1) if self.pixel(name, x, y)}

    def each(self):
        for name, cpu in self.cpus.items():
            _, width, lines, depth, _ = self.BUILDS[name]
            yield name, cpu, width, lines, (1 << depth) - 1     # the last is the pixel value of black

    def test_file(self):
        for image, _, _ in self.started.values():
            last, pages, moves, header = struct.unpack_from("<4H", image, 2)
            self.assertEqual((image[:2], moves, header), (b"MZ", 0, 2))
            self.assertEqual((pages - 1) * 512 + (last or 512), len(image))
            self.assertLess(len(image), 34000)                  # GEM has little room on 256 KB; 38 KB still worked

    @unittest.skipUnless(ASSEMBLER and "yasm" in ASSEMBLER, "reads yasm's listing")
    def test_no_386_jumps(self):
        for name, listing in self.listings.items():
            self.assertNotRegex(listing, r"(?m)^ *\d+ [0-9A-F]{8} 0F8", name)

    def test_open_and_close(self):
        for name, cpu, width, lines, black in self.each():
            control, numbers, points = self.started[name][2]
            self.assertEqual((control[2], control[4]), (6, 45))
            self.assertEqual(numbers[:2], [width - 1, lines - 1])
            self.assertEqual(numbers[13], black + 1)
            self.assertNotEqual(numbers[44], 4)
            self.assertTrue(cpu.ws and control[8])
            self.assertIn((0xEF, self.BUILDS[name][4]), cpu.calls)
            self.assertEqual(cpu.handler[0], cpu.SEG)
            cpu.calls.clear()
            cpu.vdi(2)
            self.assertIsNone(cpu.handler)
            self.assertIn((0x10, 3), cpu.calls)                 # the text mode from before

    def test_two_halves(self):
        """640x400 with 4 colors: one half of the lines in each frame, and only on a Mindset II."""
        cpu = self.cpus["second"]
        self.assertEqual(cpu.system, [0x4000, 0x0604])
        cpu.system.clear()
        cpu.frame()
        cpu.frame(0x100)
        cpu.vdi(2)
        self.assertEqual(cpu.system, [0x4210, 0x4211, 0x0600])
        for name, (image, *_) in self.started.items():
            cpu = GemCpu(image)
            cpu.second = False
            if name == "second":
                with self.assertRaises(EOFError):
                    cpu.vdi(1, numbers=[1] * 10 + [2])
                self.assertEqual((cpu.ended[0], cpu.calls), (0x4C01, []))
                self.assertIn("needs a Mindset II", cpu.printed)
            else:
                self.assertTrue(cpu.vdi(1, numbers=[1] * 10 + [2])[0][8])
                self.assertEqual(cpu.system, [])

    def test_no_bios(self):
        image = self.started["color"][0]
        cpu = GemCpu(image)
        cpu.mem[0xF8100] = 0
        self.assertEqual(cpu.vdi(1, numbers=[1] * 10 + [2])[0][6], 0)

    def test_bar_modes_and_clipping(self):
        for name, cpu, width, lines, black in self.each():
            cpu.vdi(23, numbers=[1])
            cpu.vdi(25, numbers=[1])
            cpu.vdi(114, (13, 20, 50, 30))
            want = {(x, y) for x in range(13, 51) for y in range(20, 31)}
            self.assertEqual(self.dots(name, 0, 15, 70, 35), want)
            self.assertEqual(self.pixel(name, 13, 20), black)
            cpu.vdi(32, numbers=[3])
            cpu.vdi(114, (13, 20, 50, 30))
            self.assertEqual(self.dots(name, 0, 15, 70, 35), set())
            cpu.vdi(129, (20, 22, 30, 25), [1])
            cpu.vdi(114, (-5, -5, 900, 900))
            self.assertEqual(len(self.dots(name, 0, 0, 100, 60)), 11 * 4)

    def test_colors(self):
        for name in ("color", "second"):
            cpu = self.cpus[name]
            cpu.vdi(23, numbers=[1])
            for color, value in ((0, 0), (1, 3), (2, 1), (3, 2)):
                cpu.vdi(25, numbers=[color])
                cpu.vdi(114, (8 * color, 40, 8 * color + 7, 41))
                for y in (40, 41):
                    self.assertEqual(self.pixel(name, 8 * color, y), value)
                    self.assertEqual(cpu.vdi(105, (8 * color, y))[1][:2], [value, color])
        cpu, seen = self.cpus["16"], set()
        cpu.vdi(23, numbers=[1])
        for color in range(16):
            cpu.vdi(25, numbers=[color])
            cpu.vdi(114, (8 * color, 40, 8 * color + 7, 41))
            seen.add(self.pixel("16", 8 * color, 40))
            self.assertEqual(cpu.vdi(105, (8 * color, 40))[1][1], color)
        self.assertEqual(len(seen), 16)

    def test_wide_pattern(self):
        rows = [0x8001, 0x1234, 0xF00F, 0x00FF] * 4             # the left and right 8 dots differ
        for name, cpu, width, lines, black in self.each():
            cpu.vdi(112, numbers=rows)
            cpu.vdi(23, numbers=[4])
            cpu.vdi(25, numbers=[1])
            for x1, x2 in ((3, 5), (18, 90), (100, 163)):
                cpu.vdi(114, (x1, 16, x2, 31))
                self.assertEqual(self.dots(name, x1, 16, x2, 31),
                                 {(x, 16 + n) for x in range(x1, x2 + 1) for n, row in enumerate(rows)
                                  if row >> 15 - x % 16 & 1})

    def test_pattern_in_colors(self):
        """A pattern with 16 words for each plane brings its own colors, whatever the fill color is."""
        for name, cpu, width, lines, black in self.each():
            depth = self.BUILDS[name][3]
            some = random.Random(2)
            rows = [some.getrandbits(16) for _ in range(16 * depth)]
            cpu.vdi(112, numbers=rows)
            cpu.vdi(25, numbers=[1])
            for mode, x1, x2 in ((1, 3, 5), (1, 18, 90), (2, 101, 163), (3, 7, 60), (4, 7, 60)):
                cpu.vdi(32, numbers=[1])
                cpu.vdi(23, numbers=[1])
                cpu.vdi(114, (x1 + 9, 10, x2, 40))              # something to draw on
                cpu.vdi(23, numbers=[4])
                cpu.vdi(32, numbers=[mode])
                before = {(x, y): self.pixel(name, x, y) for x in range(x1 - 1, x2 + 2) for y in range(16, 36)}
                cpu.vdi(114, (x1, 17, x2, 34))
                for (x, y), old in before.items():
                    new = sum((rows[16 * p + y % 16] >> 15 - x % 16 & 1) << p for p in range(depth))
                    want = {1: new, 2: new or old, 3: old ^ new, 4: old if new else black}[mode]
                    if not (x1 <= x <= x2 and 17 <= y <= 34):
                        want = old
                    self.assertEqual(self.pixel(name, x, y), want, (name, mode, x, y))
            cpu.vdi(32, numbers=[1])
            cpu.vdi(112, numbers=[0xFFFF] * 16)                 # and back to one color
            cpu.vdi(114, (0, 100, 40, 120))
            self.assertEqual({self.pixel(name, x, 110) for x in range(41)}, {black})

    def test_thick_lines(self):
        for name, cpu, width, lines, black in self.each():
            cpu.vdi(17, numbers=[1])
            cpu.vdi(16, (11, 0))
            for y in (30, 90):
                cpu.vdi(3)
                cpu.vdi(6, (20, y, 80, y))
                got = self.dots(name, 0, 0, width - 1, lines - 1)
                rows = sorted({b for a, b in got})
                self.assertEqual({a for a, b in got}, set(range(20, 81)), name)
                self.assertEqual(rows, list(range(rows[0], rows[-1] + 1)))
                self.assertLessEqual(abs(rows[0] + rows[-1] - 2 * y), 1, (name, rows))
                cpu.vdi(3)
                cpu.vdi(6, (50, y, 50, y + 20))
                self.assertEqual(self.dots(name, 0, 0, width - 1, lines - 1),
                                 {(a, b) for a in range(45, 56) for b in range(y, y + 21)})

    def test_lines(self):
        for name, cpu, width, lines, black in self.each():
            cpu.vdi(17, numbers=[1])
            for points in ((10, 10, 30, 15), (30, 40, 25, 60), (50, 10, 50, 30), (90, 50, 60, 50)):
                cpu.vdi(6, points)
                x1, y1, x2, y2 = points
                got = self.dots(name, min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2))
                self.assertLessEqual({(x1, y1), (x2, y2)}, got)
                self.assertEqual(len(got), max(abs(x1 - x2), abs(y1 - y2)) + 1)
            cpu.vdi(6, (-3000, -3000, 3000, 3000))              # must stay on the screen
            self.assertTrue(self.pixel(name, 100, 100))

    def test_shapes(self):
        for name, cpu, width, lines, black in self.each():
            for op, numbers in ((23, [1]), (25, [1]), (104, [0])):
                cpu.vdi(op, numbers=numbers)
            cpu.vdi(9, (100, 100, 140, 100, 100, 140))
            self.assertAlmostEqual(len(self.dots(name, 90, 90, 150, 150)), 41 * 42 / 2, delta=3)
            cpu.vdi(11, (200, 100, 0, 0, 40, 0), sub=4)
            tall = 40 * 338 / 372 * 320 / width * lines / 200
            self.assertAlmostEqual(len(self.dots(name, 150, 50, 250, 150)), 3.14 * 40 * tall, delta=130)

    def test_text(self):
        for name, cpu, width, lines, black in self.each():
            twice = lines // 200
            cpu.vdi(8, (16, 50), [ord("A"), ord("B")])
            top = 50 - (6 if lines == 200 else 13)
            got = self.dots(name, 10, 40 - twice * 8, 60, 70)
            want = {(16 + 8 * n + bit, top + y) for n, c in enumerate(b"AB") for bit in range(8)
                    for y in range(8 * twice) if c >> 7 - bit & 1}
            self.assertEqual(got, want)
            for x in range(100, 116):                           # any place in a word, and clipped
                for x1, x2 in ((0, width - 1), (107, 121)):
                    cpu.vdi(3)
                    cpu.vdi(129, (x1, 0, x2, lines - 1), [1])
                    cpu.vdi(8, (x, 50), list(b"TRASH"))
                    self.assertEqual(self.dots(name, 90, top, 160, top), {
                        (x + 8 * n + bit, top) for n, c in enumerate(b"TRASH") for bit in range(8)
                        if c >> 7 - bit & 1 and x1 <= x + 8 * n + bit <= x2}, (name, x, x1))
            self.assertEqual(cpu.vdi(116, numbers=[65] * 5)[2][:4], [0, 0, 40, 0])

    def test_copy(self):
        for name, cpu, width, lines, black in self.each():
            for n in range(300):
                cpu.mem[cpu.SCREEN * 16 + n * 37 % 4000] = n * 73 & 0xFF
            screen = struct.pack("<10H", *[0] * 10)
            cpu.mem[0x40000:0x40014] = screen
            for right, bottom, chip in ((59, 39, True), (36, 5, False)):    # large ones are for the graphics chip
                for dx, dy in ((3, 1), (-4, -2), (17, 0), (-3, 0)):         # source and target overlap
                    before = {(x, y): self.pixel(name, x, y) for x in range(5, right + 1) for y in range(3, bottom + 1)}
                    cpu.calls.clear()
                    cpu.vdi(109, (5, 3, right, bottom, 5 + dx, 3 + dy, right + dx, bottom + dy), [3],
                            pointers=(0, 0x4000, 0, 0x4000))
                    self.assertEqual({(x, y): self.pixel(name, x + dx, y + dy) for x, y in before}, before)
                    # On the Mindset II even lines cannot become odd ones there, if the places overlap
                    self.assertEqual((0xEF, 0x800) in cpu.calls, chip and not (name == "second" and dy % 2))
                    self.assertEqual(cpu.target, cpu.SCREEN)

    def test_copy_in_a_large_picture(self):
        """GEM Paint's page has 480x544 dots: up to 128 KB, more than one segment."""
        for name, cpu, width, lines, black in self.each():
            depth = self.BUILDS[name][3]
            for n in range(300):
                cpu.mem[cpu.SCREEN * 16 + n * 37 % 4000] = n * 73 & 0xFF
            cpu.mem[0x40000:0x40014] = struct.pack("<10H", *[0] * 10)
            cpu.mem[0x40100:0x40114] = struct.pack("<10H", 0x26, 0xA000, 480, 544, 30, 0, depth, 0, 0, 0)

            def page(x, y):
                byte = cpu.mem[0xA0026 + 60 * depth * y + x * depth // 8]
                return byte >> 8 - depth - x * depth % 8 & (1 << depth) - 1
            screen, large = (0, 0x4000), (0x100, 0x4000)
            old = {(x, y): self.pixel(name, x, y) for x in range(5, 50) for y in range(12)}
            for top in (270, 530):                              # on both sides of 64 KB
                cpu.vdi(109, (5, 0, 49, 11, 400, top, 444, top + 11), [3], pointers=screen + large)
                self.assertEqual({(x, y): page(x + 395, y + top) for x, y in old}, old, (name, top))
            for to in (532, 527):                               # source and target overlap
                cpu.vdi(109, (400, 530, 444, 541, 403, to, 447, to + 11), [3], pointers=large * 2)
                self.assertEqual({(x, y): page(x + 398, y + to) for x, y in old}, old, (name, to))
                cpu.vdi(109, (403, to, 447, to + 11, 400, 530, 444, 541), [3], pointers=large * 2)
            cpu.vdi(3)
            cpu.vdi(109, (400, 530, 444, 541, 100, 60, 144, 71), [3], pointers=large + screen)
            self.assertEqual({(x, y): self.pixel(name, x + 95, y + 60) for x, y in old}, old, name)

    def test_copy_from_memory(self):
        """From the first byte of a segment, at every shift. What is before it must not matter."""
        for name, cpu, width, lines, black in self.each():
            depth = self.BUILDS[name][3]
            data = random.Random(2).randbytes(4 * 8 * depth)
            cpu.mem[0x40000:0x40014] = bytes(20)
            cpu.mem[0x40100:0x40114] = struct.pack("<10H", 0, 0x5000, 32, 8, 2, 0, depth, 0, 0, 0)
            cpu.mem[0x50000:0x50000 + len(data)] = data
            cpu.mem[0x4FFF0:0x50000] = cpu.mem[0x60000:0x60010] = b"\xFF" * 16
            for sx in (0, 5):
                for x in range(40, 57):
                    cpu.vdi(3)
                    cpu.vdi(109, (sx, 0, 31, 7, x, 9, x + 31 - sx, 16), [3], pointers=(0x100, 0x4000, 0, 0x4000))
                    want = {(x + n - sx, 9 + y) for y in range(8) for n in range(sx, 32)
                            if data[y * 4 * depth + n * depth // 8] >> 8 - depth - n * depth % 8 & black}
                    self.assertEqual(self.dots(name, 30, 7, 95, 18), want, (name, sx, x))

    def test_text_effects(self):
        """Light text keeps the same dots of the screen wherever it begins; a line goes under all of it."""
        for name, cpu, width, lines, black in self.each():
            cpu.vdi(23, numbers=[1])
            for x in range(40, 57):
                pictures = []
                for effect in (0, 2, 8):
                    cpu.vdi(3)
                    cpu.vdi(106, numbers=[effect])
                    cpu.vdi(8, (x, 50), list(b"TRASH"))
                    pictures.append(self.dots(name, 30, 30, 110, 60))
                plain, light, under = pictures
                self.assertTrue(light < plain < under)
                self.assertEqual(len({(a + b) % 2 for a, b in light}), 1)
                if x == 40:
                    odd = {(a + b) % 2 for a, b in light}
                self.assertEqual({(a + b) % 2 for a, b in light}, odd)
                line = {b for _, b in under - plain}
                self.assertEqual({a for a, b in under if b in line}, set(range(x, x + 40)))

    def test_text_heights(self):
        """GEM adds the height to the top of a line: it is one more than the distance to the baseline."""
        for name, cpu, width, lines, black in self.each():
            small, normal = (5, 7) if lines == 200 else (10, 14)
            self.assertEqual(self.started[name][2][2][:4:2] + self.started[name][2][2][1:4:2], [6, 8, small, normal], name)
            for points, height in ((8, small), (10, normal), (20, 2 * normal)):
                _, numbers, sizes = cpu.vdi(107, numbers=[points])
                self.assertEqual((numbers[0], sizes[1]), (points, height), name)
                cpu.vdi(12, (0, height))
                self.assertEqual(cpu.vdi(107, numbers=[points])[2][:4], sizes[:4], name)
                self.assertEqual(cpu.vdi(12, (0, height))[2][:4], sizes[:4], name)
            cpu.vdi(12, (0, normal))
            top = 100
            cpu.vdi(8, (16, top + normal), [ord("A")])          # as GEM's menus and dialogs place it
            self.assertGreaterEqual(min(y for _, y in self.dots(name, 0, 60, 60, 160)), top, name)

    def test_loaded_fonts(self):
        """A real font of the wanted size is better than a smaller one at double size, in any order."""
        def font(points, top, wide, following):
            head = struct.pack("<2H32s", 2, points, b"Swiss")
            head += struct.pack("<16H", 32, 127, top, top, 1, 2, 3, wide, wide, 0, 1, 1, 1, 0x5555, 0x5555, 8)
            head += struct.pack("<8H", 0, 0, 0x200, 0x6000, 0x400, 0x6000, wide * 12, top + 4)
            return head + struct.pack("<2H", *following)
        for order in ((18, 36), (36, 18)):
            self.setUp()
            for name, cpu, width, lines, black in self.each():
                for n, points in enumerate(order):
                    data = font(points, points - 4, points // 2 + 1, (0, 0x6010) if not n else (0, 0))
                    at = 0x60000 + 0x100 * n
                    cpu.mem[at:at + len(data)] = data
                self.assertEqual(cpu.vdi(119, pointers=(0x6000,))[1][0], 1)
                cpu.vdi(21, numbers=[2])
                for wanted, points, wide in ((18, 18, 10), (35, 18, 10), (36, 36, 19), (71, 36, 19), (72, 72, 38)):
                    _, numbers, sizes = cpu.vdi(107, numbers=[wanted])
                    self.assertEqual((numbers[0], sizes[0]), (points, wide), (name, order, wanted))

    def test_mouse(self):
        for name, cpu, width, lines, black in self.each():
            for op, at in ((125, 0x100), (126, 0x200)):
                cpu.vdi(op, pointers=(at, 0xF000, 0, 0))
            empty = 0xFFFF
            cpu.vdi(122, numbers=[0])
            shown = self.dots(name, width // 2 - 20, 80, width // 2 + 20, 220)
            self.assertTrue(shown)
            cpu.mouse.append((0x303F, empty, empty, 5, 3))      # in socket B
            cpu.frame()
            down, across = 3 * lines // 200, 5 * width // 320
            self.assertEqual(cpu.told, [(0x200, width // 2 + across, lines // 2 + down)])
            self.assertEqual(self.dots(name, width // 2 - 20, 80, width // 2 + 30, 230), {(x + across, y + down) for x, y in shown})
            cpu.mouse.append((0x203F, empty, empty, 0, 0))      # its left button
            cpu.frame()
            self.assertEqual(cpu.told[1:], [(0x100, 1, cpu.told[1][2])])
            control, numbers, points = cpu.vdi(124)
            self.assertEqual((numbers[0], points[:2]), (1, [width // 2 + across, lines // 2 + down]))
            cpu.vdi(123)
            self.assertEqual(self.dots(name, width // 2 - 20, 80, width // 2 + 30, 230), set())

    def test_planes(self):
        """From planes to the screen's form and back, between two places and in the same one."""
        for name, cpu, width, lines, black in self.each():
            depth = self.BUILDS[name][3]
            data = random.Random(1).randbytes(4 * 16 * depth)
            for there in (0x5000, 0x6000):
                for at, place, standard in ((0x100, 0x5000, 1), (0x200, there, 0)):
                    cpu.mem[0x40000 + at:0x40014 + at] = struct.pack("<10H", 0, place, 32, 16, 2, standard, depth, 0, 0, 0)
                cpu.mem[0x50000:0x50000 + len(data)] = data
                cpu.vdi(110, pointers=(0x100, 0x4000, 0x200, 0x4000))
                for n in range(32 * 16):
                    value = sum((data[4 * 16 * p + n // 16 * 2 + 1 - n // 8 % 2] >> 7 - n % 8 & 1) << p
                                for p in range(depth))
                    byte = cpu.mem[there * 16 + n * depth // 8]
                    self.assertEqual(byte >> 8 - depth - n * depth % 8 & black, value, (name, n))
                cpu.vdi(110, pointers=(0x200, 0x4000, 0x100, 0x4000))
                self.assertEqual(cpu.mem[0x50000:0x50000 + len(data)], data)

    def test_form_that_was_not_filled_in(self):
        """GEM Paint's "Make Pattern" says neither 0 nor 1: that means the screen's form."""
        for name, cpu, width, lines, black in self.each():
            depth, answers = self.BUILDS[name][3], []
            data = random.Random(2).randbytes(2 * 16 * depth)
            for form in (0, 0x2FDB):
                cpu.mem[0x40100:0x40114] = struct.pack("<10H", 0, 0x5000, 16, 16, 1, form, depth, 0, 0, 0)
                cpu.mem[0x50000:0x50000 + len(data)] = data
                cpu.vdi(110, pointers=(0x100, 0x4000, 0x100, 0x4000))
                answers.append(bytes(cpu.mem[0x50000:0x50000 + len(data)]))
                self.assertEqual(struct.unpack_from("<H", cpu.mem, 0x4010A)[0], 1)
            self.assertEqual(*answers, name)

    def test_large_planes(self):
        """In place, with a picture that is bigger than the driver's buffers."""
        for name, across, down in (("color", 3, 700), ("16", 31, 34)):
            cpu, depth = self.cpus[name], self.BUILDS[name][3]
            words = across * down
            self.assertGreater(2 * words * depth, 8192)
            data = random.Random(3).randbytes(2 * words * depth)
            for at, standard in ((0x100, 1), (0x200, 0)):
                cpu.mem[0x40000 + at:0x40014 + at] = struct.pack(
                    "<10H", 6, 0x6000, across * 16, down, across, standard, depth, 0, 0, 0)
            cpu.mem[0x60000:0x60000 + len(data) + 12] = b"before" + data + b"behind"
            cpu.vdi(110, pointers=(0x100, 0x4000, 0x200, 0x4000))
            for n in range(0, words * 16, 7):
                value = sum((data[2 * words * p + n // 16 * 2 + 1 - n // 8 % 2] >> 7 - n % 8 & 1) << p
                            for p in range(depth))
                byte = cpu.mem[0x60006 + n * depth // 8]
                self.assertEqual(byte >> 8 - depth - n * depth % 8 & (1 << depth) - 1, value, (name, n))
            cpu.vdi(110, pointers=(0x200, 0x4000, 0x100, 0x4000))
            self.assertEqual(cpu.mem[0x60000:0x60000 + len(data) + 12], b"before" + data + b"behind")

    def test_keys(self):
        cpu = self.cpus["color"]
        cpu.vdi(33, numbers=[4, 2])                             # do not wait for a key
        self.assertEqual(cpu.vdi(31, numbers=[-1, 0])[0][4], 0)
        cpu.keys.append(0x1E61)
        control, numbers, _ = cpu.vdi(31, numbers=[-1, 0])
        self.assertEqual((control[4], numbers[0]), (1, 0x1E61))


class Tutorial(unittest.TestCase):
    ROOT = os.path.join(TOOLS, "..")
    DOC = "first-game.md"
    GAME = os.path.join(ROOT, "examples", "first-game")
    STEPS = ("step1", "step2", "step3", "catch")

    def prepare(self, folder):
        """Put files that the sources include into this folder."""

    def test_code_in_the_text_matches_the_sources(self):
        with open(os.path.join(self.ROOT, "docs", self.DOC), encoding="utf-8") as f:
            blocks = re.findall(r"```asm\n(.*?)\n```", f.read(), re.S)
        sources = []
        for name in self.STEPS:
            with open(os.path.join(self.GAME, name + ".asm"), encoding="utf-8") as f:
                sources.append(f.read())
        self.assertGreater(len(blocks), 10)
        for block in blocks:
            self.assertTrue(any(block in s for s in sources), block)

    @unittest.skipUnless(shutil.which("yasm") or shutil.which("nasm"), "needs yasm or nasm")
    def test_sources_assemble_and_fit_a_cartridge(self):
        with tempfile.TemporaryDirectory() as d:
            self.prepare(d)
            for name in self.STEPS:
                com = os.path.join(d, name + ".com")
                shutil.copy(os.path.join(self.GAME, name + ".asm"), d)
                subprocess.run([shutil.which("yasm") or shutil.which("nasm"), "-f", "bin", name + ".asm", "-o", com],
                               cwd=d, check=True)
                with open(com, "rb") as f:
                    program = f.read()
                self.assertEqual(makecart.missing_calls(program), [])
                self.assertEqual(len(makecart.build(program)), 0x4000)


class SecondTutorial(Tutorial):
    DOC = "second-game.md"
    GAME = os.path.join(Tutorial.ROOT, "examples", "second-game")
    STEPS = ("step1", "step2", "step3", "step4", "gemcave")

    def level(self):
        with open(os.path.join(self.GAME, "level.json"), encoding="utf-8") as f:
            return f.read()

    def prepare(self, folder):
        with open(os.path.join(folder, "level.asm"), "w", encoding="ascii") as f:
            f.write(makelevel.level_asm(makelevel.load(self.level())))

    def test_level_opens_in_the_editor(self):
        got = run_js(self, page_core("leveleditor.html"),
                     "return Mindset.toAsm(Mindset.parse(%s), 'level');" % json.dumps(self.level()))
        self.assertEqual(got, makelevel.level_asm(makelevel.load(self.level())))

    def test_level_keeps_the_rules_in_the_text(self):
        level = makelevel.load(self.level())
        rows = [level.map[i:i + level.width] for i in range(0, len(level.map), level.width)]
        kinds = [level.types[n] for n in level.map]
        self.assertEqual((level.tile, level.width % 20, level.height), (16, 0, 12))
        self.assertEqual((kinds.count(6), kinds.count(3), level.map.count(6)), (1, 10, 1))
        edge = rows[0] + rows[-1] + bytes(r[0] for r in rows) + bytes(r[-1] for r in rows)
        self.assertEqual({level.types[n] for n in edge}, {1})


class ThirdTutorial(Tutorial):
    DOC = "third-game.md"
    GAME = os.path.join(Tutorial.ROOT, "examples", "third-game")
    STEPS = ("step1", "step2", "step3", "step4", "reefrun")
    SOUNDS = ("coin", "hit", "powerup")

    def read(self, name):
        with open(os.path.join(self.GAME, name), encoding="utf-8") as f:
            return f.read()

    def prepare(self, folder):
        for name in ("reef", "fish", "letters", "big", "tune", *self.SOUNDS):
            shutil.copy(os.path.join(self.GAME, name + ".asm"), folder)

    def test_data_comes_from_the_projects(self):
        self.assertEqual(self.read("reef.asm"), makelevel.level_asm(makelevel.load(self.read("reef.json")), "reef"))
        self.assertEqual(self.read("tune.asm"), makesound.sound_asm(makesound.parse_song(self.read("tune.txt")), "tune"))
        for name in self.SOUNDS:
            self.assertEqual(self.read(name + ".asm"), makesound.sound_asm(makesound.SFX[name][1](), name))
        for page, name in (("spriteeditor", "fish"), ("fonteditor", "letters"), ("fonteditor", "big")):
            got = run_js(self, page_core(page + ".html"), "return Mindset.toAsm(Mindset.parse(%s), '%s');"
                         % (self.read(name + ".json"), name))
            self.assertEqual(got, self.read(name + ".asm"))

    def test_the_text_shows_the_tune(self):
        with open(os.path.join(self.ROOT, "docs", self.DOC), encoding="utf-8") as f:
            self.assertIn(self.read("tune.txt").strip(), f.read())

    def test_level_keeps_the_rules_in_the_text(self):
        level, fish = makelevel.load(self.read("reef.json")), json.loads(self.read("fish.json"))
        self.assertEqual(level.palette, fish["words"])
        rows = [[level.types[n] for n in level.map[i:i + level.width]] for i in range(0, len(level.map), level.width)]
        self.assertEqual((level.tile, level.height, set(rows[10] + rows[11])), (16, 12, {0}))
        per_column = [sum(row[x] > 0 for row in rows) for x in range(level.width)]
        self.assertLessEqual(max(sum(per_column[x:x + 22]) for x in range(level.width)), 12)
        self.assertEqual(sum(row.count(1) for row in rows), 51)

    @unittest.skipUnless(shutil.which("yasm"), "reads yasm's listing")
    def test_no_386_jumps(self):
        """Yasm writes these without a word when a conditional jump is too far, even with cpu 186."""
        with tempfile.TemporaryDirectory() as d:
            for step in self.STEPS:
                listing = os.path.join(d, "l.lst")
                subprocess.run(["yasm", "-f", "bin", "-I", self.GAME + "/", os.path.join(self.GAME, step + ".asm"),
                                "-l", listing, "-o", os.path.join(d, "x.com")], check=True)
                with open(listing) as f:
                    self.assertEqual([line for line in f if re.match(r" *\d+ [0-9A-F]{8} 0F8", line)], [])


@unittest.skipUnless(ASSEMBLER, "needs yasm or nasm")
class Games(unittest.TestCase):
    """The download with the three games."""

    @classmethod
    def setUpClass(cls):
        cls.files = makegames.files()

    def test_cartridges_start(self):
        for name in ("games", "catch", "gemcave", "reefrun"):
            self.assertTrue(makecart.describe(self.files[name + ".bin"])[1], name)

    def test_floppy(self):
        image = self.files["games.img"]
        self.assertEqual(len(image), 368640)
        held = {path: data for path, _, _, data in makedisk.read(image)}
        self.assertEqual(list(held), ["MINIDOS.SYS", "PLAY.COM", "README.TXT", "CATCH.COM", "GEMCAVE.COM", "REEFRUN.COM"])
        self.assertEqual(image[12 * 512:][:len(held["MINIDOS.SYS"])], held["MINIDOS.SYS"])  # where the boot sector looks
        self.assertIn(b"PLAY.COM\0", held["MINIDOS.SYS"])
        self.assertNotIn(b"TEST.COM", held["MINIDOS.SYS"])
        play = held["PLAY.COM"]
        entry = 4 + makecart.MENU_TEXT + 1
        table = play.index(b"Star Catcher") - 4
        for i, (title, _, name) in enumerate(makegames.GAMES):
            at, = struct.unpack_from("<H", play, table + i * entry)
            self.assertEqual(play[at - 0x100:].split(b"\0")[0], name.upper().encode() + b".COM")
            self.assertEqual(held[name.upper() + ".COM"], self.files[name + ".com"], title)

    def test_menu_has_no_386_jumps(self):
        if not shutil.which("yasm"):
            self.skipTest("reads yasm's listing")
        with tempfile.TemporaryDirectory() as d:
            listing = os.path.join(d, "l")
            subprocess.run(["yasm", "-f", "bin", "-D", "DISK", os.path.join(TOOLS, "examples", "cartmenu.asm"),
                            "-o", os.path.join(d, "x"), "-l", listing], check=True)
            with open(listing) as f:
                self.assertNotRegex(f.read(), r"(?m)^ *\d+ [0-9A-F]{8} 0F8")

    def test_folder_and_zip(self):
        with tempfile.TemporaryDirectory() as d, mock.patch("sys.stdout"):
            folder = os.path.join(d, "games")
            with mock.patch("sys.argv", ["makegames.py", folder]):
                makegames.main()
                with self.assertRaises(ToolError):
                    makegames.main()                            # never replaces a folder
            with zipfile.ZipFile(os.path.join(folder, "mindset-games.zip")) as z:
                self.assertEqual({n.split("/")[1]: z.read(n) for n in z.namelist()}, self.files)
        self.assertTrue(all(len(line) < 80 for line in makegames.README.splitlines()))


if __name__ == "__main__":
    unittest.main()
