import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image

from demos import character, world


class DemoTests(unittest.TestCase):
    def test_guard_atlas(self):
        with TemporaryDirectory() as folder:
            out = Path(folder)
            character.render(out)
            data = json.loads((out / "guard.json").read_text())
            with Image.open(out / data["image"]) as sheet:
                self.assertEqual(list(sheet.size), data["size"])
            clips = {asset["id"]: asset for asset in data["assets"]}
            self.assertEqual(
                set(clips),
                {f"{gear}_{name}" for gear in ("sword", "axe") for name in character.ACTIONS},
            )
            for key, asset in clips.items():
                self.assertEqual(asset["pivot"], list(character.FEET))
                self.assertEqual(asset["collisions"], [list(character.HITBOX)])
                frames = asset["frames"]
                self.assertEqual(len(frames), 8)
                if key.endswith("_attack"):
                    self.assertEqual(frames[4]["events"][0]["name"], "impact")
                if key.endswith("_walk"):
                    self.assertEqual(
                        [frames[i]["events"][0]["name"] for i in (2, 6)], ["right", "left"]
                    )

    def test_mirrored_guard(self):
        guard = character.idle(3, palette=character.BLUE, weapon="axe")
        left = world.face_left(guard)
        self.assertEqual(left.render(), guard.render().transpose(Image.Transpose.FLIP_LEFT_RIGHT))
        self.assertEqual(left.anchors["feet"], (28, 34))
        self.assertEqual(left.collisions, [(23, 27, 12, 8)])

    def test_village_loop(self):
        for night in (False, True):
            first = world.village(night=night)
            self.assertEqual(first.render(), world.village(16, night=night).render())
            self.assertEqual(first.collision_map(), world.village(7, night=night).collision_map())

    def test_village(self):
        scene = world.village()
        blocked = scene.collision_map()
        self.assertTrue(blocked[7][12])
        self.assertFalse(blocked[8][12])
        self.assertTrue(any(scene.occupied((x, y)) for x in range(24) for y in range(3)))
        day = scene.render()
        self.assertEqual(day, world.village().render())
        self.assertNotEqual(day, world.village(seed=42).render())
        self.assertNotEqual(day, world.village(1).render())
        night = world.village(night=True)
        self.assertNotEqual(day, night.render())
        self.assertEqual(blocked, night.collision_map())
