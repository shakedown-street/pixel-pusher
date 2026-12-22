import unittest

from PIL import Image

from pixels import Grid, clean_path, joint, line_points, pack, preview, snap

PALETTE = {'ink': '#111', 'rose': '#f58'}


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
        frames = [Image.new("RGBA", (3, 2), (i, 0, 0, 255)) for i in range(3)]
        sheet = pack(frames, 2)
        self.assertEqual(sheet.size, (6, 4))
        self.assertEqual(sheet.crop((0, 2, 3, 4)), frames[2])
        self.assertIsNone(sheet.crop((3, 2, 6, 4)).getbbox())
        with self.assertRaises(ValueError):
            pack([frames[0], sheet], 2)

    def test_zoom(self):
        f = Image.new("RGBA", (4, 3))
        f.putpixel((1, 2), (255, 0, 0, 255))
        original = f.copy()
        for bad in (0, -1, 1.5):
            with self.assertRaises(ValueError):
                preview(f, bad)
        zoom = preview(f, 3)
        for y in range(f.height):
            for x in range(f.width):
                tile = zoom.crop((3*x, 3*y, 3*x+3, 3*y+3))
                self.assertEqual(tile.getcolors(), [(9, f.getpixel((x, y)))])
        preview(f, grid=True)
        self.assertEqual(f, original)
