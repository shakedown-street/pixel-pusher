"""Lanternford. Run with python -m demos.world."""

from math import sin, tau
from pathlib import Path
from random import Random

from PIL import Image, ImageDraw

from pixels import Animation, Grid, Palette, Ramp, Scene, Sprite, Terrain, Texture, preview
from demos.character import BLUE, idle

PALETTE = Palette.load(Path(__file__).with_name("medieval.json"))
C = dict(
    PALETTE,
    ink="#282138",
    grass="#8bb957",
    moss="#72a34e",
    leaf="#47934e",
    pine="#22524a",
    lime="#c0d95c",
    water="#287f9f",
    deep="#246b92",
    ripple="#67c7c9",
    foam="#bcf4d9",
    sand="#f3cc81",
    road="#e0ab69",
    rut="#b67b54",
    plaster="#ffdc98",
    smoke="#fff5d6ac",
    mist="#fff5d65c",
    shade="#20173165",
)
TILE = 16
HOUSES = [(3, 6), (8, 5), (16, 6), (21, 5), (6, 14), (18, 14)]
LAMPS = [(9, 8), (14, 8), (2, 10), (21, 10)]
WINDOWS = [(19, 71), (53, 71)]
ATTIC = (36, 52)
HOUSE_FEET = (36, 90)
LAMP_FEET = (6, 35)
FLAME = (6, 11)


def village(tick=0, *, night=False, seed=23):
    """Only the animation changes with tick. The seed fixes the layout."""
    scene = Scene(24, 15, tile_size=TILE, seed=seed)
    river = set()
    for y in range(scene.height):
        west = 10 if 5 <= y <= 10 else 11
        east = 15 if y < 4 else 14
        river.update((x, y) for x in range(west, east))
    road = {(x, y) for x in range(scene.width) for y in (8, 9)}
    for x, y in HOUSES:
        road.update((x, j) for j in range(min(y, 9), max(y, 9) + 1))
    scene.fill("meadow", patches("grass", ["moss", "grass.highlight"]))
    scene.paint("lane", road, patches("road", "sand").transition("rut"))
    crossing(scene, river, river & road, tick)

    for i, cell in enumerate(HOUSES):
        scene.place(cottage(tick + i * 3, blue=i % 3 == 1), cell)
    for i, cell in enumerate(LAMPS):
        scene.place(lantern(tick + 3 * i), cell)
    scene.place(idle(tick), (7, 9))
    scene.place(face_left(idle(tick + 3, palette=BLUE, weapon="axe")), (16, 9))

    meadow = {(x, y) for x in range(scene.width) for y in range(scene.height)} - road - river
    woods = {(x, y) for x, y in meadow if y < 4 or y > 12 or x in (0, scene.width - 1)}
    scene.scatter(tree(), woods, spacing=2)
    rng = Random(seed)
    blooms = [cell for cell in sorted(meadow) if not scene.occupied(cell) and rng.random() < 0.32]
    for i, color in enumerate(("foam", "gold.highlight", "cloth.highlight")):
        scene.paint(f"flowers{i}", blooms[i::3], flowers(color))
    if night:
        scene.lighting(moonlight(scene.size, tick))
    return scene


def face_left(actor):
    """Layer transforms affect pixels. Mirror the pivot and boxes too."""
    width, height = actor.size
    x, y = actor.anchors["feet"]
    mirrored = Sprite(width, height).anchor("feet", (width - 1 - x, y))
    for left, top, w, h in actor.collisions:
        mirrored.collision((width - left - w, top, w, h))
    mirrored.layer("guard").paste(actor, flip_x=True)
    return mirrored


def crossing(scene, river, bridge, tick):
    """Keep the water continuous under the deck and block only exposed cells."""
    water = Terrain("water", TILE, C).transition("rut").transition("sand").transition("ripple", 2)
    scene.paint("river", river, water)
    # Sample a middle row to continue the side banks past the map edges.
    for y in (0, scene.height - 1):
        row = sorted(x for x, j in river if j == y)
        strip = water.render([["water"] * len(row)] * 3)
        for i, x in enumerate(row):
            tile = strip.crop((i * TILE, TILE, (i + 1) * TILE, 2 * TILE))
            scene.paint(f"current{x}_{y}", [(x, y)], tile)
    rng = Random(scene.seed)
    water_cells = sorted(river - bridge)
    rng.shuffle(water_cells)
    for phase in range(8):
        scene.paint(f"waves{phase}", water_cells[phase::8], ripples(tick + phase * 2), solid=True)
    bank = reeds()
    scene.paint("west", [(11, 2), (10, 6), (11, 13)], bank)
    east = bank.image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    scene.paint("east", [(14, 3), (13, 7), (13, 11)], east)
    scene.paint("bridge", bridge, decking())
    for y in (8, 9):
        cells = [cell for cell in bridge if cell[1] == y]
        scene.paint(f"rail{y}", cells, railing(0 if y == 8 else 10))


def patches(base, detail):
    terrain = Terrain(base, TILE, C)
    for seed in range(8):
        tile = Texture(TILE, TILE, C, seed=seed).fill(base)
        tile.clusters(detail, density=0.045, size=4)
        terrain.variation(tile.image)
    return terrain


def flowers(color):
    g = Grid(TILE, TILE, C)
    for x, y in [(4, 9), (8, 6), (12, 11)]:
        g.ellipse((x, y + 3), (3, 1), "moss")
        g.stroke([(x - 2, y + 2), (x, y + 3), (x + 2, y + 1)], "leaf")
        g.circle((x, y), 1, color)
        g.pixel((x, y), "gold")
    return g


def reeds():
    g = Grid(TILE, TILE, C)
    g.ellipse((4, 12), (5, 2), "deep")
    g.span(14, 4, 8, "foam")
    g.ellipse((6, 11), (3, 2), "stone.shadow")
    g.ellipse((6, 10), (2, 1), "stone")
    g.span(9, 5, 6, "stone.highlight")
    for x, y in [(0, 6), (3, 2), (6, 4)]:
        g.stroke([(2, 12), (x, y)], "pine", width=2)
        g.stroke([(2, 11), (x, y)], "lime")
        g.rect((x, y - 2), (x, y), "wood.shadow")
    return g


def decking():
    tile = Texture(TILE, TILE, C).wood_grain(["wood", "wood", "rut"], rings=2, vertical=True)
    planks = Grid(TILE, TILE, C)
    for x in (0, 8):
        planks.rect((x, 0), (x, 15), "wood.shadow")
        planks.rect((x + 1, 0), (x + 1, 15), "wood.highlight")
        planks.pixel((x + 4, 7), "ink")
    tile.image.alpha_composite(planks.image)
    return tile


def railing(top):
    g = Grid(TILE, TILE, C)
    g.rect((0, top + 2), (15, top + 4), "wood.shadow")
    g.span(top + 2, 0, 15, "wood.highlight")
    g.rect((5, top), (10, top + 5), "ink")
    g.rect((6, top + 1), (9, top + 4), "wood")
    g.span(top + 1, 6, 9, "sand")
    g.pixel((8, top + 3), "gold")
    return g


def ripples(tick):
    g = Grid(TILE, TILE, C)
    # Taper the crests to a point before each wraps back upstream.
    for x, phase in [(6, tick), (10, tick + 8)]:
        t = phase % 16
        width = min(t, 16 - t) // 2
        if width:
            y = 3 + t * 2 // 3
            g.span(y + 1, x - width, x + 1, "deep")
            g.span(y, x - width, x + width, "ripple")
            if width >= 3:
                g.span(y - 1, x, x + 2, "foam")
    return g


def cottage(tick, blue=False):
    house = Sprite(73, 94).anchor("feet", HOUSE_FEET).collision((14, 73, 45, 17))
    g = Grid(*house.size, C)
    g.ellipse((36, 86), (35, 7), "shade")
    g.rect((9, 53), (63, 89), "ink")
    g.rect((11, 54), (61, 86), "plaster")
    g.rect((11, 59), (61, 65), "wood.highlight")
    for x in (12, 25, 47, 60):
        g.rect((x, 54), (x + 1, 86), "wood")
    for y in (61, 82):
        g.rect((10, y), (62, y + 2), "wood.shadow")
    for center, _ in WINDOWS:
        x = center - 3
        g.rect((x, 67), (x + 7, 77), "ink")
        g.rect((x + 1, 68), (x + 6, 75), "gold")
        g.rect((x + 1, 70), (x + 6, 75), "gold.highlight")
        g.span(72, x, x + 7, "wood")
        g.rect((x + 3, 67), (x + 3, 76), "wood")
        g.rect((x - 2, 78), (x + 9, 80), "wood.shadow")
        g.span(78, x - 2, x + 9, "leaf")
        for dx in (0, 4, 7):
            g.circle((x + dx, 77), 1, "foam" if blue else "cloth.highlight")
            g.pixel((x + dx, 77), "cloth")
    g.rounded_rect((28, 64), (44, 88), 6, "wood.shadow")
    g.rect((28, 74), (44, 88), "wood.shadow")
    for x in (30, 34, 38, 42):
        g.rect((x, 69), (x + 1, 86), "wood")
    for y in (73, 83):
        g.span(y, 29, 34, "ink")
        g.pixel((33, y), "steel")
    g.circle((40, 79), 1, "gold.highlight")
    g.rect((26, 87), (46, 89), "stone")
    g.span(87, 26, 46, "stone.highlight")
    house.layer("walls").paste(g)
    chimney = Texture(10, 23, C).bricks(["stone", "stone.highlight"], "stone.shadow", width=5)
    flue = 20 if blue else 52
    house.layer("chimney").paste(chimney, (flue - 4, 23))
    roof = Grid(*house.size, C)
    roof.rect((flue - 6, 22), (flue + 7, 25), "stone.shadow")
    roof.span(22, flue - 6, flue + 7, "stone.highlight")
    roof.polygon([(3, 59), (17, 31), (55, 31), (69, 59)], "ink")
    for i in range(5):
        y = 33 + i * 5
        x = 18 - i * 3
        roof.rect((x, y), (72 - x, y + 4), "cloth")
        roof.span(y, x, 72 - x, "cloth.highlight")
        for j in range(x + 2 + i % 2 * 4, 72 - x, 8):
            roof.rect((j, y + 2), (j, y + 4), "cloth.shadow")
            roof.span(y + 4, j - 1, j + 1, "cloth.shadow")
    roof.polygon([(18, 59), (36, 38), (54, 59)], "wood.shadow")
    roof.polygon([(23, 58), (36, 42), (49, 58)], "plaster")
    roof.stroke([(17, 57), (36, 36), (55, 57)], "gold", width=2)
    roof.circle(ATTIC, 4, "wood.shadow")
    roof.circle(ATTIC, 2, "gold.highlight")
    roof.outline("ink")
    tiles = house.layer("roof").paste(roof)
    if blue:
        tiles.recolor(PALETTE, PALETTE.variant({"cloth": Ramp("#234062", "#387b9b", "#78cbd3")}))
    smoke = Grid(*house.size, C)
    for j in (0, 8):
        t = (tick + j) % 16
        smoke.circle((flue + t // 3, 19 - t), 2 + t // 7, "smoke" if t < 10 else "mist")
    house.layer("smoke").paste(smoke)
    return house


def tree():
    oak = Sprite(45, 58).anchor("feet", (22, 53)).collision((18, 46, 9, 8))
    g = Grid(*oak.size, C)
    g.ellipse((22, 52), (20, 5), "shade")
    g.polygon([(12, 53), (19, 48), (18, 30), (26, 30), (26, 47), (32, 53)], "wood.shadow")
    g.stroke([(17, 51), (22, 46), (22, 31)], "wood", width=3)
    g.stroke([(22, 46), (30, 37)], "wood.shadow", width=3)
    for x, y, r in [(23, 31, 12), (12, 26, 11), (32, 25, 11), (16, 16, 12), (26, 11, 10)]:
        g.circle((x, y), r, "pine")
        g.circle((x - 1, y - 2), r - 2, "leaf")
        for dx, dy, size in [(-5, -3, 4), (0, -5, 5), (5, -2, 3), (-1, 1, 3)]:
            g.circle((x + dx, y + dy), size, "moss")
            g.span(y + dy - 2, x + dx - 2, x + dx, "grass.highlight")
        g.span(y - 8, x - 3, x + 1, "lime")
        g.span(y + 5, x + 1, x + 4, "pine")
    g.stroke([(17, 53), (15, 49), (19, 52), (21, 48)], "leaf")
    oak.layer("tree").paste(g)
    return oak


def lantern(tick):
    post = Sprite(13, 36).anchor("feet", LAMP_FEET).collision((5, 32, 3, 4))
    g = Grid(*post.size, C)
    g.rect((4, 12), (8, 35), "wood.shadow")
    g.rect((5, 12), (6, 33), "wood")
    g.rect((2, 6), (10, 16), "ink")
    g.rect((3, 7), (9, 14), "gold")
    g.ellipse(FLAME, (2, 2 + tick % 2), "gold.highlight")
    g.polygon([(0, 6), (6, 1), (12, 6)], "steel.shadow")
    g.stroke([(1, 6), (6, 2)], "steel")
    g.rect((3, 33), (9, 35), "stone.shadow")
    g.span(33, 4, 8, "stone.highlight")
    g.span(17, 3, 9, "gold")
    g.pixel((6, 1), "gold.highlight")
    post.layer("lamp").paste(g)
    return post


def moonlight(size, tick):
    def position(cell, feet, bulb):
        x, y = cell
        return (
            x * TILE + TILE // 2 + bulb[0] - feet[0],
            (y + 1) * TILE - 1 + bulb[1] - feet[1],
        )

    lights = []
    for cell in HOUSES:
        for window in WINDOWS:
            lights.append((position(cell, HOUSE_FEET, window), 21))
        lights.append((position(cell, HOUSE_FEET, ATTIC), 12))
    for i, cell in enumerate(LAMPS):
        flicker = round(2 * sin(tau * (tick + 3 * i) / 8))
        lights.append((position(cell, LAMP_FEET, FLAME), 46 + flicker))

    # Paint all halos from dim to bright so overlaps keep the brighter light.
    overlay = Image.new("RGBA", size, (16, 18, 75, 130))
    draw = ImageDraw.Draw(overlay)
    for step in range(32, 0, -1):
        tint = (16, 18, 75, 5 * (step - 6)) if step > 6 else (255, 158, 51, (7 - step) * 9)
        for center, radius in lights:
            draw.circle(center, radius * step // 32, tint)
    return overlay


def render(out=Path("out/demos/world")):
    out.mkdir(parents=True, exist_ok=True)
    day = Animation(fps=8)
    night = Animation(fps=8)
    for tick in range(16):
        frame = village(tick).render()
        day.add(preview(frame, 3))
        frame.alpha_composite(moonlight(frame.size, tick))
        night.add(preview(frame, 3))
    for name, clip in [("day", day), ("night", night)]:
        clip.frame(0).save(out / f"{name}.png")
        clip.export(out / f"{name}.apng")


if __name__ == "__main__":
    render()
