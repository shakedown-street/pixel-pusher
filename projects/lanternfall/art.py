"""Lettering, icons, light and the arena. Village art comes from demos.world."""

from math import cos, sin, tau
from random import Random

from PIL import Image, ImageDraw

from demos.world import C, TILE, flowers, patches, tree
from pixels import Grid, Scene, Sprite, Terrain, Texture
from projects.lanternfall.duel import CENTER, RING

SCREEN = (384, 240)
INK = "#100e22"

# Five rows per glyph, top to bottom. "#" is ink.
FONT = {
    "A": ".#. #.# ### #.# #.#", "B": "##. #.# ##. #.# ##.", "C": ".## #.. #.. #.. .##",
    "D": "##. #.# #.# #.# ##.", "E": "### #.. ##. #.. ###", "F": "### #.. ##. #.. #..",
    "G": ".## #.. #.# #.# .##", "H": "#.# #.# ### #.# #.#", "I": "### .#. .#. .#. ###",
    "J": "..# ..# ..# #.# .#.", "K": "#.# #.# ##. #.# #.#", "L": "#.. #.. #.. #.. ###",
    "M": "#...# ##.## #.#.# #...# #...#", "N": "#..# ##.# #.## #..# #..#",
    "O": ".#. #.# #.# #.# .#.", "P": "##. #.# ##. #.. #..", "Q": ".##. #..# #..# #.#. .#.#",
    "R": "##. #.# ##. #.# #.#", "S": ".## #.. .#. ..# ##.", "T": "### .#. .#. .#. .#.",
    "U": "#.# #.# #.# #.# ###", "V": "#.# #.# #.# #.# .#.",
    "W": "#...# #...# #.#.# ##.## #...#", "X": "#.# #.# .#. #.# #.#",
    "Y": "#.# #.# .#. .#. .#.", "Z": "### ..# .#. #.. ###", "0": "### #.# #.# #.# ###",
    "1": ".#. ##. .#. .#. ###", "2": "##. ..# .#. #.. ###", "3": "##. ..# .#. ..# ##.",
    "4": "#.# #.# ### ..# ..#", "5": "### #.. ##. ..# ##.", "6": ".## #.. ### #.# ###",
    "7": "### ..# .#. .#. .#.", "8": "### #.# ### #.# ###", "9": "### #.# ### ..# ##.",
    ".": ". . . . #", ",": ".. .. .. .# #.", "!": "# # # . #", "?": "##. ..# .#. ... .#.",
    "'": "# # . . .", "-": "... ... ### ... ...", ":": ". # . # .", "/": "..# ..# .#. #.. #..",
    " ": "... ... ... ... ...",
}  # fmt: skip


def text(message, color="#fff5d6", *, shade=INK):
    """Letter in capitals, with an ink outline so it reads over any ground."""
    glyphs = [FONT[char].split() for char in message.upper()]
    width = sum(len(glyph[0]) + 1 for glyph in glyphs)
    g = Grid(width + 1, 7, {"color": color, "shade": shade})
    x = 1
    for glyph in glyphs:
        for y, row in enumerate(glyph):
            for dx, cell in enumerate(row):
                if cell == "#":
                    g.pixel((x + dx, y + 1), "color")
        x += len(glyph[0]) + 1
    g.outline("shade", diagonals=True)
    return g.image


def panel(lines, color="#fff5d6"):
    """A dark card with centered lines. The first line uses the accent color."""
    rows = [text(line, color if not i else "#fff5d6") for i, line in enumerate(lines)]
    width = max(row.width for row in rows) + 14
    g = Grid(width, 10 * len(rows) + 9, {"ink": INK, "fill": "#211b36", "rim": color})
    g.rounded_rect((0, 0), (width - 1, g.image.height - 1), 3, "ink")
    g.rounded_rect((1, 1), (width - 2, g.image.height - 2), 2, "rim")
    g.rounded_rect((2, 2), (width - 3, g.image.height - 3), 2, "fill")
    for i, row in enumerate(rows):
        g.image.alpha_composite(row, ((width - row.width) // 2, 6 + 10 * i))
    return g.image


def heart(full):
    g = Grid(11, 10, {"ink": INK, "red": "#d43646", "lit": "#ff9a7a", "dim": "#3b3050"})
    color = "red" if full else "dim"
    g.rounded_rect((1, 1), (4, 5), 1, color)
    g.rounded_rect((6, 1), (9, 5), 1, color)
    g.polygon([(1, 4), (9, 4), (5, 8)], color)
    if full:
        g.rect((2, 2), (3, 3), "lit")
    g.outline("ink")
    return g.image


def night(size, lights, strength=1.0):
    """Punch pools of light through the dark. Lights are (x, y, radius, rgb)."""
    dark = (16, 18, 75)
    full = round(138 * strength)
    overlay = Image.new("RGBA", size, (*dark, full))
    brush = ImageDraw.Draw(overlay)
    # Paint every halo from dim to bright so overlaps keep the brighter light.
    for step in range(20, 0, -1):
        for x, y, radius, rgb in lights:
            r = radius * step / 20
            tint = (*dark, full * (step - 6) // 14) if step > 6 else (*rgb, (7 - step) * 9)
            brush.ellipse((x - r, y - r * 0.8, x + r, y + r * 0.8), fill=tint)
    return overlay


def monolith(genome, lean):
    stone = Sprite(27, 46).anchor("feet", (13, 41)).collision((6, 36, 15, 6))
    g = Grid(*stone.size, {**C, **genome.palette})
    g.ellipse((13, 41), (12, 3), "shade")
    g.polygon([(5, 41), (7 + lean, 8), (13 + lean, 3), (19 + lean, 10), (21, 41)], "stone.shadow")
    g.polygon([(6, 40), (8 + lean, 9), (13 + lean, 4), (14 + lean, 12), (14, 40)], "stone")
    g.stroke([(7, 36), (8 + lean, 10), (13 + lean, 4)], "stone.highlight")
    for y in (15, 22, 29):
        g.stroke([(11 + lean // 2, y), (14 + lean // 2, y + 3), (11 + lean // 2, y + 5)], "ink",
                 width=3)
        g.stroke([(11 + lean // 2, y), (14 + lean // 2, y + 3), (11 + lean // 2, y + 5)], "glow")
    g.stroke([(5, 40), (9, 38), (13, 41), (18, 39), (21, 41)], "moss", width=2)
    g.outline("ink")
    stone.layer("stone").paste(g)
    return stone


STONES = [(4, 5), (8, 3), (15, 3), (19, 5)]


def arena(genome):
    """A clearing in the same woods, ringed by stones in the boss's colors."""
    scene = Scene(24, 15, tile_size=TILE, seed=genome.seed)

    def distance(x, y, grow=0):
        dx = (x * TILE + 8 - CENTER[0]) / (RING[0] + grow)
        dy = (y * TILE + 8 - CENTER[1]) / (RING[1] + grow)
        return dx * dx + dy * dy

    cells = {(x, y) for x in range(scene.width) for y in range(scene.height)}
    scene.fill("meadow", patches("grass", ["moss", "grass.highlight"]))
    for at, lean in zip(STONES, (-2, 1, -1, 2)):
        scene.place(monolith(genome, lean), at)
    edge = {(x, y) for x, y in cells if distance(x, y, 12) > 1}
    woods = {(x, y) for x, y in edge if y < 5 or x in (0, 23)}
    scene.scatter(tree(), woods, spacing=2)
    rng = Random(genome.seed)
    blooms = [cell for cell in sorted(edge) if not scene.occupied(cell) and rng.random() < 0.3]
    scene.paint("flowers", blooms, flowers("gold.highlight"))
    return split(scene, lambda ground: _ritual(ground, genome))


def _dirt(seed):
    colors = {**C, "dirt": "#8a6a5c", "clod": "#7a5a52", "dust": "#a08070"}
    terrain = Terrain("dirt", TILE, colors)
    for k in range(8):
        tile = Texture(TILE, TILE, colors, seed=k).fill("dirt")
        terrain.variation(tile.clusters(["clod", "dust"], density=0.05, size=4).image)
    return terrain.render([["dirt"] * 24] * 15, seed=seed)


def _worn_edge(seed):
    """An uneven ellipse, so the grass creeps into the clearing."""
    rng = Random(seed)
    edge = []
    for k in range(72):
        a, grow = tau * k / 72, rng.randint(0, 6)
        edge.append((round(CENTER[0] + (RING[0] + grow) * cos(a)),
                     round(CENTER[1] + (RING[1] + grow) * sin(a))))
    return edge


def _ritual(ground, genome):
    edge = _worn_edge(genome.seed)
    rim = Grid(*ground.size, C)
    rim.polygon(edge, "moss")
    rim.stroke([*edge, edge[0]], "moss", width=5)
    rim.stroke([*edge, edge[0]], "rut", width=2)
    ground.alpha_composite(rim.image)
    hole = Grid(*ground.size, C)
    hole.polygon(edge, "ink")
    ground.paste(_dirt(genome.seed), (0, 0), hole.image)
    g = Grid(*ground.size, {**genome.palette, "seam": "#4d3a45", "dust": "#a08070"})
    for r, color, width in ((132, "seam", 5), (131, "plate", 2), (120, "seam", 2),
                            (62, "seam", 4), (61, "plate", 2)):
        g.arc(CENTER, (r, round(r * RING[1] / RING[0])), 0, 360, color, width=width)

    def at(r, a):
        return round(CENTER[0] + r * cos(a)), round(CENTER[1] + r * sin(a) * RING[1] / RING[0])

    for k in range(24):
        a = tau * k / 24
        if k % 3:
            g.stroke([at(123, a), at(128, a)], "seam", width=2)
        else:
            rune = [at(119, a), at(108, a + 0.05), at(98, a), at(108, a - 0.05)]
            g.stroke([*rune, rune[0]], "seam", width=3)
            g.polygon(rune, "plate.shadow")
            g.stroke([at(114, a), at(104, a)], "glow")
    # Skip scattered pixels so the paint looks worn into the dirt.
    worn = Grid(*ground.size, {"clear": "#00000000", "solid": "#ffffff"})
    worn.rect((0, 0), ground.size, "solid")
    worn.scatter("clear", 0.13, seed=genome.seed)
    ground.paste(g.image, (0, 0), Image.composite(g.image, Image.new("RGBA", ground.size),
                                                  worn.image.getchannel("A")))


def split(scene, paint=None):
    """Separate a scene into its ground and depth-sorted (baseline, origin, image) props.

    Scene only renders whole images. The hero needs to pass behind roofs and trees,
    so take the placed objects out before drawing the tile layers.
    """
    props = [(obj.baseline, obj.origin, obj.image) for obj in scene._objects]
    scene._objects = []
    ground = scene.render()
    if paint:
        paint(ground)
    return ground, sorted(props, key=lambda prop: prop[0])

