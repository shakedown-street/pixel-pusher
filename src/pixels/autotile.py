"""Neighbor masks, palette-based terrain tiles and edge-matched Wang layouts."""
from collections.abc import Hashable, Mapping, Sequence
from dataclasses import dataclass
from math import isfinite
from random import Random
from typing import Self

from PIL import Image, ImageColor

from .sheet import pack

N, E, S, W = 1, 2, 4, 8
NE, SE, SW, NW = 16, 32, 64, 128
_SIDES = ((0, -1), (1, 0), (0, 1), (-1, 0))
_OFFSETS = _SIDES + ((1, -1), (1, 1), (-1, 1), (-1, -1))
_CORNERS = ((NE, N | E), (SE, S | E), (SW, S | W), (NW, N | W))
_DEFAULTS = {"water": "#358ec2", "sand": "#ebc67d", "foam": "#defaff"}
type Rows = Sequence[Sequence[object]]


def _positive(value: int) -> None:
    if type(value) is not int or value < 1:
        raise ValueError("Expected a positive integer")


def _weight(value: float) -> None:
    if not isfinite(value) or value <= 0:
        raise ValueError("Weights must be finite and positive")


def _size(rows: Rows) -> tuple[int, int]:
    if not rows or not rows[0] or any(len(row) != len(rows[0]) for row in rows):
        raise ValueError("Expected a nonempty rectangular map")
    return len(rows[0]), len(rows)


def neighbor_mask(rows: Rows, x: int, y: int, directions: int = 8) -> int:
    """Return same-value neighbors. Off-map cells never connect."""
    if directions not in (4, 8):
        raise ValueError("Use 4 or 8 directions")
    if not (0 <= y < len(rows) and 0 <= x < len(rows[y])):
        raise IndexError((x, y))
    return sum(1 << i for i, (dx, dy) in enumerate(_OFFSETS[:directions])
               if 0 <= y + dy < len(rows) and 0 <= x + dx < len(rows[y + dy])
               and rows[y + dy][x + dx] == rows[y][x])


def blob_mask(mask: int) -> int:
    """Drop diagonals unless both adjoining sides connect."""
    if type(mask) is not int or not 0 <= mask <= 255:
        raise ValueError("Expected an eight-bit mask")
    for diagonal, sides in _CORNERS:
        if mask & sides != sides:
            mask &= ~diagonal
    return mask


BLOB_MASKS = tuple(m for m in range(256) if blob_mask(m) == m)


def corners(mask: int) -> tuple[int, int]:
    """Return (inside, outside) corner flags using the diagonal bits."""
    mask = blob_mask(mask)
    inside = outside = 0
    for diagonal, sides in _CORNERS:
        if mask & sides == sides and not mask & diagonal:
            inside |= diagonal
        elif not mask & sides:
            outside |= diagonal
    return inside, outside


class Terrain:
    """Draw one named map layer. Surface variations are selected before borders."""

    def __init__(self, name: str, tile_size: int = 16,
                 palette: Mapping[str, str] | None = None):
        _positive(tile_size)
        self.name = name
        self.tile_size = tile_size
        colors = _DEFAULTS if palette is None else palette
        self.colors = {key: ImageColor.getcolor(color, "RGBA") for key, color in colors.items()}
        self._bands = []
        self._images = []
        self._weights = []
        self._cliff = []

    def transition(self, color: str, width: int = 1) -> Self:
        """Append a band from the exposed perimeter inward."""
        _positive(width)
        self._bands.extend([self.colors[color]] * width)
        return self

    def cliff(self, color: str, width: int = 1) -> Self:
        """Append a stripe to the profile repeated for each level of descent."""
        _positive(width)
        self._cliff.extend([self.colors[color]] * width)
        return self

    def variation(self, surface: str | Image.Image, weight: float = 1) -> Self:
        """Register a palette key or tile image. The first replaces the default fill."""
        _weight(weight)
        size = (self.tile_size, self.tile_size)
        if isinstance(surface, str):
            surface = Image.new("RGBA", size, self.colors[surface])
        if surface.size != size:
            raise ValueError("Variation must match tile size")
        self._images.append(surface.convert("RGBA"))
        self._weights.append(weight)
        return self

    def _surface(self, rng: Random) -> int:
        if not self._images:
            return 0
        return rng.choices(range(len(self._images)), self._weights)[0]

    def _tile(self, mask: int, surface: int, drops: Sequence[int]) -> Image.Image:
        n = self.tile_size
        if self._images:
            image = self._images[surface].copy()
        else:
            image = Image.new("RGBA", (n, n), self.colors[self.name])
        if not self._bands and not (self._cliff and any(drops)):
            return image
        inside, outside = corners(mask)
        bevel = min(len(self._bands), n // 4)
        pixels = image.load()
        for y in range(n):
            for x in range(n):
                distances = (y, n - 1 - x, n - 1 - y, x)
                depth = n
                face = n
                for i, d in enumerate(distances):
                    if d < drops[i] * len(self._cliff):
                        face = min(face, d)
                    if not mask & (1 << i):
                        depth = min(depth, d)
                    diagonal = _CORNERS[i][0]
                    other = distances[(i + 1) % 4]
                    if inside & diagonal:
                        depth = min(depth, max(d, other))
                    elif outside & diagonal:
                        # Cut across both exposed edges at 45 degrees.
                        depth = min(depth, max(0, d + other - bevel))
                if face < n:
                    pixels[x, y] = self._cliff[face % len(self._cliff)]
                elif depth < n and depth < len(self._bands):
                    pixels[x, y] = self._bands[depth]
        return image

    def generate_blob_set(self, *, seed: int = 0) -> dict[int, Image.Image]:
        """Generate all 47 canonical tiles in ascending mask order."""
        rng = Random(seed)
        return {m: self._tile(m, self._surface(rng), (0,) * 4) for m in BLOB_MASKS}

    def render(self, rows: Rows, *, heights: Sequence[Sequence[int]] | None = None,
               directions: int = 8, seed: int = 0) -> Image.Image:
        """Render matching cells over transparency, with cliffs on the higher side."""
        w, h = _size(rows)
        if directions not in (4, 8):
            raise ValueError("Use 4 or 8 directions")
        if heights is not None and (_size(heights) != (w, h) or
                                    any(type(z) is not int for row in heights for z in row)):
            raise ValueError("Expected an integer height for every cell")
        rng = Random(seed)
        n = self.tile_size
        result = Image.new("RGBA", (w * n, h * n))
        cache = {}
        for y, row in enumerate(rows):
            for x, name in enumerate(row):
                if name != self.name:
                    continue
                mask = neighbor_mask(rows, x, y, directions)
                if directions == 4:
                    mask |= NE | SE | SW | NW
                drops = [0] * 4
                if heights is not None and self._cliff:
                    for i, (dx, dy) in enumerate(_SIDES):
                        if 0 <= x + dx < w and 0 <= y + dy < h:
                            drops[i] = max(0, heights[y][x] - heights[y + dy][x + dx])
                key = (blob_mask(mask), self._surface(rng), tuple(drops))
                if key not in cache:
                    cache[key] = self._tile(*key)
                result.paste(cache[key], (x * n, y * n))
        return result


@dataclass(frozen=True)
class WangTile:
    """An image with edge labels in clockwise order, starting at north."""

    image: Image.Image
    north: Hashable
    east: Hashable
    south: Hashable
    west: Hashable
    weight: float = 1

    def __post_init__(self):
        _weight(self.weight)


def wang_tiles(tiles: Sequence[WangTile], width: int, height: int, *,
               seed: int = 0) -> Image.Image:
    """Fill a rectangle with matching edges, backtracking on dead ends."""
    _positive(width)
    _positive(height)
    if not tiles or any(t.image.size != tiles[0].image.size or t.image.mode != "RGBA"
                        for t in tiles):
        raise ValueError("Provide equal-size RGBA tiles")
    rng = Random(seed)
    placed = []
    choices = []
    while len(placed) < width * height:
        i = len(placed)
        if len(choices) == i:
            choices.append([t for t in tiles
                            if (i < width or t.north == placed[i - width].south)
                            and (i % width == 0 or t.west == placed[-1].east)])
        candidates = choices[i]
        if candidates:
            index = rng.choices(range(len(candidates)), [t.weight for t in candidates])[0]
            placed.append(candidates.pop(index))
        elif placed:
            choices.pop()
            placed.pop()
        else:
            raise ValueError("No matching Wang layout")
    return pack([tile.image for tile in placed], width)
