"""Lanternford. Run with python -m demos.world."""

from math import sin, tau
from pathlib import Path

from PIL import Image, ImageDraw

from pixels import Animation, Grid, Palette, Ramp, Scene, Sprite, Terrain, Texture
from demos.character import BLUE, guard

PALETTE = Palette.load(Path(__file__).with_name("medieval.json"))
C = dict(
    PALETTE,
    ink="#282138",
    grass="#81ac57",
    leaf="#47934e",
    pine="#22524a",
    lime="#c0d95c",
    water="#3087a3",
    ripple="#67c7c9",
    foam="#bcf4d9",
    sand="#f3cc81",
    road="#d9a664",
    rut="#b67b54",
    plaster="#ffdc98",
    smoke="#fff5d6ac",
    shade="#20173165",
)
HOUSES = [(3, 6), (8, 5), (16, 6), (21, 5), (6, 14), (18, 14)]
LAMPS = [(9, 8), (14, 8), (2, 10), (21, 10)]


def village(tick=0, *, night=False, seed=23):
    scene = Scene(24, 15, tile_size=16, seed=seed)
    river = {(x, y) for y in range(15) for x in range(11 - (5 <= y <= 10), 14 + (y < 4))}
    road = {(x, y) for x in range(24) for y in (8, 9)}
    for x, y in HOUSES:
        road.update((x, j) for j in range(min(y, 9), max(y, 9) + 1))
    scene.fill("meadow", patches("grass", "grass.highlight"))
    scene.paint("lane", road, patches("road", "sand").transition("rut"))
    water = patches("water", "ripple").transition("sand", 2).transition("foam")
    scene.paint("river", river, water)
    # Ripple tiles mark deep water as blocked without reserving the banks.
    for phase in range(4):
        cells = [(x, y) for x, y in river - road if (3 * x + y) % 4 == phase]
        scene.paint(f"waves{phase}", cells, ripples(tick + phase * 2), solid=True)
    scene.paint("bridge", river & road, decking())
    for y in (8, 9):
        rail = Grid(16, 16, C)
        top = 0 if y == 8 else 11
        rail.rect((0, top), (15, top + 3), "wood.shadow")
        rail.span(top, 0, 15, "wood.highlight")
        rail.rect((5, top), (9, top + 4), "ink")
        rail.rect((6, top), (8, top + 2), "wood")
        scene.paint(f"rail{y}", [(x, y) for x in range(10, 14)], rail)
    for i, cell in enumerate(HOUSES):
        scene.place(cottage(tick + i, blue=i % 3 == 1), cell)
    for cell in LAMPS:
        scene.place(lantern(tick), cell)
    scene.place(guard(bob=round(sin(tau * tick / 8))), (5, 9))
    scene.place(guard(palette=BLUE, weapon="axe"), (16, 9))
    woods = {
        (x, y)
        for x in range(24)
        for y in range(15)
        if (y < 4 or y > 11 or x in (0, 23)) and (x, y) not in (road | river)
    }
    scene.scatter(tree(), woods, spacing=2)
    if night:
        scene.lighting(moonlight(scene.size, tick))
    return scene


def patches(base, detail):
    terrain = Terrain(base, 16, C)
    for seed in range(4):
        tile = Texture(16, 16, C, seed=seed).fill(base)
        tile.clusters(detail, density=0.035, size=3)
        terrain.variation(tile.image)
    return terrain


def decking():
    tile = Texture(16, 16, C).wood_grain(["wood", "wood", "wood.highlight"], vertical=True)
    planks = Grid(16, 16, C)
    for x in (0, 8):
        planks.rect((x, 0), (x, 15), "wood.shadow")
        planks.pixel((x + 3, 3), "ink")
    tile.image.alpha_composite(planks.image)
    return tile


def ripples(tick):
    g = Grid(16, 16, C)
    offset = tick % 8
    g.span(4 + offset, 5, 10, "ripple")
    g.span(3 + offset, 9, 11, "foam")
    return g


def cottage(tick, blue=False):
    house = Sprite(73, 94).anchor("feet", (36, 90)).collision((14, 73, 45, 17))
    g = Grid(*house.size, C)
    g.ellipse((36, 86), (35, 7), "shade")
    g.rect((9, 53), (63, 89), "ink")
    g.rect((11, 54), (61, 86), "plaster")
    for x in (12, 25, 47, 60):
        g.rect((x, 54), (x + 1, 86), "wood")
    for y in (61, 82):
        g.rect((10, y), (62, y + 2), "wood.shadow")
    for x in (16, 50):
        g.rect((x, 67), (x + 7, 77), "ink")
        g.rect((x + 1, 68), (x + 6, 75), "gold.highlight")
        g.span(72, x, x + 7, "wood")
        g.rect((x + 3, 67), (x + 3, 76), "wood")
        g.span(78, x - 1, x + 8, "cloth")
    g.rounded_rect((28, 64), (44, 88), 6, "wood.shadow")
    g.rect((28, 74), (44, 88), "wood.shadow")
    for x in (30, 34, 38, 42):
        g.rect((x, 69), (x + 1, 86), "wood")
    g.circle((40, 79), 1, "gold.highlight")
    g.rect((26, 87), (46, 89), "stone")
    g.span(87, 26, 46, "stone.highlight")
    house.layer("walls").paste(g)
    chimney = Texture(10, 23, C).bricks(["stone", "stone.highlight"], "stone.shadow", width=5)
    house.layer("chimney").paste(chimney, (48, 23))
    roof = Grid(*house.size, C)
    roof.rect((46, 22), (59, 25), "stone.shadow")
    roof.span(22, 46, 59, "stone.highlight")
    roof.polygon([(3, 59), (17, 31), (55, 31), (69, 59)], "ink")
    for i in range(5):
        y = 33 + i * 5
        x = 18 - i * 3
        roof.rect((x, y), (72 - x, y + 4), "cloth")
        roof.span(y, x, 72 - x, "cloth.highlight")
        for j in range(x + 3, 72 - x, 8):
            roof.span(y + 4, j, j + 2, "cloth.shadow")
    roof.polygon([(18, 59), (36, 38), (54, 59)], "wood.shadow")
    roof.polygon([(23, 58), (36, 42), (49, 58)], "plaster")
    roof.stroke([(17, 57), (36, 36), (55, 57)], "gold", width=2)
    roof.circle((36, 52), 4, "wood.shadow")
    roof.circle((36, 52), 2, "gold.highlight")
    roof.outline("ink")
    tiles = house.layer("roof").paste(roof)
    if blue:
        tiles.recolor(PALETTE, PALETTE.variant({"cloth": Ramp("#234062", "#387b9b", "#78cbd3")}))
    smoke = Grid(*house.size, C)
    for j in (0, 8):
        t = (tick + j) % 16
        smoke.circle((52 + t // 3, 19 - t), 2 + t // 7, "smoke")
    house.layer("smoke").paste(smoke)
    return house


def tree():
    oak = Sprite(45, 58).anchor("feet", (22, 53)).collision((18, 46, 9, 8))
    g = Grid(*oak.size, C)
    g.ellipse((22, 52), (20, 5), "shade")
    g.polygon([(12, 53), (19, 48), (18, 30), (26, 30), (26, 47), (32, 53)], "wood.shadow")
    g.stroke([(17, 51), (22, 46), (22, 31)], "wood", width=3)
    for x, y, r in [(22, 31, 12), (12, 26, 11), (32, 25, 11), (21, 17, 13), (23, 10, 9)]:
        g.circle((x, y), r, "pine")
        g.circle((x - 1, y - 2), r - 2, "leaf")
        g.ellipse((x - 3, y - 5), (r - 6, 4), "grass")
        g.span(y - 7, x - 6, x - 2, "lime")
    oak.layer("tree").paste(g)
    return oak


def lantern(tick):
    post = Sprite(13, 36).anchor("feet", (6, 35)).collision((5, 32, 3, 4))
    g = Grid(*post.size, C)
    g.rect((4, 12), (8, 35), "wood.shadow")
    g.rect((5, 12), (6, 33), "wood")
    g.rect((2, 6), (10, 16), "ink")
    g.rect((3, 7), (9, 14), "gold")
    g.ellipse((6, 11), (2, 2 + tick % 2), "gold.highlight")
    g.polygon([(0, 6), (6, 1), (12, 6)], "steel.shadow")
    post.layer("lamp").paste(g)
    return post


def moonlight(size, tick):
    overlay = Image.new("RGBA", size, (24, 19, 78, 155))
    draw = ImageDraw.Draw(overlay)
    lights = [(16 * x + 8, 16 * y - 9) for x, y in LAMPS]
    lights.extend((16 * x + 8, 16 * y - 3) for x, y in HOUSES)
    for x, y in lights:
        for r in range(29 + tick % 2, 0, -1):
            draw.circle((x, y), r, (24, 19, 78, 5 * r))
        draw.circle((x, y), 9, (255, 142, 42, 48))
    return overlay


def render(out=Path("out/demos/world")):
    out.mkdir(parents=True, exist_ok=True)
    for name in ("day", "night"):
        clip = Animation(fps=8)
        for i in range(16):
            clip.add(village(i, night=name == "night").render(scale=3))
        clip.frame(0).save(out / f"{name}.png")
        clip.export(out / f"{name}.apng")


if __name__ == "__main__":
    render()
