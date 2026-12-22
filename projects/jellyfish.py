"""A swimming jellyfish. Edit the scanlines, timing and joints here."""
from math import cos, pi, sin, tau
from pathlib import Path

from PIL import Image

from pixels import Grid, joint, pack, preview

PALETTE = {
    "ink": "#241935", "shade": "#97355c", "rose": "#e85567",
    "melon": "#ff915e", "light": "#ffd17b", "shine": "#fff5cd",
}


def frame(i: int) -> Image.Image:
    g = Grid(32, 32, PALETTE)
    phase = tau * i / 8
    top = 4 - round(2 * cos(phase))
    # Three connected segments per arm, with a delayed wave toward the tips.
    for k in range(-2, 3):
        p = (15 + 3 * k, top + 11)
        arm = [p]
        for j in range(3):
            angle = pi / 2 - .12 * k + .55 * sin(phase - .85 * j + .4 * k)
            p = joint(p, 3 if k % 2 == 0 else 2, angle)
            arm.append(p)
        g.stroke(arm, "shade" if k % 2 else "rose", clean=True)
        g.pixel(p, "light" if k % 2 == 0 else "melon")

    # Half-widths give direct control over staircase rhythm.
    flare = round(sin(phase))
    widths = [3, 5, 6, 7, 8, 8, 9, 9, 9, 10 + flare, 10 + flare, 9 + flare]
    for y, r in enumerate(widths):
        g.span(top + y, 15 - r, 15 + r, "shade")
        if y < 11:
            g.span(top + y, 15 - r, 15 + r - 1, "rose")
        if y < 9:
            g.span(top + y, 15 - r, 15 + r - (1 if y < 4 else 3), "melon")
        if y < 4:
            g.span(top + y, 15 - r, 16 - y, "light")
    with g.mirror("x"):
        for x in (8, 13):
            g.span(top + 11, x - 1, x + 1, "rose")
            g.span(top + 12, x - 1, x + 1, "shade")
    g.span(top + 2, 11, 13, "shine")
    g.pixel((10, top + 3), "shine")
    g.pixel((20, top + 4), "light")
    for x in (12, 19):
        if i == 5:
            g.span(top + 7, x, x + 1, "ink")
        else:
            g.rect((x, top + 5), (x + 1, top + 7), "ink")
            g.pixel((x, top + 5), "shine")
    g.span(top + 8, 15, 16, "ink")
    g.outline("ink")
    return g.image


def render() -> None:
    out = Path("out")
    out.mkdir(exist_ok=True)
    frames = [frame(i) for i in range(8)]
    sheet = pack(frames, columns=4)
    sheet.save(out / "jelly.png")
    preview(sheet).save(out / "preview.png")
    preview(frames[0], 16, grid=True).save(out / "grid.png")
    loop = [preview(f, 10) for f in frames]
    loop[0].save(out / "loop.png", save_all=True, append_images=loop[1:],
                 duration=125, loop=0)


if __name__ == "__main__":
    render()
