"""Compare palette swaps on a single watchtower sprite."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from pixels import Grid, Palette, preview


def palettes() -> dict[str, Palette]:
    base = Palette.load(Path(__file__).parent / "palettes/medieval.json")
    return {
        "Medieval": base,
        "Winter": base.variant("winter"),
        "Night": base.variant("night"),
        "Azure": base.variant({"cloth": "#3268bb"}),
        "Hue +90": base.hue_shift(90),
    }


def watchtower(palette: Palette) -> Image.Image:
    g = Grid(48, 48, palette)
    # Ripples and the banks of the island.
    g.ellipse((23, 39), (21, 5), "water.shadow")
    g.ellipse((23, 40), (20, 3), "water")
    for y, x, length in [(39, 2, 4), (41, 8, 6), (43, 23, 5), (40, 37, 7)]:
        g.span(y, x, x + length, "water.highlight")
    g.ellipse((23, 36), (17, 5), "grass.shadow")
    g.ellipse((23, 35), (17, 4), "grass")
    g.span(38, 14, 21, "grass.highlight")
    for x, y in [(11, 18), (37, 14), (41, 24), (6, 25)]:
        g.rect((x - 1, y + 6), (x, 35), "wood.shadow")
        for top in range(y, 33, 4):
            g.polygon([(x, top), (x - 4, top + 6), (x + 4, top + 6)], "grass.shadow")
            g.polygon([(x, top), (x - 4, top + 5), (x, top + 4)], "grass")
            g.stroke([(x, top), (x - 2, top + 3)], "grass.highlight")

    # Staggered masonry with a recessed doorway and iron straps.
    g.rect((14, 19), (32, 36), "stone.shadow")
    g.rect((15, 22), (30, 35), "stone")
    g.rect((15, 22), (19, 35), "stone.highlight")
    for y in range(23, 36, 3):
        for x in range(16 + y % 2 * 3, 31, 7):
            g.span(y, x, x + 1, "stone" if x < 19 else "stone.shadow")
    for x in (18, 26):
        g.rounded_rect((x - 1, 23), (x + 2, 27), 1, "stone.shadow")
        g.rect((x, 24), (x + 1, 26), "gold")
        g.stroke([(x, 24), (x, 25)], "gold.highlight")
    g.rounded_rect((19, 28), (27, 39), 4, "stone.shadow")
    g.rounded_rect((20, 29), (26, 39), 3, "wood")
    g.rect((22, 30), (22, 36), "wood.highlight")
    g.rect((24, 30), (24, 36), "wood.shadow")
    for y in (32, 35):
        g.span(y, 20, 23, "steel.shadow")
        g.span(y, 20, 22, "steel")
        g.pixel((21, y), "steel.highlight")
    g.pixel((25, 33), "gold.highlight")
    g.span(37, 18, 28, "stone.highlight")
    g.span(38, 17, 29, "stone")
    g.span(39, 16, 30, "stone.shadow")

    # Stepped roof tiles, gold finial and forked pennant.
    g.rect((12, 19), (34, 20), "wood.shadow")
    g.span(19, 13, 29, "wood.highlight")
    for y in range(18, 7, -1):
        radius = y - 7
        g.span(y, 23 - radius, 23 + radius, "cloth.shadow")
        if y % 3:
            g.span(y, 23 - radius, 23 + radius // 3, "cloth")
            g.span(y, 23 - radius, 23 - radius // 2, "cloth.highlight")
    g.stroke([(23, 2), (23, 8)], "gold.shadow")
    g.polygon([(24, 3), (35, 3), (32, 5), (35, 7), (24, 7)], "cloth")
    g.span(3, 24, 35, "cloth.highlight")
    g.span(7, 24, 35, "cloth.shadow")
    g.circle((27, 5), 1, "gold.highlight")
    g.circle((23, 2), 1, "gold")
    g.pixel((23, 1), "gold.highlight")
    g.outline("steel.shadow")
    return g.image


def render(out: Path = Path("out/palettes")) -> None:
    out.mkdir(parents=True, exist_ok=True)
    choices = palettes()
    base = choices["Medieval"]
    sprite = watchtower(base)
    ramps = [key for key in base if "." not in key]
    width = 256
    board = Image.new("RGB", (112 + width * len(choices), 340 + 28 * len(ramps)), "#141523")
    draw = ImageDraw.Draw(board)
    font = ImageFont.load_default(size=18)
    for row, key in enumerate(ramps):
        draw.text((24, 330 + 28 * row), key.title(), "#c1c3d9", font=font, anchor="lm")
    for column, (name, palette) in enumerate(choices.items()):
        image = base.swap(sprite, palette)
        stem = name.lower().replace(" +", "-")
        palette.save_png(image, out / f"{stem}.png")
        palette.save_gpl(out / f"{stem}.gpl")
        x = 104 + width * column
        draw.text((x + 120, 30), name, "#fff4da", font=font, anchor="mm")
        draw.rectangle((x, 56, x + 239, 295), "#26283b")
        enlarged = preview(image, 5)
        board.paste(enlarged, (x, 56), enlarged)
        for row, key in enumerate(ramps):
            y = 320 + 28 * row
            for i, color in enumerate(palette.ramp(key)):
                left = x + i * 80
                draw.rectangle((left, y, left + 79, y + 19), color)
    board.save(out / "comparison.png")


if __name__ == "__main__":
    render()
