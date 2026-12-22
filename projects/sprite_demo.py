"""Assemble an orchard tree and compare eight uses of the same sprite."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from pixels import Grid, Palette, Ramp, Sprite, pack, preview

SIZE = (48, 64)
COLORS = Palette({
    "ink": "#302438",
    "bark": Ramp("#643543", "#a65739", "#ed9a54"),
    "leaf": Ramp("#17534b", "#31905a", "#9cd653"),
    "fruit": Ramp("#932443", "#fa4941", "#ffdf8f"),
    "bird": Ramp("#35448c", "#439cef", "#a6f7ff"),
})
AUTUMN = COLORS.variant({"leaf": Ramp("#973345", "#ed7037", "#ffd255")})


def trunk() -> Grid:
    g = Grid(*SIZE, COLORS)
    for path in ([(23, 49), (18, 40), (10, 34)], [(25, 45), (34, 36), (44, 36)]):
        g.stroke(path, "bark.shadow", width=4)
        g.stroke(path, "bark.highlight", width=2)
    g.polygon([(13, 59), (19, 54), (22, 33), (27, 33), (28, 53),
               (35, 59), (28, 58), (26, 60), (22, 58)], "bark.shadow")
    g.polygon([(16, 58), (21, 53), (22, 39), (25, 42), (24, 54),
               (27, 58), (22, 56)], "bark")
    g.stroke([(18, 57), (22, 53), (23, 46)], "bark.highlight")
    g.stroke([(28, 54), (31, 57)], "bark")
    g.outline("ink")
    return g


def foliage() -> Grid:
    g = Grid(*SIZE, COLORS)
    for x, y, r in [(23, 29, 11), (11, 27, 9), (35, 25, 10),
                    (14, 18, 10), (29, 17, 12), (23, 12, 10), (22, 23, 9)]:
        g.circle((x, y), r, "leaf.shadow")
        g.circle((x - 1, y - 2), r - 2, "leaf")
        g.ellipse((x - 3, y - r + 4), (4, 2), "leaf.highlight")
        g.span(y - r + 7, x - 7, x - 5, "leaf.highlight")
        g.span(y + 3, x + 2, x + 5, "leaf.shadow")
    g.outline("ink")
    return g


def bird() -> Sprite:
    g = Grid(10, 9, COLORS)
    g.span(8, 4, 6, "bark.highlight")
    g.polygon([(0, 3), (5, 5), (3, 7)], "bird.shadow")
    g.ellipse((5, 5), (3, 2), "bird")
    g.circle((6, 3), 2, "bird")
    g.span(6, 5, 7, "bird.highlight")
    g.span(5, 3, 5, "bird.shadow")
    g.pixel((7, 2), "ink")
    g.pixel((9, 3), "fruit.highlight")
    g.outline("ink")
    sprite = Sprite(10, 9).anchor("feet", (5, 8))
    sprite.layer("body").paste(g)
    return sprite


def tree() -> Sprite:
    sprite = Sprite(*SIZE).anchor("feet", (24, 60)).anchor("perch", (41, 35))
    sprite.collision((18, 52, 12, 10))
    shadow = Grid(*SIZE, COLORS)
    shadow.ellipse((24, 59), (19, 4), "ink")
    sprite.layer("trunk").paste(trunk())
    sprite.layer("shadow", z=-2).paste(shadow).opacity(0.45)

    crown = foliage()
    # The scattered highlights can cross the silhouette. Mask the whole layer.
    fleck = Grid(2, 1, COLORS)
    fleck.span(0, 0, 1, "leaf.highlight")
    sprite.layer("foliage").paste(crown).scatter(fleck, 58, seed=17).mask(crown)
    # Sample six of nine spaced fruit sites.
    sites = Grid(*SIZE, COLORS)
    for point in [(15, 11), (26, 9), (34, 16), (9, 22), (21, 19),
                  (28, 26), (16, 30), (38, 24), (23, 34)]:
        sites.pixel(point, "leaf")
    apple = Grid(5, 6, COLORS)
    apple.circle((2, 3), 2, "fruit.shadow")
    apple.rect((1, 2), (3, 4), "fruit")
    apple.pixel((1, 2), "fruit.highlight")
    apple.span(0, 2, 3, "ink")
    sprite.layer("fruit").scatter(apple, count=6, seed=12, mask=sites)
    return sprite


def variants() -> dict[str, Image.Image]:
    apple_tree = tree()
    leaves, fruit = apple_tree.layer("foliage"), apple_tree.layer("fruit")
    leaves.visible = fruit.visible = False
    frames = {"Trunk + shadow": apple_tree.render()}
    leaves.visible = True
    frames["Canopy"] = apple_tree.render()
    fruit.visible = True
    frames["Six apples"] = apple_tree.render()

    guest = bird()
    visitor = apple_tree.layer("visitor", z=-1).paste(guest, "perch", pivot="feet", flip_x=True)
    frames["Behind leaves"] = apple_tree.render()
    visitor.z = 1
    frames["On the branch"] = apple_tree.render()
    leaves.recolor(COLORS, AUTUMN)
    frames["Autumn"] = apple_tree.render()

    visitor.visible = False
    apple_tree.anchor("perch", (38, 35))  # Leave room for the larger tail.
    apple_tree.layer("big bird").paste(guest, "perch", pivot="feet", scale=2, flip_x=True)
    leaf = Grid(4, 3, AUTUMN)
    leaf.span(1, 0, 3, "leaf")
    leaf.span(0, 1, 2, "leaf.highlight")
    leaf.pixel((0, 2), "leaf.shadow")
    for i, point in enumerate([(7, 41), (11, 49), (4, 55), (36, 54)]):
        apple_tree.layer("fall").paste(leaf, point, rotate=i * 90, flip_y=i % 2 == 1)
    frames["Scale + rotate"] = apple_tree.render()

    debug = apple_tree.render()
    draw = ImageDraw.Draw(debug)
    for x, y, w, h in apple_tree.collisions:
        draw.rectangle((x, y, x + w - 1, y + h - 1), outline="#ff5aae")
    for x, y in apple_tree.anchors.values():
        draw.line((x - 2, y, x + 2, y), "#00ffff")
        draw.line((x, y - 2, x, y + 2), "#00ffff")
    frames["Anchors + hitbox"] = debug
    return frames


def render(out: Path = Path("out/sprites")) -> None:
    out.mkdir(parents=True, exist_ok=True)
    frames = variants()
    pack(list(frames.values()), 4).save(out / "sheet.png")
    board = Image.new("RGB", (976, 652), "#171929")
    draw = ImageDraw.Draw(board)
    font = ImageFont.load_default(size=17)
    for i, (label, frame) in enumerate(frames.items()):
        x, y = 16 + 240 * (i % 4), 16 + 316 * (i // 4)
        draw.rounded_rectangle((x, y, x + 223, y + 303), 10, "#292e46")
        image = preview(frame, 4)
        board.paste(image, (x + 16, y + 8), image)
        draw.text((x + 112, y + 282), label, "#fff1cc", font=font, anchor="mm")
    board.save(out / "comparison.png")


if __name__ == "__main__":
    render()
