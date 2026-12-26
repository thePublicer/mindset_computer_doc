"""Run from the repository root:  python3 -m unittest discover tools/tests"""
import os
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import blitinfo, bootrom, makedisk, makeimage, makesound, palette  # noqa: E401,E402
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
        self.assertEqual(makesound.count_for(100, 1), 655)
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
        self.assertEqual(struct.unpack_from("<H", table, 2)[0], round(440 * 6.5536))
        self.assertEqual(s.events[-1][2][10:14], bytes(4))     # ends silent

    def test_song_errors(self):
        for bad in ("", "1: H4", "5: C4", "mode 2\n1: C4", "speed 3", "1: C4/x", "1: C4/nan"):
            with self.assertRaises(ToolError, msg=bad):
                makesound.parse_song(bad)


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
