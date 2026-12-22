import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image

from pixels import Animation, Atlas, Grid, Sprite, pack


def dot(x):
    image = Image.new("RGBA", (7, 6))
    image.putpixel((x, 2), (254, 100, 10, 128))
    return image


class AtlasTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "sub" / "assets"

    def test_mixed_sizes_fit_and_are_order_independent(self):
        pieces = {"a": (6, 10), "b": (4, 6), "c": (4, 4)}
        def build(names):
            atlas = Atlas(max_size=10, padding=0)
            for name in names:
                atlas.add(name, Image.new("RGBA", pieces[name], "red"))
            return atlas.pack()

        sheet, rects = build(pieces)
        self.assertEqual(sheet.size, (10, 10))
        self.assertEqual(sheet.getchannel("A").getextrema(), (255, 255))
        self.assertEqual(rects, build(reversed(pieces))[1])
        for name, size in pieces.items():
            self.assertEqual(rects[name][2:], size)
        with self.assertRaises(ValueError):
            pack([sheet, dot(1)], 2)

    def test_extrusion_clamps_edges_without_changing_alpha(self):
        image = Image.new("RGBA", (2, 2))
        image.putdata([(n, 2, 4, 128) for n in range(4)])
        atlas = Atlas(padding=3, extrude=2).add("a", image)
        sheet, rects = atlas.pack()
        self.assertEqual(rects["a"], (3, 3, 2, 2))
        self.assertEqual(sheet.getbbox(), (1, 1, 7, 7))
        for y in range(1, 7):
            for x in range(1, 7):
                self.assertEqual(sheet.getpixel((x, y)), image.getpixel((int(x >= 4), int(y >= 4))))

    def test_transparent_and_untrimmed(self):
        grid = Grid(9, 4, {})
        sheet, _ = Atlas(padding=0).add("blank", grid).pack()
        self.assertEqual(sheet.size, (1, 1))
        self.assertIsNone(sheet.getbbox())
        sheet, _ = Atlas(padding=0, trim=False).add("blank", grid).pack()
        self.assertEqual(sheet.size, (9, 4))

    def test_sprite_coordinates_and_snapshot(self):
        sprite = Sprite(7, 6).anchor("foot", (3, 3)).collision((1, 1, 3, 4))
        sprite.layer("ink").paste(dot(3), (0, 0))
        atlas = Atlas().add("oak", sprite, pivot="foot")
        sprite.collisions.clear()
        sprite.layer("ink").visible = False
        png, data, tiled, unity = atlas.export(self.path, ["json", "tiled", "unity"])
        asset = json.loads(data.read_text())["assets"][0]
        self.assertEqual(asset["pivot"], [3, 3])
        self.assertEqual(asset["offset"], [3, 2])
        self.assertEqual(asset["size"], [7, 6])
        self.assertEqual(asset["collisions"], [[1, 1, 3, 4]])
        with Image.open(png) as sheet:
            self.assertEqual(sheet.getpixel((2, 2)), dot(3).getpixel((3, 2)))
        tile = json.loads(tiled.read_text())["tiles"][0]
        box = tile["objectgroup"]["objects"][0]
        self.assertEqual((box["x"], box["y"]), (-2, -1))
        converted = json.loads(unity.read_text())["assets"][0]
        self.assertEqual(converted["frames"][0]["pivot"], [0.5, -0.5])
        self.assertEqual(converted["anchors"], [{"name": "foot", "point": [3, 3]}])
        self.assertEqual(converted["collisions"], [{"rect": [1, 1, 3, 4]}])

    def test_poses_keep_timing_and_registration(self):
        anim = Animation(12).add(dot(1), hold=2).add(dot(4)).event(1, "hit")
        atlas = Atlas(max_size=9, padding=1).add("torch", anim)
        anim.event(0, "late")
        png, data, tsj, tres, unity = atlas.export(self.path, ["json", "tiled", "godot", "unity"])
        manifest = json.loads(data.read_text())
        asset = manifest["assets"][0]
        frames = asset["frames"]
        self.assertEqual(asset["offset"], [1, 2])
        self.assertEqual([f["id"] for f in frames], ["torch#0", "torch#1"])
        self.assertEqual(frames[0]["events"], [{"tick": 1, "name": "hit"}])
        with Image.open(png) as sheet:
            for i, frame in enumerate(frames):
                x, y, w, h = frame["rect"]
                rebuilt = Image.new("RGBA", asset["size"])
                rebuilt.paste(sheet.crop((x, y, x+w, y+h)), asset["offset"])
                self.assertEqual(rebuilt, anim.frame(i*2))
        tiles = json.loads(tsj.read_text())["tiles"]
        self.assertEqual(tiles[0]["animation"], [{"tileid": 0, "duration": 167},
                                                 {"tileid": 1, "duration": 83}])
        self.assertEqual(tiles[1]["image"], png.name)
        self.assertIn('margin = Rect2(1, 2, 3, 5)', tres.read_text())
        self.assertIn('"duration": 2.0', tres.read_text())
        converted = json.loads(unity.read_text())["assets"][0]["frames"]
        self.assertEqual(converted[0]["rect"], [1, 4, 4, 1])
        self.assertEqual(converted[1]["rect"], [1, 1, 4, 1])
        atlas.add("apple", dot(1)).export(self.path, "tiled")
        self.assertEqual(json.loads(tsj.read_text())["tiles"][0]["animation"], tiles[0]["animation"])

    def test_invalid_inputs_fail_before_writing(self):
        with self.assertRaises(ValueError):
            Atlas(extrude=3)
        with self.assertRaises(ValueError):
            Atlas().pack()
        with self.assertRaises(ValueError):
            Atlas().add("empty", Animation())
        with self.assertRaises(ValueError):
            Atlas(max_size=4).add("x", dot(3)).export(self.path)
        atlas = Atlas().add("a", dot(2))
        for name in ("a", "", "a#0"):
            with self.assertRaises(ValueError):
                atlas.add(name, dot(3))
        with self.assertRaises(ValueError):
            atlas.export(self.path, ["json", "unknown"])
        self.assertFalse(self.path.parent.exists())
