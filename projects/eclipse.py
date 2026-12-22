"""Vesper, Keeper of the Eclipse. Run with python -m projects.eclipse."""

from math import cos, sin, tau
from pathlib import Path

from pixels import Animation, Atlas, Grid, Palette, Ramp, Sprite, preview, validate
from projects.raid_boss import boss, encounter

MOON = Palette(
    {
        "night": Ramp("#0b0b20", "#1c1639", "#39255b"),
        "wing": Ramp("#303368", "#5055a2", "#8485dc"),
        "veil": Ramp("#492764", "#784188", "#c46eb6"),
        "gold": Ramp("#914354", "#e89545", "#ffe388"),
        "moon": Ramp("#9889b9", "#ddd6ed", "#fff9df"),
        "star": Ramp("#11668a", "#1de1dc", "#c6fff2"),
    },
    max_colors=18,
)
ECLIPSE = MOON.variant(
    {
        "star": Ramp("#a52a45", "#ff622a", "#fff6a2"),
        "wing": Ramp("#562350", "#952653", "#e35755"),
        "veil": Ramp("#3c2140", "#7c3146", "#f08756"),
    }
)
INK = "night.shadow"
FEET = (96, 126)
BODY = (63, 62, 67, 68)


def halo():
    g = Grid(107, 107, MOON)
    for r, c, w in [
        (48, INK, 6),
        (47, "gold.shadow", 4),
        (47, "gold.highlight", 1),
        (44, "gold", 1),
        (40, "gold", 1),
    ]:
        g.arc((53, 53), r, 0, 360, c, width=w)
    for k in range(24):
        a = tau * k / 24

        def ray(r, t=0):
            return (53 + round(r * cos(a + t)), 53 + round(r * sin(a + t)))

        g.stroke([ray(41), ray(44)], "gold")
        if k % 3 == 0:
            g.polygon([ray(52), ray(44, 0.09), ray(35), ray(44, -0.09)], "gold.highlight")
            g.stroke([ray(48), ray(40)], "gold.shadow", width=3)
            g.stroke([ray(47), ray(42)], "star")
    g.outline(INK)
    return g


def wing():
    """Draw the left fan from the longest flight feather to the shoulder."""
    g = Grid(81, 125, MOON)
    p, l = g.polygon, g.stroke
    for i, (x, y) in enumerate([(4, 110), (17, 119), (32, 115), (45, 106), (55, 95)]):
        a = 18 + i * 9
        p([(a, 27), (a + 21, 47), (x + 19, y - 19), (x, y), (x + 1, y - 32)], INK)
        p([(a, 32), (a + 17, 47), (x + 15, y - 20), (x + 2, y - 5), (x + 3, y - 32)], "wing.shadow")
        p([(a, 32), (a + 6, 45), (x + 6, y - 24), (x + 2, y - 5), (x + 3, y - 32)], "wing")
        l([(x + 3, y - 20), (x + 7, y - 25), (x + 14, y - 27)], "veil.highlight", width=2)
        l([(x + 3, y - 15), (x + 7, y - 20), (x + 12, y - 22)], "gold")
        l([(x + 5, y - 29), (x + 9, y - 39)], "wing.highlight")
    for row in range(2):
        for j in range(4):
            x = 7 + j * 13 + row * 6
            y = 75 - j * 3 - row * 20
            c = "wing" if row else "veil"
            p([(x + 5, y - 44), (x + 28, y - 31), (x + 18, y - 15), (x, y), (x, y - 18)], "night")
            p(
                [
                    (x + 6, y - 41),
                    (x + 24, y - 31),
                    (x + 16, y - 16),
                    (x + 2, y - 5),
                    (x + 2, y - 18),
                ],
                c + ".shadow",
            )
            p([(x + 6, y - 41), (x + 16, y - 28), (x + 3, y - 9), (x + 3, y - 21)], c)
            l([(x + 3, y - 10), (x + 8, y - 17), (x + 11, y - 19)], c + ".highlight")
    p([(10, 42), (18, 16), (35, 4), (59, 13), (78, 41), (64, 58), (43, 37), (29, 30)], "night")
    p([(12, 37), (20, 16), (35, 6), (58, 15), (72, 37), (45, 26), (32, 22)], "wing")
    p([(19, 23), (24, 14), (35, 6), (54, 14), (34, 12)], "wing.highlight")
    l([(11, 40), (32, 23), (46, 27), (64, 43)], "gold.shadow", width=5)
    l([(12, 38), (32, 22), (46, 26), (64, 42)], "gold.highlight", width=2)
    for r, c in [
        (13, INK),
        (11, "gold"),
        (9, "gold.highlight"),
        (8, "night"),
        (5, "star.shadow"),
        (3, "star"),
    ]:
        g.circle((33, 27), r, c)
    l([(33, 22), (33, 32)], "star.highlight")
    g.outline(INK)
    return g


def mantle():
    g = Grid(91, 101, MOON)
    g.ellipse((45, 40), (43, 39), "night")
    with g.mirror():
        for j in range(4):
            x = 4 + j * 11
            y = 73 + j * 8
            g.polygon([(x, 32), (x + 23, 42), (x + 14, y - 9), (x + 7, y), (x, y - 15)], INK)
            g.polygon(
                [(x + 2, 33), (x + 21, 42), (x + 13, y - 11), (x + 7, y - 4), (x + 2, y - 16)],
                "veil.shadow",
            )
            g.stroke([(x + 3, y - 18), (x + 7, y - 10), (x + 13, y - 17)], "veil.highlight")
        for y in (61, 49, 37):
            g.polygon([(10, y - 19), (45, y - 5), (45, y + 15), (27, y + 7)], "wing.shadow")
            g.stroke([(13, y - 14), (29, y + 3), (45, y + 11)], "wing", width=3)
            g.stroke([(16, y - 12), (30, y + 1), (45, y + 9)], "wing.highlight")
        g.stroke([(8, 27), (20, 43), (45, 55)], "gold", width=4)
        g.stroke([(8, 25), (20, 41), (45, 53)], "gold.highlight")
    for r, c in [(15, INK), (13, "gold"), (10, "night"), (8, "star.shadow"), (6, "star")]:
        g.polygon([(45, 60 - r), (45 + r * 2 // 3, 60), (45, 60 + r), (45 - r * 2 // 3, 60)], c)
    g.stroke([(45, 55), (45, 62)], "star.highlight", width=2)
    g.outline(INK)
    return g


def mask(blink):
    g = Grid(93, 77, MOON)
    p, l = g.polygon, g.stroke
    g.ellipse((46, 35), (39, 29), "night")
    with g.mirror():
        p(
            [
                (46, 11),
                (25, 7),
                (3, 2),
                (11, 24),
                (5, 42),
                (14, 40),
                (10, 55),
                (20, 51),
                (21, 62),
                (46, 74),
            ],
            "wing.shadow",
        )
        p([(46, 13), (23, 11), (6, 5), (17, 24), (10, 37), (26, 26)], "wing.highlight")
        p(
            [(46, 30), (18, 22), (13, 44), (21, 41), (17, 51), (26, 49), (24, 57), (46, 72)],
            "moon.shadow",
        )
        p([(46, 31), (18, 25), (16, 39), (24, 37), (21, 47), (29, 45), (27, 54), (46, 67)], "moon")
        p([(46, 32), (25, 34), (32, 49), (46, 60)], "moon.highlight")
        g.circle((30, 35), 15, INK)
        g.circle((30, 35), 12, "night")
        if not blink:
            for r, c in [(10, "star.shadow"), (8, "star"), (5, INK)]:
                g.circle((31, 35), r, c)
            g.circle((28, 32), 2, "star.highlight")
            g.span(41, 32, 35, "star.highlight")
        else:
            l([(21, 34), (29, 39), (39, 37)], "star", width=2)
        p([(46, 38), (27, 27), (14, 25), (3, 10), (23, 17), (46, 24)], "gold.shadow")
        p([(46, 34), (26, 24), (15, 22), (4, 10), (24, 17), (46, 22)], "gold")
        l([(6, 11), (25, 18), (46, 23)], "gold.highlight", width=2)
        p([(46, 25), (35, 15), (30, 4), (40, 11), (46, 2)], "gold.highlight")
        p([(46, 29), (38, 17), (46, 6)], "gold.shadow")
        p([(46, 24), (41, 17), (46, 10)], "star")
        l([(46, 13), (46, 18)], "star.highlight")
    p([(46, 37), (55, 47), (46, 64), (37, 47)], INK)
    p([(46, 40), (53, 47), (46, 59), (39, 47)], "gold.shadow")
    p([(46, 40), (52, 46), (46, 51), (40, 47)], "gold.highlight")
    p([(40, 47), (46, 51), (46, 59)], "gold")
    g.outline(INK)
    return g


def talon():
    g = Grid(31, 27, MOON)
    g.ellipse((15, 8), (12, 6), "gold.shadow")
    for x, y in [(2, 6), (11, 9), (20, 6)]:
        g.polygon([(x, y), (x + 6, y - 3), (x + 9, y + 4), (x + 3, y + 15), (x, y + 9)], INK)
        g.polygon(
            [(x + 1, y), (x + 6, y - 1), (x + 7, y + 4), (x + 3, y + 11), (x + 1, y + 6)], "gold"
        )
        g.stroke([(x + 1, y + 3), (x + 3, y), (x + 5, y)], "gold.highlight")
        g.stroke([(x + 2, y + 7), (x + 3, y + 11)], "moon.highlight")
    g.outline(INK)
    return g


def idle():
    fan, ring, chest, foot = wing(), halo(), mantle(), talon()
    faces = [mask(False), mask(True)]
    clip = Animation(fps=8)
    for phase in clip.cycle(8):
        rise = round(phase.sin(3))
        sweep = round(phase.cos(3))
        bird = Sprite(193, 161).anchor("feet", FEET).collision(BODY)
        bird.layer("halo").paste(ring, (96, 56 - rise // 2), pivot=(53, 53))
        for side in (-1, 1):
            bird.layer("wings").paste(
                fan, (96 + side * (27 + sweep), 65 - rise * 2), pivot=(67, 40), flip_x=side > 0
            )
        bird.layer("mantle").paste(chest, (51, 53 - rise))
        for side in (-1, 1):
            bird.layer("talons").paste(
                foot, (96 + side * 25, 126 - rise // 2), pivot=(15, 8), flip_x=side > 0
            )
        bird.layer("mask").paste(faces[phase.index == 6], (50, 24 - rise))
        clip.add(bird)
    return clip


def render():
    out = Path("out/eclipse")
    out.mkdir(parents=True, exist_ok=True)
    clip = idle()
    eclipse = Animation(fps=8)
    comparison = Animation(fps=8)
    for i in range(len(clip)):
        frame = clip.frame(i)
        eclipse.add(MOON.swap(frame, ECLIPSE))
        board = Sprite(386, 161)
        board.layer("pair").paste(boss(i)).paste(frame, (193, 0))
        comparison.add(preview(board.render(), 3))
    comparison.export(out / "comparison.apng")
    comparison.export(out / "comparison.gif")
    clip.frame(0).save(out / "vesper.png")
    preview(encounter(clip.frame(0)), 3).save(out / "encounter.png")
    atlas = Atlas(extrude=1)
    for name, animation in [("idle", clip), ("eclipse", eclipse)]:
        animation.export(out / name, columns=4)
        atlas.add(name, animation, pivot=FEET, collisions=[BODY])
    if validate(atlas).issues:
        raise ValueError("Overlapping atlas frames")
    atlas.export(out / "vesper_atlas")


if __name__ == "__main__":
    render()
