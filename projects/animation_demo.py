"""A little knight marching in place."""
from pathlib import Path

from pixels import Animation, Grid, preview

COLORS = {"ink": "#211e3b", "dark": "#41436a", "steel": "#8398bd",
          "light": "#d3edf2", "red": "#ca3454", "fire": "#ff795a", "gold": "#ffd371"}


def draw_knight(stride: float, bob: float) -> Grid:
    g = Grid(24, 24, COLORS)
    s = round(stride)
    y = round(abs(bob))
    # Lift the forward-moving foot as it passes the planted foot.
    for side, color in [(-1, "dark"), (1, "steel")]:
        x = 11 + side * s
        foot = 21 - round(2 * max(0, side * bob))
        g.stroke([(11, 15 - y), (x, foot - 1)], color, width=3)
        g.rect((x - 1, foot - 1), (x + 2, foot), color)
        g.span(foot, x - 1, x + 2, "ink")
    g.polygon([(10, 11-y), (4, 16-y), (2, 18), (10, 17)], "red")
    g.rect((9, 11-y), (15, 16-y), "dark")
    g.span(14-y, 10, 15, "gold")
    g.rounded_rect((8, 5-y), (17, 12-y), 2, "steel")
    g.span(6-y, 10, 15, "light")
    g.rect((12, 8-y), (18, 9-y), "ink")
    g.pixel((15, 8-y), "gold")
    for x in (13, 15, 17):
        g.pixel((x, 11-y), "dark")
    g.stroke([(12, 5-y), (10, 3-y), (7, 3-y), (5, 5-y)], "red", width=2)
    g.span(3-y, 7, 10, "fire")
    # Shield swings opposite the near leg.
    x = 9 - round(stride / 2)
    g.circle((x, 14-y), 3, "ink")
    g.circle((x, 14-y), 2, "red")
    g.span(14-y, x-1, x+1, "gold")
    g.stroke([(x, 13-y), (x, 15-y)], "gold")
    g.outline("ink")
    return g


def render(out: Path) -> None:
    walk = Animation(fps=8)
    for phase in walk.cycle(8):
        walk.add(draw_knight(stride=phase.sin(4), bob=phase.cos(1)))
    walk.event(2, "right").event(6, "left")
    walk.export(out / "walk", columns=4)
    preview(walk.onion_skin(1), scale=12).save(out / "onion.png")
    preview(walk.sheet(4), scale=6).save(out / "poses.png")


if __name__ == "__main__":
    render(Path("out/animation"))
