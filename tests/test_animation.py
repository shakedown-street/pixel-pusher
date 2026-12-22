import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

from pixels import (Animation, Grid, Keyframe, Sprite, Timeline, ease_in,
                    ease_in_out, ease_out, step)


def dot(x):
    image = Image.new("RGBA", (4, 1))
    image.putpixel((x, 0), (255, 0, 0, 255))
    return image


class AnimationTests(unittest.TestCase):
    def test_cycle(self):
        phases = list(Animation.cycle(8))
        self.assertEqual([p.index for p in phases], list(range(8)))
        self.assertEqual([round(p.sin(4)) for p in phases], [0, 3, 4, 3, 0, -3, -4, -3])
        self.assertAlmostEqual(phases[2].cos(cycles=2), -1)
        self.assertAlmostEqual(phases[0].sin(offset=0.25), 1)

    def test_timeline(self):
        track = Timeline(Keyframe(8, 0), Keyframe(0, 0, ease_in),
                         Keyframe(4, 8, step), Keyframe(6, 4))
        self.assertEqual([track.at(i) for i in (-1, 2, 4, 5, 6, 7, 10)],
                         [0, 2, 8, 8, 4, 2, 0])
        self.assertEqual(ease_out(0.5), 0.75)
        self.assertEqual(ease_in_out(0.25), 0.15625)

    def test_snapshots(self):
        grid = Grid(4, 1, {"red": "#ff0000"})
        grid.pixel((0, 0), "red")
        sprite = Sprite(4, 1)
        sprite.layer("body").paste(grid)
        a = Animation().add(grid).add(sprite)
        grid.pixel((1, 0), "red")
        a.frame(0).putpixel((2, 0), (0, 0, 0, 255))
        self.assertEqual(a.frame(0), dot(0))
        self.assertEqual(a.frame(1), dot(0))

    def test_holds_and_events(self):
        a = Animation().add(dot(0), hold=2).add(dot(1), hold=2, event="step")
        a.event(2, "dust").add(dot(2)).add(dot(3), hold=2)
        loop = a.ping_pong()
        self.assertEqual(len(a), 7)
        self.assertEqual([loop.frame(i) for i in range(len(loop))],
                         list(map(dot, [0, 0, 1, 1, 2, 3, 3, 2, 1, 1])))
        self.assertEqual({i: loop.events_at(i) for i in range(len(loop)) if loop.events_at(i)},
                         {2: ("step", "dust"), 8: ("step", "dust")})

    def test_onion_skin(self):
        a = Animation().add(dot(0)).add(dot(1)).add(dot(2))
        for wrap, expected in [(True, [255, 128, 128, 0]), (False, [255, 128, 0, 0])]:
            skin = a.onion_skin(0, opacity=0.5, wrap=wrap)
            self.assertEqual(list(skin.getchannel("A").get_flattened_data()), expected)
        self.assertEqual(a.frame(1), dot(1))

    def test_exports(self):
        a = Animation(fps=8)
        for x in range(4):
            a.add(dot(x), hold=2)
        with TemporaryDirectory() as folder:
            gif, apng, sheet = a.export(Path(folder) / "walk", columns=3)
            with Image.open(sheet) as image:
                self.assertEqual(image.size, (12, 3))
                self.assertEqual(image.convert("RGBA"), a.sheet(3))
            for path in (gif, apng):
                with Image.open(path) as image:
                    self.assertEqual(image.info["loop"], 0)
                    self.assertEqual(image.n_frames, 4)
                    for i in range(4):
                        image.seek(i)
                        self.assertEqual(image.info["duration"], 250)
                        actual = image.convert("RGBA").convert("RGBa")
                        self.assertEqual(actual.tobytes(), dot(i).convert("RGBa").tobytes())

    def test_invalid_inputs(self):
        for bad in (0, -1, 1.5):
            self.assertRaises(ValueError, Animation.cycle, bad)
            self.assertRaises(ValueError, Animation().add, dot(0), hold=bad)
        self.assertRaises(ValueError, Animation, fps=0)
        self.assertRaises(ValueError, Timeline, Keyframe(1, 1), Keyframe(1, 2))
        self.assertRaises(ValueError, Animation().export, "empty")
        self.assertRaises(IndexError, Animation().event, 0, "start")
        self.assertRaises(ValueError, Animation().add(dot(0)).add, Image.new("RGB", (2, 2)))
