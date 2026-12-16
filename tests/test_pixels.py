import unittest

from PIL import ImageColor

from pixels import Grid, clean_path, joint, line_points, pack, preview, snap
from pixels.demo import PALETTE, frame


class PixelTests(unittest.TestCase):
    def test_lines_all_octants(self):
        for x in range(-10, 11):
            for y in range(-10, 11):
                a, b = (0, 0), (x, y)
                path = line_points(a, b)
                self.assertEqual(path, line_points(b, a)[::-1])
                self.assertEqual((path[0], path[-1]), (a, b))
                n = max(abs(x), abs(y))
                self.assertEqual(len(path), n + 1)
                for i, (u, v) in enumerate(path):
                    self.assertLessEqual(2 * abs(n * u - i * x), n)
                    self.assertLessEqual(2 * abs(n * v - i * y), n)

    def test_elbows(self):
        path = [(0, 0), (1, 0), (1, 0), (1, 1), (2, 1), (2, 2)]
        self.assertEqual(clean_path(path), [(0, 0), (1, 1), (2, 2)])
        for clean in (True, False):
            g = Grid(3, 3, PALETTE)
            g.stroke(path, "ink", clean=clean)
            self.assertEqual(g.image.getpixel((1, 0))[3], 0 if clean else 255)

    def test_grid(self):
        g = Grid(5, 5, PALETTE)
        with self.assertRaises(TypeError):
            g.pixel((1.2, 2), "rose")
        self.assertEqual(snap(-1.5, 2.5), (-1, 3))
        self.assertEqual(joint((2, 2), 2, 0), (4, 2))
        g.pixel((2, 2), "rose")
        g.outline("ink")
        self.assertEqual(g.image.getchannel("A").histogram()[255], 5)
        self.assertEqual(g.image.getpixel((2, 2)), g.colors["rose"])

    def test_sheet(self):
        frames = [frame(i) for i in range(8)]
        sheet = pack(frames, 3)
        self.assertEqual(sheet.size, (96, 96))
        self.assertIsNone(sheet.crop((64, 64, 96, 96)).getbbox())
        allowed = {ImageColor.getcolor(c, "RGBA") for c in PALETTE.values()}
        for i, f in enumerate(frames):
            x, y = i % 3 * 32, i // 3 * 32
            self.assertEqual(sheet.crop((x, y, x + 32, y + 32)), f)
            self.assertTrue(all(c in allowed or c == (0, 0, 0, 0)
                                for _, c in f.getcolors()))
        with self.assertRaises(ValueError):
            pack([frames[0], sheet], 2)

    def test_zoom(self):
        f = frame(0)
        original = f.copy()
        for bad in (0, -1, 1.5):
            with self.assertRaises(ValueError):
                preview(f, bad)
        zoom = preview(f, 3)
        for y in range(32):
            for x in range(32):
                tile = zoom.crop((3*x, 3*y, 3*x+3, 3*y+3))
                self.assertEqual(tile.getcolors(), [(9, f.getpixel((x, y)))])
        preview(f, grid=True)
        self.assertEqual(f, original)
