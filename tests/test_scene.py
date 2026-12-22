import unittest

from PIL import Image

from pixels import Scene, Sprite, Terrain, preview


def tile(color, size=(2, 2)):
    return Image.new("RGBA", size, color)


class SceneTests(unittest.TestCase):
    def test_layer_order_and_terrain_repaint(self):
        scene = Scene(3, 2, 2).fill("grass", tile("green"))
        water = Terrain("water", 2).transition("foam")
        scene.paint("river", [(0, 0)], water, solid=True)
        scene.paint("river", [(1, 0), (2, 0)]).erase("river", [(2, 0)])
        expected = tile("green", (6, 4))
        expected.alpha_composite(water.render([["water", "water", ""], ["", "", ""]]))
        self.assertEqual(scene.render(3), preview(expected, 3))
        self.assertEqual(scene.collision_map(), [[True, True, False], [False] * 3])
        scene.paint("water", [(2, 1)])
        self.assertEqual(scene.render().getpixel((5, 3)), (53, 142, 194, 255))

    def test_y_sort_depth_and_stable_ties(self):
        scene = Scene(1, 3, 2)
        scene.place(tile("blue", (2, 4)), (0, 1))
        scene.place(tile("red", (2, 4)), (0, 0), overlap=True)
        self.assertEqual(scene.render().getpixel((0, 2)), (0, 0, 255, 255))
        scene.place(tile("yellow"), (0, 1), depth=2, overlap=True)
        scene.place(tile("green"), (0, 1), depth=2, overlap=True)
        self.assertEqual(scene.render().getpixel((0, 2)), (0, 128, 0, 255))
        scene.paint("roof", [(0, 1)], tile("red"), depth=3)
        self.assertEqual(scene.render().getpixel((0, 2)), (255, 0, 0, 255))

    def test_sprite_hitboxes_and_clipped_canopy(self):
        tree = Sprite(6, 6).anchor("feet", (3, 5)).collision((2, 4, 2, 2))
        tree.layer("tree").paste(tile("green", tree.size))
        scene = Scene(3, 2, 2).place(tree, (0, 1), solid=False)
        self.assertTrue(scene.occupied((0, 1)))
        self.assertFalse(scene.occupied((1, 1)))
        self.assertFalse(scene.collision_map()[1][0])
        self.assertEqual(scene.render().getpixel((2, 0)), (0, 128, 0, 255))
        with self.assertRaises(ValueError):
            scene.place(tree, (0, 1))
        scene.place(tile("blue", (3, 1)), (1, 1))
        self.assertEqual(scene.collision_map()[1], [False, True, True])

    def test_scatter(self):
        def forest(region):
            scene = Scene(10, 8, 2).paint("water", [(2, 2)], solid=True)
            scene.place(tile("red"), (4, 4))
            scene.scatter(tile("green"), region, spacing=3, seed=9)
            return {(x, y) for x in range(10) for y in range(8) if scene.occupied((x, y))}

        cells = forest((1, 1, 8, 6))
        region = {(x, y) for y in range(1, 7) for x in range(1, 9)}
        self.assertEqual(cells, forest(region))
        self.assertTrue(cells <= region)
        self.assertGreater(len(cells), 1)
        self.assertNotIn((2, 2), cells)
        for x, y in cells:
            for i, j in cells - {(x, y)}:
                self.assertGreaterEqual(max(abs(x - i), abs(y - j)), 3)

    def test_lighting_and_repeat_render(self):
        light = tile((30, 10, 20, 90))
        scene = Scene(1, 1, 2).lighting(light).place(tile("white"), (0, 0))
        expected = Image.alpha_composite(tile("white"), light)
        self.assertEqual(scene.render(), expected)
        self.assertEqual(scene.render(), expected)

    def test_validation(self):
        scene = Scene(2, 1, 2).paint("water", [(0, 0)], solid=True)
        with self.assertRaises(ValueError):
            scene.place(tile("red"), (0, 0))
        with self.assertRaises(ValueError):
            scene.place(tile("red", (3, 2)), (1, 0))
        with self.assertRaises(ValueError):
            scene.paint("water", [(1, 0), (-1, 0)])
        self.assertEqual(scene.collision_map(), [[True, False]])
        with self.assertRaises(ValueError):
            scene.fill("grass", Terrain("water", 4))
        with self.assertRaises(ValueError):
            scene.lighting(tile("green"))
        with self.assertRaises(ValueError):
            scene.render(0)
