"""A watchtower on a river island at dusk. Run with python -m projects.scene_demo."""
from pathlib import Path

from PIL import Image, ImageDraw

from pixels import Scene, Terrain, Texture
from projects.palette_demo import palettes, watchtower
from projects.sprite_demo import tree


def valley() -> Scene:
    scene = Scene(22, 14, tile_size=16, seed=31)
    grass = Terrain("grass", 16)
    for seed in range(5):
        patch = Texture(16, 16, {"grass": "#91b757", "blade": "#79a345",
                                 "tip": "#b8d667"}, seed=seed).fill("grass")
        patch.clusters("blade", density=0.045, size=3)
        patch.clusters("tip", density=0.02, size=2)
        grass.variation(patch.image)
    scene.fill("ground", grass)
    banks = [6, 6, 7, 7, 8, 8, 8, 8, 8, 7, 6, 5, 5, 5]
    river = [(x, y) for y, left in enumerate(banks) for x in range(left, left + 6)]
    water = Terrain("water").transition("sand", 2).transition("foam")
    scene.paint("river", river, water, solid=True)
    scene.place(watchtower(palettes()["Medieval"]), (9, 5), overlap=True)
    scene.scatter(tree(), ((x, y) for y in range(2, 13) for x in range(22)), spacing=3)

    dusk = Image.new("RGBA", scene.size, (35, 21, 84, 88))
    draw = ImageDraw.Draw(dusk)
    for radius in range(80, 0, -4):
        draw.circle((168, 112), radius, (35, 21, 84, radius))
    return scene.lighting(dusk)


if __name__ == "__main__":
    out = Path("out/scene")
    out.mkdir(parents=True, exist_ok=True)
    valley().render(scale=4).save(out / "valley.png")
