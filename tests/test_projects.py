import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageColor

from pixels import Grid, Palette, pack
from projects import eclipse
from tests.fixtures import orchard, watchtower
from tests.fixtures.jellyfish import PALETTE, frame
from tests.fixtures.landscape import landscape


class ProjectTests(unittest.TestCase):
    def test_eclipse_idle(self):
        clip = eclipse.idle()
        self.assertEqual(len(clip), 8)
        for i in range(len(clip)):
            frame = clip.frame(i)
            self.assertEqual(frame.size, (193, 161))
            self.assertEqual(clip.anchors_at(i)["feet"], eclipse.FEET)
            x, y, right, bottom = frame.getbbox()
            self.assertGreater(min(x, y, frame.width - right, frame.height - bottom), 0)
            variant = eclipse.MOON.swap(frame, eclipse.ECLIPSE)
            self.assertNotEqual(frame, variant)
            self.assertEqual(frame.getchannel("A"), variant.getchannel("A"))
            self.assertEqual(eclipse.ECLIPSE.swap(variant, eclipse.MOON), frame)

    def test_sprite_layers(self):
        tree = orchard.tree()
        leaves = tree.layer("foliage")
        alpha = leaves.render().getchannel("A")
        self.assertEqual(alpha, orchard.foliage().image.getchannel("A"))
        leaves.mask(None)
        self.assertNotEqual(alpha, leaves.render().getchannel("A"))

        frames = orchard.variants()
        self.assertEqual(frames["Trunk + shadow"].getpixel((8, 59))[3], 115)
        self.assertEqual(frames["Six apples"], orchard.tree().render())
        red = ImageColor.getcolor(orchard.COLORS["fruit"], "RGBA")
        for label in ("Six apples", "Autumn"):
            self.assertEqual(frames[label].get_flattened_data().count(red), 6 * 8)
        blue = ImageColor.getcolor(orchard.COLORS["bird"], "RGBA")
        hidden = frames["Behind leaves"].get_flattened_data().count(blue)
        visible = frames["On the branch"].get_flattened_data().count(blue)
        self.assertGreater(hidden, 0)
        self.assertLess(hidden, visible)
        self.assertEqual(frames["Scale + rotate"].get_flattened_data().count(blue), 4 * visible)
        debug = frames["Anchors + hitbox"]
        for point in [(24, 60), (38, 35)]:
            self.assertEqual(debug.getpixel(point), (0, 255, 255, 255))
        self.assertEqual(debug.getpixel((18, 52)), (255, 90, 174, 255))

    def test_sprite_exports(self):
        with TemporaryDirectory() as folder:
            out = Path(folder)
            orchard.render(out)
            frames = list(orchard.variants().values())
            self.assertEqual(len({frame.tobytes() for frame in frames}), 8)
            with Image.open(out / "sheet.png") as sheet:
                self.assertEqual(sheet.size, (192, 128))
                self.assertEqual(sheet.convert("RGBA"), pack(frames, 4))
            with Image.open(out / "comparison.png") as board:
                self.assertEqual(board.size, (976, 652))
                board.verify()

    def test_palette_exports(self):
        choices = watchtower.palettes()
        with TemporaryDirectory() as folder:
            out = Path(folder)
            watchtower.render(out)
            self.assertTrue((out / "comparison.png").is_file())
            frames = set()
            for name, stem in [("Medieval", "medieval"), ("Winter", "winter"),
                               ("Night", "night"), ("Azure", "azure"), ("Hue +90", "hue-90")]:
                with self.subTest(name=name):
                    palette = choices[name]
                    expected = watchtower.watchtower(palette)
                    with Image.open(out / f"{stem}.png") as image:
                        self.assertEqual(image.mode, "P")
                        self.assertEqual(image.convert("RGBA"), expected)
                    colors = {ImageColor.getcolor(c, "RGBA") for c in palette.values()}
                    self.assertEqual(set(expected.get_flattened_data()), colors | {(0, 0, 0, 0)})
                    self.assertTrue((out / f"{stem}.gpl").is_file())
                    frames.add(expected.tobytes())
            self.assertEqual(len(frames), len(choices))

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

    def test_landscape(self):
        scene = landscape()
        self.assertEqual(scene.size, (128, 80))
        self.assertEqual(scene.getchannel("A").getextrema(), (255, 255))
        self.assertEqual(scene, landscape())

    def test_ramps_and_grid(self):
        palette = Palette.load(Path(__file__).resolve().parents[1] / "demos/medieval.json")
        wood = palette.ramp("wood")
        keys = ["wood.shadow", "wood", "wood.highlight"]
        self.assertEqual(tuple(palette[k] for k in keys), wood)
        grid = Grid(3, 1, palette)
        for x, key in enumerate(keys):
            grid.pixel((x, 0), key)
        winter = palette.variant("winter")
        result = palette.swap(grid.image, winter)
        self.assertEqual(result.tobytes(), bytes(
            v for c in winter.ramp("wood") for v in ImageColor.getcolor(c, "RGBA")))
        self.assertNotEqual(grid.image.tobytes(), result.tobytes())
        self.assertEqual(palette.ramp("wood"), wood)
        self.assertEqual(winter.ramp("cloth"), palette.ramp("cloth"))
        self.assertEqual(set(palette.variant("night")), set(palette))
