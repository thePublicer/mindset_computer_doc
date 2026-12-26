"""Run from the repository root:  python3 -m unittest discover tools/tests"""
import os
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import blitinfo, bootrom, makedisk, makeimage, makesound, midi, palette  # noqa: E401,E402
from mindset import (MODES, ToolError, pack_rows, palette_word, read_png,  # noqa: E402
                     unpack_rows, word_rgb, write_png)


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
        for bad in ("", "1: H4", "5: C4", "mode 2\n1: C4", "speed 3", "1: C4/x", "1: C4/nan"):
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
        return [(round(a, 3), round(b, 3), p) for a, b, p, _ in midi.read_notes(smf(*tracks, **kw))[0]]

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


if __name__ == "__main__":
    unittest.main()
