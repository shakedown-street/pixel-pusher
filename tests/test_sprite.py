import unittest

from PIL import Image

from pixels import Grid, Palette, Sprite, pack


class SpriteTests(unittest.TestCase):
    def test_tree(self):
        tree = Sprite(48, 64)
        canopy = Grid(48, 64, {"leaves": "green"})
        canopy.circle((24, 20), 18, "leaves")
        tree.layer("shadow").paste(Image.new("RGBA", (30, 3), "black"), (9, 58))
        tree.layer("trunk").paste(Image.new("RGB", (8, 30), "brown"), (20, 30))
        tree.layer("foliage").paste(canopy)
        tree.layer("fruit").scatter(Image.new("RGB", (1, 1), "red"), count=6,
                                    seed=4, mask=canopy)
        tree.anchor("feet", (24, 60))
        tree.collision((18, 52, 12, 10))
        self.assertEqual(tree.anchors["feet"], (24, 60))
        self.assertEqual(tree.collisions, [(18, 52, 12, 10)])
        frame = tree.render()
        self.assertEqual(frame.get_flattened_data().count((255, 0, 0, 255)), 6)
        self.assertEqual(pack([frame, tree.render()], 2).size, (96, 64))

    def test_draw_order(self):
        sprite = Sprite(1, 1)
        red = sprite.layer("red").paste(Image.new("RGB", sprite.size, "red"))
        sprite.layer("blue").paste(Image.new("RGB", sprite.size, "blue"))
        self.assertEqual(sprite.render().getpixel((0, 0)), (0, 0, 255, 255))
        self.assertIs(sprite.layer("red", z=1), red)
        self.assertEqual(sprite.render().getpixel((0, 0)), (255, 0, 0, 255))
        red.visible = False
        self.assertEqual(sprite.render().getpixel((0, 0)), (0, 0, 255, 255))

    def test_attachment_and_clipping(self):
        sword = Sprite(3, 2).anchor("grip", (0, 1))
        sword.layer("blade").paste(Image.new("RGB", (3, 1), "silver"), (0, 1))
        sword.layer("handle").paste(Image.new("RGB", (1, 1), "brown"), (0, 1))
        hero = Sprite(4, 5).anchor("hand", (2, 4))
        hero.layer("gear").paste(sword, "hand", pivot="grip", flip_x=True,
                                 rotate=90, scale=2)
        sword.layer("blade").visible = False
        image = hero.render()
        self.assertEqual(image.getbbox(), (1, 0, 3, 5))
        self.assertEqual(image.getpixel((2, 4)), (165, 42, 42, 255))
        self.assertEqual(image.getpixel((1, 0)), (192, 192, 192, 255))

    def test_mask_and_group_opacity(self):
        sprite = Sprite(2, 1)
        piece = Image.new("RGBA", sprite.size, "red")
        layer = sprite.layer("cloth").paste(piece).paste(piece)
        mask = Image.new("L", sprite.size)
        mask.putpixel((0, 0), 128)
        layer.mask(mask).opacity(0.5)
        self.assertEqual(sprite.render().getpixel((0, 0)), (255, 0, 0, 64))
        self.assertEqual(sprite.render().getbbox(), (0, 0, 1, 1))
        layer.mask(None).opacity(1)
        self.assertEqual(sprite.render(), piece)

    def test_palette(self):
        palette = Palette({"cloth": "#aa2244"})
        piece = Image.new("RGBA", (1, 1), (170, 34, 68, 120))
        layer = Sprite(1, 1).layer("cape").paste(piece)
        layer.recolor(palette, palette.variant({"cloth": "#123456"}))
        self.assertEqual(layer.render().getpixel((0, 0)), (18, 52, 86, 120))
        self.assertEqual(piece.getpixel((0, 0)), (170, 34, 68, 120))

    def test_scatter(self):
        choices = [Image.new("RGB", (1, 1), color) for color in ("red", "blue")]
        mask = Image.new("RGBA", (8, 8))
        mask.paste("white", (2, 2, 6, 6))
        def sample():
            layer = Sprite(8, 8).layer("fruit")
            return layer.scatter(choices, 12, mask=mask, seed=71).render()
        image = sample()
        self.assertEqual(image, sample())
        self.assertEqual(image.crop((2, 2, 6, 6)).getchannel("A").histogram()[255], 12)
        with self.assertRaises(ValueError):
            Sprite(8, 8).layer("fruit").scatter(choices, 17, mask=mask)

    def test_invalid_inputs(self):
        sprite = Sprite(3, 3)
        layer = sprite.layer("gear")
        image = Image.new("RGBA", (1, 1))
        for options in ({"rotate": 45}, {"scale": 0}):
            with self.assertRaises(ValueError):
                layer.paste(image, **options)
        with self.assertRaises(ValueError):
            layer.opacity(1.1)
        with self.assertRaises(ValueError):
            layer.mask(image)
        with self.assertRaises(ValueError):
            sprite.collision((1, 1, 0, 1))
        with self.assertRaises(KeyError):
            layer.paste(image, "unknown")
