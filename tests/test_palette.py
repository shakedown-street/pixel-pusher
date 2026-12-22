import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

from pixels import Grid, Palette, Ramp


class PaletteTests(unittest.TestCase):
    def test_project_file(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "custom.json"
            path.write_text('{"ramps":{"a":["black","red","white"]},'
                            '"variants":{"alt":{"a":"blue"}}, "max_colors":3}')
            palette = Palette.load(path.with_suffix(""))
        self.assertEqual(palette.ramp("a"), Ramp("black", "red", "white"))
        self.assertEqual(palette.variant("alt")["a"], "blue")
        self.assertEqual(Grid(1, 1, palette).colors["a.highlight"], (255, 255, 255, 255))
        with self.assertRaises(KeyError):
            Palette({"a": "red"}).variant("alt")

    def test_generated_ramp_and_hue(self):
        palette = Palette({"metal": "#808080", "cloth": "#ff0000"})
        shadow, base, highlight = palette.ramp("metal")
        self.assertLess(shadow, base)
        self.assertLess(base, highlight)
        self.assertEqual(palette.hue_shift(-120)["cloth"], "#0000ff")
        self.assertEqual(palette.hue_shift(480)["cloth"], "#00ff00")
        self.assertEqual(palette.hue_shift(360), palette)
        with self.assertRaises(KeyError):
            palette.variant({"typo": "red"})

    def test_simultaneous_swap(self):
        palette = Palette({"a": Ramp("red", "blue", "white")})
        target = palette.variant({"a": Ramp("blue", "red", "white")})
        image = Image.new("RGBA", (4, 1))
        image.putdata([(255, 0, 0, 80), (0, 0, 255, 255), (1, 2, 3, 255), (255, 0, 0, 0)])
        result = palette.swap(image, target)
        self.assertEqual(result.get_flattened_data(), (
            (0, 0, 255, 80), (255, 0, 0, 255), (1, 2, 3, 255), (255, 0, 0, 0)))

    def test_budget_and_aliases(self):
        palette = Palette({"a": Ramp("red", "#ff0000", "white")}, max_colors=2)
        with self.assertRaises(ValueError):
            palette.variant({"a": "#808080"})
        with self.assertRaises(ValueError):
            palette.swap(Image.new("RGB", (1, 1)), Palette({"a": "red"}))

    def test_exports(self):
        palette = Palette({"cloth": Ramp("black", "red", "white")})
        image = Image.new("RGBA", (3, 1))
        image.putdata([(255, 0, 0, 255), (255, 0, 0, 128), (0, 0, 0, 0)])
        with TemporaryDirectory() as folder:
            png = Path(folder) / "test.png"
            palette.save_png(image, png)
            with Image.open(png) as saved:
                self.assertEqual(saved.mode, "P")
                self.assertEqual(saved.getpixel((0, 0)), 1)
                self.assertEqual(saved.convert("RGBA").tobytes(), image.tobytes())
            gpl = png.with_suffix(".gpl")
            palette.save_gpl(gpl)
            lines = gpl.read_text().splitlines()
            self.assertEqual(lines[:2], ["GIMP Palette", "Name: test"])
            self.assertEqual(lines[-2].split(), ["255", "0", "0", "cloth"])
            with self.assertRaises(ValueError):
                palette.save_png(Image.new("RGB", (1, 1), "blue"), png)
            full = Palette({str(i): Ramp(*([f"#{i:06x}"] * 3)) for i in range(256)})
            with self.assertRaises(ValueError):
                full.save_png(Image.new("RGBA", (1, 1)), png)
