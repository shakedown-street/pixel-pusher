import unittest

from pixels import Palette, Sprite, Texture


PALETTE = Palette({"rock": "#807777"})
SHADES = ["rock.shadow", "rock", "rock.highlight"]


class TextureTests(unittest.TestCase):
    def test_grass(self):
        grass = Texture(16, 16)
        grass.fill("grass")
        grass.clusters("grass_light", density=0.12)
        grass.clusters("grass_dark", density=0.08)
        self.assertEqual(grass.image.get_flattened_data().count(grass.colors["grass_dark"]), 20)
        grass.seamless()
        self.assertEqual(set(grass.image.get_flattened_data()), set(grass.colors.values()))
        sprite = Sprite(16, 16)
        sprite.layer("ground").paste(grass)
        self.assertEqual(sprite.render(), grass.image)

    def test_generators(self):
        for name, colors, options in [
            ("noise", SHADES, {"scale": 3}),
            ("voronoi", SHADES, {"border": "rock.shadow"}),
            ("cellular", "rock.highlight", {}),
            ("bricks", SHADES, {"mortar": "rock.shadow"}),
            ("wood_grain", SHADES, {}),
            ("clusters", SHADES, {}),
        ]:
            def draw(base_seed, **kwargs):
                tile = Texture(23, 17, PALETTE, seed=base_seed).fill("rock")
                return getattr(tile, name)(colors, **options, **kwargs)

            with self.subTest(name=name):
                tile = draw(1)
                self.assertEqual(tile.image, draw(1).image)
                self.assertNotEqual(tile.image, draw(2).image)
                self.assertEqual(tile.image, draw(2, seed=1).image)
                self.assertLessEqual(set(tile.image.get_flattened_data()), set(tile.colors.values()))
                tiny = Texture(1, 1, PALETTE)
                getattr(tiny, name)(colors, **options).seamless()
                with self.assertRaises(KeyError):
                    getattr(tile, name)("unknown", **options)

    def test_edges(self):
        tile = Texture(13, 8, PALETTE).noise(SHADES).seamless()
        image = tile.render()
        self.assertEqual(image.crop((0, 0, 1, 8)), image.crop((12, 0, 13, 8)))
        self.assertEqual(image.crop((0, 0, 13, 1)), image.crop((0, 7, 13, 8)))
        self.assertEqual(image, tile.seamless().image)

    def test_wrapped_majority(self):
        tile = Texture(9, 7, PALETTE).fill("rock")
        initial = tile.cellular("rock.shadow", seed=9, steps=0).render()
        tile.fill("rock").cellular("rock.shadow", seed=9, steps=1)
        for y in range(7):
            for x in range(9):
                votes = [initial.getpixel(((x + i) % 9, (y + j) % 7))
                         for i in (-1, 0, 1) for j in (-1, 0, 1)]
                self.assertEqual(tile.image.getpixel((x, y)), max(set(votes), key=votes.count))

    def test_patterns(self):
        tile = Texture(16, 8, PALETTE).bricks("rock", "rock.shadow")
        for point in [(0, 1), (8, 1), (4, 5), (12, 5), (3, 4)]:
            self.assertEqual(tile.image.getpixel(point), tile.colors["rock.shadow"])
        self.assertEqual(tile.image.getpixel((0, 5)), tile.colors["rock"])
        tile.clusters("rock.highlight", density=1)
        self.assertEqual(set(tile.image.get_flattened_data()), {tile.colors["rock.highlight"]})

    def test_invalid_inputs(self):
        tile = Texture(8, 8)
        for operation in [lambda: tile.clusters("grass", density=1.2),
                          lambda: tile.cellular("grass", steps=-1),
                          lambda: tile.noise([]),
                          lambda: tile.noise("grass", scale=0),
                          lambda: tile.voronoi("grass", cells=0),
                          lambda: tile.bricks("grass", "grass_dark", width=1),
                          lambda: tile.wood_grain("grass", rings=0)]:
            with self.assertRaises(ValueError):
                operation()
