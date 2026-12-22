"""The river guard. Run with python -m demos.character."""

from math import cos, sin
from pathlib import Path

from pixels import (
    Animation,
    Atlas,
    Grid,
    Keyframe,
    Palette,
    Ramp,
    Sprite,
    Timeline,
    ease_in,
    ease_in_out,
    ease_out,
    pack,
    preview,
    validate,
)

RED = Palette(
    {
        "ink": "#1c1831",
        "steel": Ramp("#394366", "#869fc0", "#d8f5ed"),
        "cloth": Ramp("#761f41", "#d43646", "#ff8154"),
        "gold": Ramp("#a25538", "#f6ad3d", "#fff69a"),
    }
)
BLUE = RED.variant({"cloth": Ramp("#242c72", "#346ccd", "#62e4fc")})
FEET = (19, 34)
HITBOX = (13, 27, 12, 8)
ACTIONS = ("idle", "walk", "attack", "death")


def guard(stride=0, bob=0, *, reach=0, fall=0, palette=RED, weapon="sword"):
    """Keep the world pivot fixed while the hand and helmet follow the torso."""
    actor = Sprite(48, 40).anchor("feet", FEET).collision(HITBOX)
    shade = Grid(*actor.size, palette)
    shade.ellipse(FEET, (12, 3), "ink")
    actor.layer("shadow").paste(shade).opacity(0.35)

    body = Sprite(48, 40).anchor("waist", (19, 26))
    body.anchor("hand", (26 + max(0, reach), 24 - abs(stride) // 2))
    body.layer("cape").paste(cape(palette), (3, 16))
    for side in (-1, 1):
        x = 16 + 6 * (side == 1) + side * stride
        y = 29 - bob - min(fall, 4) - max(0, side * stride) // 2
        body.layer("boots").paste(boot(palette), (x - 3, y))
    body.layer("plate").paste(armor(palette), (11, 16))
    body.layer("helm").paste(helmet(palette), (6, 3))
    body.layer("weapon").paste(blade(palette, weapon, reach), "hand", pivot="grip")
    body.layer("shield").paste(shield(palette), (7 - stride // 2, 19))
    if fall == 6:
        actor.layer("guard").paste(body, (21, 21), pivot="waist", rotate=90)
    else:
        actor.layer("guard").paste(body, (19 + reach // 3, 26 + bob + fall), pivot="waist")
    return actor


def action(name, **gear):
    clip = Animation(fps=8)
    swing = Timeline(
        Keyframe(0, 0, ease_in_out),
        Keyframe(3, -4, ease_in),
        Keyframe(4, 5, ease_out),
        Keyframe(7, 0),
    )
    collapse = Timeline(Keyframe(0, 0, ease_in), Keyframe(5, 6))
    for phase in clip.cycle(8):
        i = phase.index
        match name:
            case "idle":
                pose = guard(bob=round(phase.sin(1)), **gear)
            case "walk":
                pose = guard(round(phase.sin(4)), -round(abs(phase.sin(2))), **gear)
            case "attack":
                pose = guard(reach=round(swing.at(i)), **gear)
            case "death":
                pose = guard(fall=round(collapse.at(i)), **gear)
            case _:
                raise ValueError(name)
        clip.add(pose)
    if name == "walk":
        clip.event(2, "right").event(6, "left")
    if name == "attack":
        clip.event(4, "impact")
    return clip


# Each part uses local pixel coordinates. The weapon turns around its grip.
def blade(colors, weapon, reach):
    g = Grid(31, 31, colors)
    angle = 0.22 + 0.25 * reach

    def point(x, y):
        return (
            15 + round(x * cos(angle) + y * sin(angle)),
            15 + round(x * sin(angle) - y * cos(angle)),
        )

    g.stroke([point(0, -3), point(0, 11)], "gold.shadow", width=2)
    if weapon == "sword":
        g.polygon([point(-1, 3), point(-1, 11), point(0, 13), point(2, 10), point(2, 3)], "steel")
        g.stroke([point(0, 4), point(0, 12)], "steel.highlight")
        g.stroke([point(-3, 3), point(4, 3)], "gold", width=2)
    elif weapon == "axe":
        g.polygon([point(-3, 10), point(4, 13), point(6, 10), point(5, 5), point(-3, 8)], "steel")
        g.stroke([point(4, 13), point(6, 10), point(5, 5)], "steel.highlight")
        g.stroke([point(0, 8), point(0, 11)], "gold", width=2)
    else:
        raise ValueError(weapon)
    g.circle((15, 15), 2, "steel.shadow")
    g.span(14, 14, 16, "steel")
    g.outline("ink")
    item = Sprite(31, 31).anchor("grip", (15, 15))
    item.layer("metal").paste(g)
    return item


def helmet(c):
    g = Grid(24, 20, c)
    g.polygon([(1, 9), (3, 3), (9, 1), (15, 3), (15, 6), (9, 4), (6, 8)], "cloth")
    g.stroke([(3, 5), (7, 2), (11, 2)], "cloth.highlight")
    g.rounded_rect((6, 5), (21, 17), 5, "steel.shadow")
    g.rounded_rect((7, 5), (21, 14), 4, "steel")
    g.stroke([(8, 9), (10, 6), (15, 6)], "steel.highlight")
    g.rect((10, 11), (22, 14), "ink")
    g.span(12, 17, 19, "gold.highlight")
    g.rect((12, 14), (21, 18), "steel")
    for x in (15, 18, 20):
        g.stroke([(x, 15), (x, 17)], "steel.shadow")
    g.rect((10, 9), (22, 10), "gold")
    g.span(9, 12, 18, "gold.highlight")
    g.circle((9, 12), 2, "gold.shadow")
    g.pixel((9, 11), "gold.highlight")
    g.outline("ink")
    return g


def cape(c):
    g = Grid(18, 18, c)
    g.polygon([(11, 1), (16, 3), (13, 16), (8, 14), (1, 15), (5, 11), (1, 11)], "cloth.shadow")
    g.polygon([(11, 2), (14, 4), (9, 12), (3, 13)], "cloth")
    g.stroke([(11, 3), (4, 10)], "cloth.highlight")
    g.outline("ink")
    return g


def armor(c):
    g = Grid(17, 16, c)
    g.rounded_rect((1, 1), (15, 13), 3, "steel.shadow")
    g.rect((4, 3), (14, 9), "steel")
    g.span(7, 8, 14, "steel.highlight")
    g.rect((2, 10), (14, 11), "ink")
    g.rect((9, 10), (11, 12), "gold")
    g.span(13, 3, 14, "cloth")
    g.outline("ink")
    return g


def boot(c):
    g = Grid(8, 7, c)
    g.rect((1, 1), (4, 5), "steel.shadow")
    g.rect((2, 4), (6, 5), "steel")
    g.outline("ink")
    return g


def shield(c):
    g = Grid(13, 15, c)
    g.polygon([(1, 3), (6, 1), (11, 3), (10, 10), (6, 13), (2, 10)], "gold")
    g.polygon([(2, 4), (6, 2), (10, 4), (9, 9), (6, 12), (3, 9)], "cloth.shadow")
    g.polygon([(2, 4), (6, 2), (6, 11), (3, 9)], "cloth")
    g.stroke([(6, 4), (6, 9)], "gold.highlight")
    g.span(6, 4, 8, "gold.highlight")
    g.outline("ink")
    return g


def render(out=Path("out/demos/character")):
    out.mkdir(parents=True, exist_ok=True)
    atlas = Atlas(extrude=1)
    rows = []
    for weapon, palette in (("sword", RED), ("axe", BLUE)):
        for name in ACTIONS:
            clip = action(name, palette=palette, weapon=weapon)
            if issues := validate(clip).issues:
                raise ValueError((weapon, name, issues[:3]))
            atlas.add(f"{weapon}_{name}", clip, pivot=FEET, collisions=[HITBOX])
            rows.append(clip.sheet(8))
    if validate(atlas).issues:
        raise ValueError("Overlapping atlas entries")
    atlas.export(out / "guard")
    preview(pack(rows, 1), 3).save(out / "poses.png")


if __name__ == "__main__":
    render()
