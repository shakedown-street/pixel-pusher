"""Build a shoreline atlas and a lake with a terraced island."""
from pathlib import Path

from pixels import Terrain, Texture, pack, preview


def lake():
    colors = {
        "~": "#287caa", "ripple": "#419ec0", "sand": "#edc680", "foam": "#bcf2ec",
        "#": "#7ba551", "grass": "#a6c65a", "rim": "#c9d96e",
        "rock": "#986448", "shade": "#603f40",
    }
    water = Terrain("~", 16, colors).transition("sand", 2).transition("foam")
    land = Terrain("#", 16, colors).cliff("rim").cliff("rock", 3).cliff("shade")
    for seed, weight in enumerate((5, 3, 1)):
        for terrain, fleck in ((water, "ripple"), (land, "grass")):
            texture = Texture(16, 16, colors, seed=seed).fill(terrain.name)
            texture.clusters(fleck, density=0.03 * (seed + 1), size=3)
            terrain.variation(texture.image, weight)
    rows = [
        "############",
        "###~~~~~~~##",
        "##~~~~~~~~~#",
        "#~~~####~~~#",
        "#~~~###~~~##",
        "##~~~~~~~###",
        "####~~~#####",
        "############",
    ]
    heights = [[int(cell == "#") for cell in row] for row in rows]
    heights[3][5] = heights[3][6] = 2
    image = water.render(rows, seed=42)
    image.alpha_composite(land.render(rows, heights=heights, seed=42))
    return pack(list(water.generate_blob_set().values()), 8), image


if __name__ == "__main__":
    out = Path("out/terrain")
    out.mkdir(parents=True, exist_ok=True)
    sheet, image = lake()
    sheet.save(out / "sheet.png")
    preview(image, 4).save(out / "lake.png")
