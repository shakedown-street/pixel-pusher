"""A lakeside cabin at sunset. Run with uv run python projects/landscape.py."""
from pathlib import Path

from PIL import Image

from pixels import Grid, preview

SIZE = (128, 80)
PALETTE = {
    "sky": "#493e89", "haze": "#ff9978", "cloud": "#ffbb8c",
    "sun": "#fff1ad", "peak": "#976092", "ridge": "#654d85",
    "pine": "#373463", "ink": "#201f42", "water": "#735d9e",
    "glint": "#cf80a0", "ember": "#ed745b", "wood": "#924459",
}


def pine(g: Grid, x: int, base: int, height: int, color: str) -> None:
    top = base - height
    g.stroke([(x, top), (x, base)], color, width=max(1, height // 14))
    if height < 10:
        g.polygon([(x, top), (x - 2, base), (x + 2, base)], color)
        return
    for i in range(3):
        y = top + i * height // 4
        r = max(1, height * (3 + i) // 24)
        g.polygon([(x, y), (x + r, y + height * 2 // 5),
                   (x, y + height // 3), (x - r, y + height * 2 // 5)], color)


def cabin() -> Image.Image:
    house = Grid(*SIZE, PALETTE)
    house.rect((26, 51), (46, 61), "wood")
    house.polygon([(36, 42), (46, 51), (26, 51)], "wood")
    house.rect((41, 43), (43, 49), "pine")
    house.stroke([(24, 52), (36, 41), (48, 52)], "pine", width=3)
    house.stroke([(36, 40), (49, 51)], "ember")
    house.rect((29, 54), (33, 61), "pine")
    house.rounded_rect((37, 53), (43, 58), 1, "ember")
    house.rect((38, 54), (42, 57), "sun")
    house.span(56, 38, 42, "wood")
    house.stroke([(40, 54), (40, 57)], "wood")
    house.outline("ink", only={"wood", "pine"})
    return house.image


def landscape() -> Image.Image:
    g = Grid(*SIZE, PALETTE)
    sky = Grid(SIZE[0], 45, PALETTE)
    sky.gradient("sky", "haze")
    g.image.paste(sky.image)
    g.flood_fill((0, 79), "water")

    g.circle((88, 30), 13, "sun")
    for x, y, r in [(60, 21, 12), (70, 24, 8), (109, 28, 17), (118, 25, 6)]:
        g.ellipse((x, y), (r, 1), "cloud")
    for x, y in [(44, 14), (53, 10), (57, 16)]:
        g.arc((x, y), (3, 2), 210, 360, "pine")
        g.arc((x + 6, y), (3, 2), 180, 330, "pine")

    # Overlapping ridges meet at the waterline.
    g.polygon([(0, 28), (20, 34), (46, 24), (60, 33), (69, 30),
               (84, 39), (110, 27), (127, 36), (127, 44), (0, 44)], "peak")
    g.polygon([(0, 29), (37, 39), (52, 35), (76, 44), (98, 40),
               (127, 31), (127, 44), (0, 44)], "ridge")
    for x in range(0, 128, 3):
        if x < 66 or x > 103:
            pine(g, x, 44, 3 + (x * 7 % 5), "pine")
    g.span(44, 0, 127, "pine")

    # Keep the reflected light inside a widening column on the lake.
    reflection = Grid(*SIZE, PALETTE)
    reflection.polygon([(82, 45), (94, 45), (107, 79), (69, 79)], "sun")
    with g.clip(reflection.image):
        g.dither("water", "glint", pattern="bayer", density=0.25)
        g.scatter("cloud", density=0.13, seed=42)
    for y, left, right in [(45, 78, 98), (47, 84, 96), (49, 79, 91),
                           (52, 83, 99), (56, 76, 89), (61, 86, 96), (67, 77, 86)]:
        g.span(y, left, right, "sun" if y < 53 else "cloud")
    for x, y in [(57, 48), (64, 54), (104, 51), (98, 59), (68, 64), (85, 72)]:
        g.span(y, x, x + 8, "glint")

    g.bezier([(42, 43), (35, 35), (49, 35), (36, 29)], "cloud", clean=True)
    g.image.alpha_composite(cabin())
    g.polygon([(0, 53), (24, 60), (48, 61), (66, 67), (47, 70),
               (33, 79), (0, 79)], "ink")
    g.polygon([(91, 79), (111, 70), (127, 67), (127, 79)], "ink")
    for x, base, height in [(2, 59, 50), (16, 61, 35), (53, 63, 18),
                            (114, 73, 23), (125, 71, 40)]:
        pine(g, x, base, height, "ink")
    # A few broken highlights lead from the doorstep to the shore.
    for x, y, length in [(28, 61, 7), (34, 63, 5), (39, 65, 7), (47, 66, 6)]:
        g.span(y, x, x + length, "wood")
    for x, y in [(6, 66), (18, 72), (25, 68), (109, 77), (121, 73)]:
        g.stroke([(x-2, y-2), (x, y), (x+2, y-3)], "pine")
    return g.image


def render() -> None:
    out = Path("out")
    out.mkdir(exist_ok=True)
    scene = landscape()
    scene.save(out / "landscape.png")
    preview(scene).save(out / "landscape-preview.png")


if __name__ == "__main__":
    render()
