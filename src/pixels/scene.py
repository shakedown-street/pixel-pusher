"""Tile maps and depth-sorted objects on a native-resolution canvas."""
from collections.abc import Iterable
from dataclasses import dataclass, field
from random import Random
from typing import Self

from PIL import Image

from .autotile import Terrain, _positive
from .grid import Point, _check
from .sheet import preview
from .sprite import Piece, Rect, Sprite, _image


@dataclass
class _TileLayer:
    tile: Terrain | Image.Image
    depth: int
    solid: bool
    cells: set[Point] = field(default_factory=set)


@dataclass
class _Object:
    image: Image.Image
    origin: Point
    depth: int
    baseline: int


class Scene:
    """Compose in tile coordinates. Larger depths and lower feet draw last."""

    def __init__(self, width: int, height: int, tile_size: int = 16, *, seed: int = 0):
        for value in (width, height, tile_size):
            _positive(value)
        self.width, self.height = width, height
        self.tile_size = tile_size
        self.size = width * tile_size, height * tile_size
        self.seed = seed
        self._layers: dict[str, _TileLayer] = {}
        self._objects: list[_Object] = []
        self._occupied: set[Point] = set()
        self._solid: set[Point] = set()
        self._lights: list[Image.Image] = []

    def _cell(self, at: Point) -> Point:
        _check(at)
        x, y = at
        if not (0 <= x < self.width and 0 <= y < self.height):
            raise ValueError(f"Cell {at} outside scene")
        return x, y

    def fill(self, name: str, tile: Terrain | Piece, *, depth: int = 0,
             solid: bool = False) -> Self:
        """Cover the whole map with a named tile layer."""
        return self.paint(name, ((x, y) for y in range(self.height) for x in range(self.width)),
                          tile, depth=depth, solid=solid)

    def paint(self, name: str, cells: Iterable[Point], tile: Terrain | Piece | None = None,
              *, depth: int | None = None, solid: bool | None = None) -> Self:
        """Add cells. A new tile, depth or solidity applies to the entire layer."""
        points = {self._cell(p) for p in cells}
        layer = self._layers.get(name)
        if tile is None and layer is None:
            tile = Terrain(name, self.tile_size)
            if name not in tile.colors:
                raise ValueError(f"Supply a tile for new layer {name!r}")
        if tile is not None:
            if isinstance(tile, Terrain):
                if tile.tile_size != self.tile_size:
                    raise ValueError("Terrain tile size must match scene")
            else:
                tile = _image(tile).convert("RGBA")
                if tile.size != (self.tile_size, self.tile_size):
                    raise ValueError("Expected one scene-sized tile")
            if layer is None:
                layer = self._layers[name] = _TileLayer(tile, 0, False)
            else:
                layer.tile = tile
        if depth is not None:
            layer.depth = depth
        if solid is not None:
            layer.solid = solid
        layer.cells.update(points)
        return self

    def erase(self, name: str, cells: Iterable[Point]) -> Self:
        self._layers[name].cells.difference_update({self._cell(p) for p in cells})
        return self

    def occupied(self, at: Point) -> bool:
        """Whether an object reserves this cell, including non-solid objects."""
        return self._cell(at) in self._occupied

    def _blocked(self) -> set[Point]:
        return self._solid.union(*(layer.cells for layer in self._layers.values() if layer.solid))

    def collision_map(self) -> list[list[bool]]:
        """Return a snapshot indexed by [y][x], with True for blocked cells."""
        blocked = self._blocked()
        return [[(x, y) in blocked for x in range(self.width)] for y in range(self.height)]

    def _layout(self, piece: Piece, image: Image.Image, at: Point,
                depth: int) -> tuple[_Object, set[Point]]:
        n = self.tile_size
        x, y = at[0] * n, at[1] * n
        feet = piece.anchors.get("feet") if isinstance(piece, Sprite) else None
        if feet is not None:
            x += n // 2 - feet[0]
            y += n - 1 - feet[1]
        boxes = piece.collisions if isinstance(piece, Sprite) else []
        cells = set()
        for left, top, w, h in boxes or [(0, 0, *image.size)]:
            for row in range((y + top) // n, (y + top + h - 1) // n + 1):
                for col in range((x + left) // n, (x + left + w - 1) // n + 1):
                    cells.add((col, row))
        baseline = y + (feet[1] if feet else image.height - 1)
        return _Object(image, (x, y), depth, baseline), cells

    def place(self, piece: Piece, at: Point, *, depth: int = 1, solid: bool = True,
              overlap: bool = False) -> Self:
        """Place at the top left, or align a Sprite's feet to the cell's bottom center."""
        obj, cells = self._layout(piece, _image(piece).convert("RGBA"), self._cell(at), depth)
        for cell in cells:
            self._cell(cell)
        if not overlap and (cells & self._occupied or cells & self._blocked()):
            raise ValueError("Object footprint overlaps a reserved or blocked cell")
        self._add(obj, cells, solid)
        return self

    def _add(self, obj: _Object, cells: set[Point], solid: bool) -> None:
        self._objects.append(obj)
        self._occupied.update(cells)
        if solid:
            self._solid.update(cells)

    def scatter(self, piece: Piece, region: Rect | Iterable[Point], spacing: int = 1, *,
                seed: int | None = None, depth: int = 1, solid: bool = True) -> Self:
        """Greedily place disjoint footprints within a region, in seeded random order."""
        _positive(spacing)
        if isinstance(region, tuple) and len(region) == 4 and isinstance(region[0], int):
            x, y, w, h = region
            _positive(w)
            _positive(h)
            region = ((i, j) for j in range(y, y + h) for i in range(x, x + w))
        available = {self._cell(p) for p in region}
        candidates = sorted(available)
        Random(self.seed if seed is None else seed).shuffle(candidates)
        available.difference_update(self._blocked())
        image = _image(piece).convert("RGBA")

        def reserve(cells: set[Point]) -> None:
            for x, y in cells:
                for j in range(max(0, y - spacing + 1), min(self.height, y + spacing)):
                    for i in range(max(0, x - spacing + 1), min(self.width, x + spacing)):
                        available.discard((i, j))

        reserve(self._occupied)
        for at in candidates:
            obj, cells = self._layout(piece, image, at, depth)
            if cells <= available:
                self._add(obj, cells, solid)
                reserve(cells)
        return self

    def lighting(self, overlay: Piece) -> Self:
        """Alpha-composite a native-size lighting pass after all geometry."""
        image = _image(overlay).convert("RGBA")
        if image.size != self.size:
            raise ValueError("Lighting must match scene pixel dimensions")
        self._lights.append(image)
        return self

    def render(self, scale: int = 1) -> Image.Image:
        _positive(scale)
        result = Image.new("RGBA", self.size)
        n = self.tile_size

        def order(item: _TileLayer | _Object):
            if isinstance(item, _Object):
                return item.depth, 1, item.baseline
            return item.depth, 0, 0

        for item in sorted([*self._layers.values(), *self._objects], key=order):
            if isinstance(item, _Object):
                result.alpha_composite(item.image, item.origin)
                continue
            tile = item.tile
            if isinstance(tile, Terrain):
                rows = [[tile.name if (x, y) in item.cells else None
                         for x in range(self.width)] for y in range(self.height)]
                result.alpha_composite(tile.render(rows, seed=self.seed))
            else:
                for x, y in item.cells:
                    result.alpha_composite(tile, (x * n, y * n))
        for light in self._lights:
            result.alpha_composite(light)
        return result if scale == 1 else preview(result, scale)
