"""Compare six environment tiles, each repeated three times per axis."""
from pathlib import Path

from pixels import Palette, Texture, pack, preview


def tiles():
    palette = Palette.load(Path(__file__).parent / "palettes/medieval.json")

    def tile():
        return Texture(24, 24, palette, seed=42)

    grass = tile().fill("grass")
    grass.clusters("grass.highlight", density=0.12)
    grass.clusters("grass.shadow", density=0.08)
    yield grass.image
    yield tile().noise(["wood.shadow", "wood", "wood.highlight"], scale=2).image
    stone = ["stone", "stone.highlight"]
    yield tile().voronoi(stone, cells=20, border="stone.shadow").image
    yield tile().fill("grass.shadow").cellular("grass", steps=4).image
    yield tile().bricks(stone, "stone.shadow").image
    yield tile().wood_grain(["wood.shadow", "wood", "wood", "wood.highlight"]).image


if __name__ == "__main__":
    out = Path("out/textures")
    out.mkdir(parents=True, exist_ok=True)
    frames = list(tiles())
    pack(frames, 3).save(out / "sheet.png")
    board = pack([pack([frame] * 9, 3) for frame in frames], 3)
    preview(board, 5).save(out / "comparison.png")
