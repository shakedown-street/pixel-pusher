from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image

from pixels import Animation, Atlas
from pixels.viewer import PINK, Viewer, pg
from pixels.view_assets import Entry


class ViewerTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        pg.font.init()
        self.screen = pg.Surface((960, 640))
        self.red = Image.new("RGBA", (8, 8), "red")
        self.blue = Image.new("RGBA", (8, 8), "blue")

    def test_trimmed_animation_and_boxes(self):
        dot = Image.new("RGBA", (8, 8))
        dot.putpixel((5, 4), (1, 2, 3, 128))
        anim = Animation(10).add(dot, hold=2).add(Image.new("RGBA", dot.size))
        Atlas(trim=True).add("lamp", anim, collisions=[(4, 4, 2, 2)]).export(self.root / "sheet")
        viewer = Viewer(self.root, self.screen)
        self.assertEqual(viewer.entry.name, "lamp")
        self.assertEqual(viewer.source.get_at((5, 4)), (1, 2, 3, 128))
        viewer.draw(viewer.area.center)
        self.assertEqual(self.screen.get_at(viewer.area.center), pg.Color(PINK))
        viewer.advance(199)
        self.assertEqual(viewer.frame, 0)
        viewer.advance(1)
        self.assertEqual(viewer.frame, 1)
        viewer.advance(100)
        self.assertEqual(viewer.frame, 0)

    def test_manifest_reload_preserves_selected_asset(self):
        atlas = Atlas().add("first", self.red).add("second", self.blue)
        _, manifest = atlas.export(self.root / "assets")
        viewer = Viewer(self.root, self.screen)
        viewer.select(1)
        manifest.write_text("{")
        viewer.refresh()
        self.assertTrue(viewer.error)
        self.assertEqual(viewer.entry.name, "second")
        Atlas().add("second", self.red, collisions=[(1, 2, 3, 4)]).export(self.root / "assets")
        viewer.refresh()
        self.assertFalse(viewer.error)
        self.assertEqual(viewer.entry.name, "second")
        self.assertEqual(viewer.clip.collisions, ((1, 2, 3, 4),))

    def test_image_animation_timing(self):
        for ext in ("gif", "apng", "png"):
            path = self.root / f"loop.{ext}"
            self.red.save(path, save_all=True, append_images=[self.blue], duration=[50, 150])
            clip = Entry(path).load()
            self.assertEqual(clip.durations, [50, 150])
            self.assertEqual(clip.frames[1].getpixel((0, 0)), (0, 0, 255, 255))

    def test_reload_during_rewrite_and_directory_changes(self):
        viewer = Viewer(self.root, self.screen)
        self.assertIsNone(viewer.clip)
        path = self.root / "b.png"
        self.red.save(path)
        viewer.refresh()
        viewer.pan.update(21, 42)
        path.write_bytes(b"partial")
        viewer.refresh()
        self.assertTrue(viewer.error)
        self.assertEqual(viewer.source.get_at((0, 0)), pg.Color("red"))
        self.blue.save(path)
        self.red.save(self.root / "a.png")
        viewer.refresh()
        self.assertFalse(viewer.error)
        self.assertEqual(viewer.entry.path, path)
        self.assertEqual(viewer.source.get_at((0, 0)), pg.Color("blue"))
        self.assertEqual(viewer.pan, (21, 42))
        path.unlink()
        viewer.refresh()
        self.assertEqual(viewer.entry.path.name, "a.png")

    def test_tile_zoom_and_palette(self):
        self.red.save(self.root / "tile.png")
        viewer = Viewer(self.root, self.screen)
        viewer.event(pg.event.Event(pg.KEYDOWN, key=pg.K_t))
        x, y = viewer.area.center
        viewer.draw((x, y))
        self.assertEqual(self.screen.get_at((x+8*viewer.zoom, y)), pg.Color("red"))
        point = (x+viewer.zoom, y)
        before = viewer.canvas(point)
        self.assertIn("#FF0000FF", before)
        viewer.magnify(1, point)
        self.assertEqual(viewer.canvas(point), before)
        self.assertEqual(viewer.colors, [(64, (255, 0, 0, 255))])
