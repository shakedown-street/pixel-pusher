"""Caldera, the Cinder King. Run with python -m projects.raid_boss."""

from math import cos, sin, tau
from pathlib import Path
from random import Random

from PIL import Image

from pixels import Grid, pack, preview

COLORS = {
    "ink": "#100e22",
    "deep": "#251935",
    "rock": "#403052",
    "steel": "#65547b",
    "edge": "#9985a1",
    "wine": "#641e3b",
    "rust": "#a22d3d",
    "red": "#df4335",
    "coral": "#ff7950",
    "gold": "#d58339",
    "amber": "#ffba48",
    "light": "#fff39a",
    "ivory": "#ffe5ae",
    "bone": "#d5a373",
    "tan": "#986052",
    "fire": "#ff671c",
    "hot": "#fffde1",
    "tile": "#242338",
    "seam": "#17172b",
    "rim": "#393950",
    "slate": "#302f46",
    "glyph": "#864054",
    "blue": "#468dd0",
    "ice": "#a4faff",
    "green": "#55ceaa",
    "violet": "#b889ff",
}


def boss(i=0):
    g = Grid(193, 161, COLORS)
    p, line = g.polygon, g.stroke
    lift = (0, 0, 1, 2, 2, 2, 1, 0)[i]
    with g.mirror():
        # Three pairs of splayed legs. Each knee sits above its planted tip.
        for x, y, tx, ty in [(42, 33, 17, 60), (25, 57, 11, 95), (28, 84, 13, 125)]:
            line([(78, 76), (x, y)], "ink", width=14)
            line([(78, 76), (x, y)], "deep", width=10)
            p(
                [
                    (x - 7, y - 1),
                    (x + 9, y + 6),
                    (tx + 6, ty + 6),
                    (tx - 7, ty + 7),
                    (tx - 6, ty - 2),
                ],
                "ink",
            )
            p(
                [
                    (x - 7, y),
                    (x + 3, y - 9),
                    (x + 22, y + 2),
                    (x + 15, y + 17),
                    (x + 4, y + 11),
                    (tx + 6, ty + 6),
                    (tx + 3, ty - 7),
                ],
                "rock",
            )
            p(
                [
                    (x - 7, y - 1),
                    (x + 9, y + 6),
                    (tx + 6, ty + 6),
                    (tx - 7, ty + 7),
                    (tx - 6, ty - 2),
                ],
                "ink",
            )
            p(
                [(x - 7, y), (x + 3, y - 9), (x + 17, y - 2), (x + 5, y + 3), (tx + 3, ty - 7)],
                "steel",
            )
            line([(x - 6, y), (x + 3, y - 9), (x + 11, y - 5)], "edge")
            p(
                [
                    (x - 8, y + 7),
                    (x + 2, y + 12),
                    (tx + 6, ty + 6),
                    (tx - 7, ty + 7),
                    (tx - 6, ty - 2),
                ],
                "ink",
            )
            p([(x - 7, y + 9), (x, y + 12), (tx - 5, ty + 3)], "rust")
            line([(x - 7, y + 6), (x + 2, y + 11)], "gold", width=3)
            line([(x - 7, y + 5), (x - 2, y + 8)], "ivory")
            line([(x, y + 2), (x + 4, y - 2), (x + 9, y)], "fire", width=2)
        g.ellipse((96, 81), (54, 39), "ink")
        for y in (116, 109, 102):
            p([(68, y - 12), (96, y - 6), (96, y + 7), (77, y + 2)], "deep")
            line([(72, y - 5), (96, y + 2)], "rust", width=2)
        # Basalt mantle with a broken, glowing rim.
        y = 63 - lift
        g.ellipse((96, y), (56, 42), "wine")
        g.ellipse((96, y - 3), (54, 39), "rock")
        for x, h in [(40, 49), (51, 31), (69, 19)]:
            h -= lift
            p([(x - 6, h), (x + 20, h + 12), (x + 29, h + 36), (x + 4, h + 28)], "ink")
            p([(x - 4, h + 3), (x + 18, h + 14), (x + 24, h + 30), (x + 5, h + 25)], "rock")
            p([(x - 3, h + 4), (x + 18, h + 14), (x + 8, h + 17)], "steel")
            line([(x - 3, h + 4), (x + 6, h + 9)], "edge")
            line(
                [(x + 3, h + 23), (x + 11, h + 19), (x + 14, h + 22), (x + 21, h + 20)],
                "red",
                width=3,
            )
            line([(x + 4, h + 22), (x + 11, h + 19), (x + 14, h + 22)], "amber")
        g.ellipse((96, y - 15), (35, 19), "ink")
        g.ellipse((96, y - 17), (32, 16), "red")
        g.ellipse((96, y - 18), (29, 13), "amber")

    # Stagger the flames so the crown breaks symmetry as it flickers.
    for j, x in enumerate(range(71, 123, 8)):
        t = (i + j * 3) % 8
        y = 45 - lift + (3 if 1 < j < 5 else -2)
        h = 32 - abs(x - 96) // 2 + (0, 3, 5, 3, 0, -2, -4, -2)[t]
        for d, c in enumerate(("red", "fire", "amber", "light")):
            w = 8 - 2 * d
            a = y - h + 6 * d
            p(
                [
                    (x - w, y),
                    (x - w, a + 10),
                    (x + 2, a + 4),
                    (x + 4 - t, a),
                    (x + w, a + 9),
                    (x + w - 2, y - 9),
                    (x + w + 2, y - 13),
                    (x + w, y),
                ],
                c,
            )
        g.rect((x + t - 4, y - h - 5), (x + t - 3, y - h - 3), "amber")

    with g.mirror():
        y = 51 - lift
        # Face plate and swept horns
        p([(96, y), (76, y - 4), (57, y + 17), (66, y + 44), (96, y + 60)], "ink")
        p(
            [
                (78, y + 16),
                (54, y + 8),
                (42, y - 6),
                (38, y - 21),
                (36, y + 1),
                (42, y + 19),
                (61, y + 33),
                (75, y + 34),
            ],
            "ink",
        )
        p(
            [
                (74, y + 18),
                (51, y + 8),
                (39, y - 12),
                (39, y + 2),
                (44, y + 17),
                (61, y + 30),
                (73, y + 31),
            ],
            "tan",
        )
        p(
            [(74, y + 18), (51, y + 8), (39, y - 12), (41, y + 4), (50, y + 15), (68, y + 24)],
            "ivory",
        )
        p([(50, y + 15), (68, y + 24), (64, y + 29), (48, y + 18), (41, y + 4)], "bone")
        line([(53, y + 10), (49, y + 16), (48, y + 20)], "tan")
        line([(64, y + 14), (57, y + 26)], "wine", width=5)
        line([(63, y + 14), (56, y + 25)], "amber", width=2)
        p(
            [
                (96, y + 4),
                (80, y),
                (68, y + 13),
                (66, y + 31),
                (75, y + 41),
                (83, y + 42),
                (86, y + 51),
                (96, y + 54),
            ],
            "tan",
        )
        p(
            [
                (96, y + 4),
                (80, y),
                (70, y + 13),
                (68, y + 27),
                (78, y + 37),
                (85, y + 39),
                (88, y + 48),
                (96, y + 50),
            ],
            "bone",
        )
        p([(96, y + 6), (81, y + 2), (72, y + 13), (70, y + 22), (91, y + 29)], "ivory")
        p([(70, y + 22), (82, y + 24), (94, y + 32), (90, y + 39), (76, y + 35)], "ink")
        p([(74, y + 25), (82, y + 26), (91, y + 32), (81, y + 33)], "red")
        line([(77, y + 27), (84, y + 30), (87, y + 31)], "amber", width=2)
        line([(80, y + 28), (84, y + 30)], "hot")
        p([(96, y + 36), (91, y + 43), (96, y + 42)], "deep")
        for x in (85, 91):
            p([(x, y + 45), (x + 4, y + 46), (x + 2, y + 55)], "ivory")
        p([(71, y + 39), (75, y + 52), (86, y + 60), (80, y + 41)], "gold")
        p([(72, y + 40), (78, y + 42), (84, y + 57), (77, y + 50)], "light")
        # Central crown gem
        p([(96, y - 8), (85, y - 12), (89, y + 8), (96, y + 24)], "wine")
        p([(96, y - 6), (87, y - 9), (91, y + 7), (96, y + 18)], "amber")
        p([(96, y - 6), (92, y + 2), (96, y + 12)], "red")
        line([(96, y - 3), (94, y + 2), (96, y + 6)], "light")

        # Forearms, gilded cuffs and hooked pincers
        b = lift
        line([(59, 89), (43, 98 + b), (39, 115 + b)], "ink", width=24)
        line([(59, 89), (43, 98 + b), (39, 115 + b)], "wine", width=18)
        p([(34, 92 + b), (48, 82), (60, 82), (57, 93), (48, 99 + b)], "rust")
        p([(34, 92 + b), (48, 82), (56, 82), (43, 90 + b)], "red")
        line([(36, 91 + b), (47, 84)], "coral")
        line([(52, 85), (48, 89), (52, 93), (56, 89), (52, 85)], "gold")
        for k in (0, 6):
            line([(32, 94 + b + k), (52, 101 + b + k)], "gold", width=4)
            line([(32, 93 + b + k), (46, 98 + b + k)], "light")
        y = 107 + b
        p(
            [
                (32, y),
                (54, y - 6),
                (71, y + 1),
                (79, y + 20),
                (62, y + 12),
                (57, y + 18),
                (71, y + 27),
                (81, y + 42),
                (52, y + 40),
                (28, y + 28),
                (19, y + 9),
                (17, y - 8),
            ],
            "ink",
        )
        p([(44, y + 1), (54, y - 4), (69, y + 3), (76, y + 16), (61, y + 9), (50, y + 16)], "rust")
        line([(49, y), (55, y - 3), (68, y + 3), (73, y + 11)], "coral", width=2)
        p(
            [
                (31, y + 1),
                (48, y - 1),
                (58, y + 18),
                (72, y + 29),
                (78, y + 40),
                (52, y + 38),
                (30, y + 27),
                (21, y + 9),
                (19, y - 5),
            ],
            "wine",
        )
        p(
            [
                (31, y + 1),
                (47, y),
                (58, y + 20),
                (72, y + 30),
                (76, y + 38),
                (49, y + 31),
                (28, y + 18),
                (21, y - 3),
            ],
            "rust",
        )
        p(
            [
                (31, y + 1),
                (47, y),
                (55, y + 17),
                (68, y + 29),
                (48, y + 25),
                (33, y + 14),
                (22, y - 1),
            ],
            "red",
        )
        p([(32, y + 3), (46, y + 1), (51, y + 11), (39, y + 9)], "coral")
        line([(24, y + 8), (38, y + 19), (45, y + 18), (50, y + 25), (68, y + 32)], "wine", width=4)
        line([(24, y + 8), (38, y + 19), (45, y + 18), (50, y + 25), (68, y + 32)], "fire", width=2)
        line([(29, y + 12), (38, y + 19), (45, y + 18), (50, y + 25), (60, y + 29)], "light")
        p([(59, y + 20), (64, y + 17), (66, y + 25)], "bone")
        p([(68, y + 27), (71, y + 24), (73, y + 31)], "ivory")
        line([(34, y + 3), (42, y + 2)], "ivory")
    g.outline("ink")
    return g.image


def raider(color, knight):
    g = Grid(17, 19, COLORS)
    for x in (5, 9):
        g.rect((x, 14), (x + 2, 16), "deep")
    g.rect((4, 8), (12, 13), "steel")
    g.polygon([(5, 8), (10, 8), (12, 15), (4, 14)], color)
    g.stroke([(6, 9), (5, 13)], "ice" if knight else "ivory")
    g.ellipse((8, 6), (4, 4), "rock")
    if knight:
        g.ellipse((8, 5), (4, 3), "edge")
        g.span(4, 6, 9, "ivory")
        g.rect((7, 1), (8, 6), color)
        g.stroke([(14, 2), (14, 11)], "ice")
        g.span(9, 12, 15, "gold")
        g.rect((1, 8), (4, 13), "gold")
        g.rect((2, 9), (4, 12), color)
    else:
        g.polygon([(3, 7), (6, 2), (11, 1), (12, 7)], color)
        g.stroke([(4, 6), (6, 3), (9, 2)], "ivory")
        g.span(7, 2, 13, "deep")
        g.stroke([(14, 5), (14, 14)], "gold")
        g.circle((14, 4), 2, color)
        g.pixel((14, 4), "hot")
    g.outline("ink")
    return g.image


def encounter(enemy=None):
    g = Grid(384, 256, COLORS)
    rng = Random(40)
    for y in range(0, 256, 16):
        for x in range(-16 if y % 32 else 0, 384, 32):
            g.rect((x, y), (x + 31, y + 15), "seam")
            g.rect((x + 1, y + 1), (x + 31, y + 15), rng.choice(["tile", "tile", "slate"]))
            g.span(y + 1, x + 2, x + 30, "rim")
            g.span(y + 4, x + 4, x + 6, "rim")
    center = (192, 131)

    def point(r, angle):
        return (192 + round(r * cos(angle)), 131 + round(0.62 * r * sin(angle)))

    for r, c, width in [
        (186, "seam", 14),
        (183, "rim", 8),
        (179, "glyph", 2),
        (165, "rim", 2),
        (116, "seam", 9),
        (113, "glyph", 2),
        (108, "rim", 2),
    ]:
        g.arc(center, (r, round(0.62 * r)), 0, 360, c, width=width)
    for k in range(48):
        a = tau * k / 48
        g.stroke([point(174, a), point(185, a)], "seam", width=2)
        if k % 3 == 0:
            g.polygon(
                [point(174, a), point(156, a + 0.037), point(144, a), point(156, a - 0.037)],
                "glyph",
            )
            g.stroke([point(165, a), point(154, a)], "coral")
    g.ellipse(center, (89, 46), "seam")
    g.ellipse(center, (77, 39), "ink")
    g.image.alpha_composite(boss() if enemy is None else enemy, (96, 5))
    # Two ranks, with shield bearers at the front and casters behind.
    for rank, count in enumerate((18, 22)):
        for k in range(count):
            a = -0.35 + (tau / 2 + 0.7) * k / (count - 1)
            x, y = point(126 + rank * 41 + rng.randrange(-4, 5), a)
            y += rng.randrange(-3, 4)
            color = rng.choice(("violet", "green", "blue") if rank else ("blue", "rust", "gold"))
            unit = raider(color, not rank)
            if x > center[0]:
                unit = unit.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            g.ellipse((x, y), (9, 4), "seam")
            g.image.alpha_composite(unit, (x - 8, y - 16))
    return g.image


def render():
    out = Path("out/raid_boss")
    out.mkdir(parents=True, exist_ok=True)
    preview(encounter(), 3).save(out / "encounter.png")
    frames = [boss(i) for i in range(8)]
    frames[0].save(out / "caldera.png")
    pack(frames, columns=4).save(out / "idle.png")
    loop = [preview(f, 5) for f in frames]
    loop[0].save(
        out / "preview.png", save_all=True, append_images=loop[1:], duration=125, loop=0, disposal=1
    )


if __name__ == "__main__":
    render()
