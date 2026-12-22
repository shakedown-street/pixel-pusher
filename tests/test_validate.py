import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

from pixels import Animation, Atlas, Grid, Sprite, Texture, validate
from tests.fixtures import orchard


def pose(x):
    sprite = Sprite(9, 7).anchor("feet", (4, 5))
    sprite.layer("body").paste(Image.new("RGB", (2, 2), "red"), (x, 2))
    return sprite


class ValidationTests(unittest.TestCase):
    def test_palette_across_frames(self):
        a = Image.new("RGBA", (3, 3), (0, 5, 2, 255))
        b = Image.new("RGBA", (3, 3), (90, 80, 70, 0))
        b.putpixel((1, 1), (2, 6, 3, 254))
        report = validate([a, b])
        size, variation = report.check_palette(max_colors=1)
        self.assertEqual(size.code, "palette_size")
        self.assertEqual(variation.code, "color_variation")
        self.assertEqual((variation.frame, variation.point), (1, (1, 1)))
        self.assertFalse(report.check_palette(2, tolerance=1))
        self.assertNotIn(size, report.issues)
        self.assertNotIn(variation, report.issues)

    def test_outlines_and_edges(self):
        grid = Grid(9, 7, {"ink": "black"})
        grid.span(2, 1, 2, "ink")
        grid.span(2, 4, 5, "ink")
        grid.pixel((6, 3), "ink")  # Diagonal neighbor.
        grid.pixel((8, 6), "ink")
        report = validate(grid)
        self.assertCountEqual([(i.code, i.point) for i in report.issues], [
            ("isolated_pixel", (8, 6)), ("boundary", (8, 6))
        ])
        self.assertCountEqual([(i.code, i.point) for i in report.check_outlines()], [
            ("broken_outline", (3, 2)), ("isolated_pixel", (8, 6))
        ])
        self.assertEqual(len(report.issues), 3)
        report.check_outlines(gaps=False)
        self.assertEqual(len(report.issues), 2)

    def test_texture_defaults_to_tile(self):
        texture = Texture(5, 5).fill("grass")
        texture.image.putpixel((0, 1), (255, 0, 0, 255))
        self.assertEqual(validate(texture).issues[0].code, "tile_seam")
        self.assertFalse(validate(texture.seamless()).issues)

    def test_tile(self):
        tile = Image.new("RGBA", (4, 3), "green")
        self.assertFalse(validate(tile, tile=True).issues)
        tile.putpixel((3, 1), (10, 10, 10, 0))
        tile.putpixel((1, 0), (0, 0, 0, 255))
        report = validate(tile, tile=True)
        self.assertEqual([i.point for i in report.check_seams()], [(0, 1), (1, 0)])
        self.assertEqual(len(report.issues), 2)

    def test_pose_capture_and_jitter(self):
        middle = pose(3).anchor("feet", (5, 5))
        animation = Animation().add(pose(2)).add(middle, hold=3).add(pose(2))
        middle.anchor("feet", (4, 5))
        animation.anchors_at(2).clear()
        self.assertEqual(animation.ping_pong().anchors_at(6), {"feet": (5, 5)})
        report = validate(animation)
        self.assertEqual([(i.code, i.frame) for i in report.issues], [("anchor_mismatch", 1)])
        self.assertCountEqual([(i.code, i.frame) for i in report.check_alignment()],
                              [("anchor_mismatch", 1), ("jitter", 1)])
        self.assertEqual([i.code for i in report.check_alignment(tolerance=1)],
                         ["anchor_mismatch"])
        self.assertFalse(validate([pose(2), pose(3), pose(4)]).issues)
        self.assertEqual(validate([pose(3), pose(2), pose(2)]).check_alignment(loop=True)[0].frame, 0)

    def test_anchor_bounds_and_missing_name(self):
        self.assertEqual(validate(pose(2).anchor("feet", (9, 4))).issues[0].code, "anchor_bounds")
        self.assertEqual(validate([pose(2), Sprite(9, 7)]).issues[0].code, "anchor_mismatch")

    def test_atlas(self):
        atlas = Atlas(padding=0).add("a", pose(1)).add("b", pose(3))
        self.assertFalse(validate(atlas).issues)
        sheet, entries = atlas.pack()
        entries["b"] = entries["a"]
        issue, = validate((sheet, entries)).issues
        self.assertEqual(issue.code, "atlas_overlap")
        self.assertEqual(issue.point, entries["a"][:2])
        self.assertIn("a overlaps b", issue.message)

    def test_regression_and_preview(self):
        original = pose(2).render()
        modified = original.copy()
        modified.putpixel((0, 0), (1, 2, 3, 0))
        modified.putpixel((2, 2), (254, 0, 0, 255))
        report = validate(modified)
        change, = report.check_regression(original)
        self.assertEqual((change.code, change.point), ("pixel_changed", (2, 2)))
        with TemporaryDirectory() as folder:
            path = Path(folder) / "nested" / "diff.png"
            marked = report.export_preview(path, scale=3)
            self.assertEqual(marked.getpixel((6, 6)), (255, 0, 255, 255))
            with Image.open(path) as saved:
                self.assertEqual(saved.size, marked.size)
                self.assertEqual(saved.mode, marked.mode)
                self.assertEqual(saved.tobytes(), marked.tobytes())
        self.assertFalse(report.check_regression(modified))
        self.assertEqual(report.check_regression(original.crop((0, 0, 3, 4)))[0].code,
                         "size_changed")

    def test_artwork_baselines(self):
        fixtures = Path(__file__).parent / "fixtures"
        for name, sprite in [("orchard", orchard.tree()), ("bird", orchard.bird())]:
            with self.subTest(name=name):
                self.assertEqual(validate(sprite).check_regression(fixtures / f"{name}.png"), ())

    def test_invalid_inputs(self):
        for source in ([], Animation(), [pose(1), Sprite(1, 1)]):
            with self.assertRaises(ValueError):
                validate(source)
        with self.assertRaises(ValueError):
            validate(pose(1)).check_palette(0)
