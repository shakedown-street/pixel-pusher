import unittest

from PIL import Image

from pixels import Terrain, WangTile, blob_mask, corners, neighbor_mask, wang_tiles
from pixels.autotile import N, E, S, W, NE, SE, SW, NW


class AutotileTests(unittest.TestCase):
    def test_neighbors(self):
        rows = ["011", "110", "101"]
        self.assertEqual(neighbor_mask(rows, 1, 1, 4), N | W)
        self.assertEqual(neighbor_mask(rows, 1, 1), N | W | NE | SE | SW)
        self.assertEqual(neighbor_mask(rows, 0, 0), 0)
        self.assertEqual(neighbor_mask(["xx", "xx"], 0, 0), S | E | SE)

    def test_blob_set(self):
        water = Terrain("water", tile_size=16)
        water.transition("sand", width=2)
        water.transition("foam", width=1)
        tiles = water.generate_blob_set()
        self.assertEqual(len(tiles), 47)
        self.assertEqual(set(tiles), {blob_mask(i) for i in range(256)})
        self.assertEqual(len({tile.tobytes() for tile in tiles.values()}), 47)
        for m in range(256):
            self.assertEqual(blob_mask(m) & 15, m & 15)
            self.assertEqual(blob_mask(blob_mask(m)), blob_mask(m))
        self.assertEqual(corners(N | E), (NE, SW))
        self.assertEqual(corners(255), (0, 0))
        self.assertEqual(corners(0), (0, NE | SE | SW | NW))
        self.assertEqual([tiles[0].getpixel((8, y)) for y in range(4)],
                         [water.colors[k] for k in ("sand", "sand", "foam", "water")])
        self.assertEqual(tiles[255].getpixel((0, 0)), water.colors["water"])

    def test_lookup_and_four_way(self):
        water = Terrain("w", 8, {"w": "blue", "edge": "white"}).transition("edge")
        rows = ["ww.", "www", "www"]
        image = water.render(rows)
        tiles = water.generate_blob_set()
        self.assertEqual(image.getpixel((16, 0)), (0, 0, 0, 0))
        for y, row in enumerate(rows):
            for x, cell in enumerate(row):
                if cell == "w":
                    tile = image.crop((8*x, 8*y, 8*x+8, 8*y+8))
                    self.assertEqual(tile, tiles[blob_mask(neighbor_mask(rows, x, y))])
        self.assertEqual(image.getpixel((15, 8)), water.colors["edge"])
        self.assertEqual(water.render(rows, directions=4).getpixel((15, 8)), water.colors["w"])

    def test_cliffs(self):
        t = Terrain("water", 8).cliff("sand").cliff("foam")
        image = t.render([["water"] * 3], heights=[[1, 2, 0]])
        keys = ["water", "sand", "foam", "water", "water", "foam", "sand", "foam", "sand", "water"]
        self.assertEqual([image.getpixel((x, 4)) for x in range(7, 17)],
                         [t.colors[k] for k in keys])

    def test_weighted_surfaces(self):
        t = Terrain("water", 2).variation("sand", 9)
        t.variation(Image.new("RGBA", (2, 2), "white"))
        rows = [["water"] * 100]
        image = t.render(rows, seed=25)
        self.assertEqual(image, t.render(rows, seed=25))
        self.assertNotEqual(image, t.render(rows, seed=26))
        count = image.get_flattened_data().count(t.colors["sand"])
        self.assertTrue(300 < count < 400)

    def test_wang_backtracking(self):
        a = WangTile(Image.new("RGBA", (1, 1), "red"), 0, 1, 1, 0)
        b = WangTile(Image.new("RGBA", (1, 1), "blue"), 1, 0, 0, 1)
        dead = WangTile(Image.new("RGBA", (1, 1), "white"), 3, 2, 2, 3, weight=100)
        image = wang_tiles([a, b, dead], 4, 3)
        self.assertEqual(image.size, (4, 3))
        for y in range(3):
            for x in range(4):
                self.assertEqual(image.getpixel((x, y)), image.getpixel(((x+y) % 2, 0)))
        self.assertNotEqual(image.getpixel((0, 0)), image.getpixel((1, 0)))
        with self.assertRaises(ValueError):
            wang_tiles([dead], 2, 1)

    def test_invalid_inputs(self):
        water = Terrain("water")
        for operation in (lambda: water.transition("sand", 0),
                          lambda: water.variation("foam", float("nan")),
                          lambda: water.render(["a", "aa"]),
                          lambda: water.render(["a"], heights=[[1, 2]]),
                          lambda: neighbor_mask(["a"], 0, 0, 6),
                          lambda: blob_mask(256)):
            with self.assertRaises(ValueError):
                operation()
