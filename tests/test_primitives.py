import unittest

from PIL import Image

from pixels import Grid


def grid(w=9, h=9):
    return Grid(w, h, {"a": "#000", "b": "#fff", "ink": "#246", "clear": "#0000"})


def cells(g, key):
    w, h = g.image.size
    return {(x, y) for y in range(h) for x in range(w)
            if g.image.getpixel((x, y)) == g.colors[key]}


class PrimitiveTests(unittest.TestCase):
    def test_boxes(self):
        g = grid()
        g.rect((1, 1), (-1, 0), "a")
        self.assertEqual(cells(g, "a"), {(0, 0), (0, 1), (1, 0), (1, 1)})
        g.rounded_rect((0, 0), (4, 4), 2, "b")
        self.assertEqual(cells(g, "a"), {(0, 0)})
        self.assertEqual(len(cells(g, "b")), 21)

    def test_ellipses(self):
        g = grid()
        g.ellipse((4, 4), radius=(3, 2), color="a")
        self.assertEqual(g.image.getbbox(), (1, 2, 8, 7))
        self.assertEqual(cells(g, "a"), {(8-x, 8-y) for x, y in cells(g, "a")})
        g.circle((4, 4), 0, "b")
        self.assertEqual(cells(g, "b"), {(4, 4)})
        g.ellipse((1, 1), (0, 1), "ink")
        self.assertEqual(cells(g, "ink"), {(1, 0), (1, 1), (1, 2)})

    def test_fill_and_clip(self):
        g = grid(5, 3)
        mask = grid(5, 3)
        mask.rect((0, 0), (4, 2), "a")
        mask.stroke([(2, 0), (2, 2)], "clear")
        g.pixel((1, 0), "ink")
        g.pixel((0, 1), "ink")
        with g.clip(mask.image):
            g.flood_fill((1, 1), "a")
        self.assertEqual(cells(g, "a"), {(1, 1), (0, 2), (1, 2)})
        g.flood_fill((-1, 0), "b")
        self.assertFalse(cells(g, "b"))

    def test_mirror_and_nested_clip(self):
        g = grid(6, 5)
        with g.mirror("both"), g.clip(Image.new("L", (6, 5), 1)):
            g.pixel((1, 1), "a")
            with g.clip(g.image):
                g.rect((0, 0), (5, 4), "b")
            g.pixel((0, 0), "a")
        self.assertEqual(cells(g, "b"), {(1, 1), (4, 1), (1, 3), (4, 3)})
        self.assertEqual(len(cells(g, "a")), 4)
        g.pixel((0, 0), "clear")
        self.assertEqual(len(cells(g, "a")), 3)

    def test_curves_and_width(self):
        g = grid()
        g.arc((4, 4), 3, 0, 90, "ink")
        self.assertEqual(g.image.getbbox(), (4, 4, 8, 8))
        g.stroke([(2, 2), (5, 2)], "a", width=3)
        self.assertEqual(cells(g, "a"), {(x, y) for x in range(1, 7) for y in range(1, 4)})
        for path in [[(0, 8), (4, 0), (8, 8)], [(0, 8), (0, 0), (8, 0), (8, 8)]]:
            a, b = grid(), grid()
            a.bezier(path, "a")
            b.bezier(reversed(path), "a")
            self.assertEqual(a.image, b.image)
            self.assertTrue({path[0], path[-1]} <= cells(a, "a"))
            self.assertIn((4, 4 if len(path) == 3 else 2), cells(a, "a"))

    def test_gradients(self):
        for direction, start, end in [
            ("down", (1, 0), (1, 2)), ("up", (1, 2), (1, 0)),
            ("left", (2, 1), (0, 1)), ("right", (0, 1), (2, 1)),
        ]:
            g = grid(3, 3)
            g.gradient("a", "b", direction=direction)
            self.assertIn(start, cells(g, "a"))
            self.assertIn(end, cells(g, "b"))
            self.assertEqual(g.image.getpixel((1, 1)), (128, 128, 128, 255))
            g.gradient("a", "b", direction, dither=True)
            self.assertEqual(len(cells(g, "a") | cells(g, "b")), 9)

    def test_patterns(self):
        g = grid(4, 4)
        g.dither("a", "b")
        self.assertEqual(cells(g, "b"), {(x, y) for x in range(4) for y in range(4)
                                         if (x+y) % 2 == 0})
        g.dither("a", "b", pattern="bayer", density=0.25)
        self.assertEqual(len(cells(g, "b")), 4)
        a, b = grid(), grid()
        for target in (a, b):
            target.scatter("a", density=0.15, seed=42)
        self.assertEqual(a.image, b.image)
        self.assertTrue(0 < len(cells(a, "a")) < 81)

    def test_selective_outline(self):
        g = grid()
        g.pixel((3, 3), "a")
        g.pixel((4, 3), "b")
        g.outline("ink", only={"a"})
        self.assertEqual(cells(g, "ink"), {(3, 2), (3, 4), (2, 3)})
        self.assertEqual(cells(g, "b"), {(4, 3)})

    def test_invalid_arguments(self):
        g = grid()
        with self.assertRaises(TypeError):
            g.rect((0, 1.5), (1, 2), "a")
        with self.assertRaises(ValueError):
            g.circle((1, 1), -1, "a")
        with self.assertRaises(ValueError):
            g.stroke([(1, 1)], "a", width=0)
        with self.assertRaises(ValueError):
            g.scatter("a", 1.1)
        with self.assertRaises(ValueError):
            g.gradient("a", "b", "sideways")
