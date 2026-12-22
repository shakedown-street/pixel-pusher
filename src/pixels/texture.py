"""Seeded, palette-keyed textures on a repeating pixel grid."""
from collections.abc import Mapping, Sequence
from math import cos, sin, tau
from random import Random
from typing import Self

from PIL import Image, ImageColor

from .grid import RGBA, _check

_GRASS = {"grass": "#678547", "grass_light": "#b7bf64", "grass_dark": "#314635"}
type Colors = str | Sequence[str]


def _integer(value: int, minimum: int = 1) -> None:
    if type(value) is not int or value < minimum:
        raise ValueError(f"Expected an integer >= {minimum}")


def _density(value: float) -> None:
    if not 0 <= value <= 1:
        raise ValueError("Density must be between 0 and 1")


class Texture:
    """Each operation paints in place. Explicit seeds leave the shared stream alone."""

    def __init__(self, width: int, height: int, palette: Mapping[str, str] | None = None,
                 *, seed: int = 0):
        _check((width, height))
        if min(width, height) < 1:
            raise ValueError("Texture dimensions must be positive")
        if palette is None:
            palette = _GRASS
        if not palette:
            raise ValueError("Expected at least one color")
        self.colors = {k: ImageColor.getcolor(v, "RGBA") for k, v in palette.items()}
        self.image = Image.new("RGBA", (width, height))
        self._random = Random(seed)

    def _rng(self, seed: int | None) -> Random:
        return self._random if seed is None else Random(seed)

    def _colors(self, keys: Colors) -> list[RGBA]:
        if isinstance(keys, str):
            keys = [keys]
        if not keys:
            raise ValueError("Expected at least one color")
        return [self.colors[key] for key in keys]

    def render(self) -> Image.Image:
        return self.image.copy()

    def fill(self, color: str) -> Self:
        self.image.paste(self.colors[color], (0, 0, *self.image.size))
        return self

    def noise(self, colors: Colors, *, scale: int = 1, seed: int | None = None) -> Self:
        """Quantize periodic value noise. Scale approximates lattice spacing in pixels."""
        _integer(scale)
        shades = self._colors(colors)
        rng = self._rng(seed)
        w, h = self.image.size
        nx, ny = max(1, round(w / scale)), max(1, round(h / scale))
        lattice = [[rng.random() for _ in range(nx)] for _ in range(ny)]

        def sample(row, x, t):
            return row[x] * (1 - t) + row[(x + 1) % nx] * t

        pixels = self.image.load()
        for y in range(h):
            j, dy = divmod(y * ny, h)
            v = dy / h
            for x in range(w):
                i, dx = divmod(x * nx, w)
                a = sample(lattice[j], i, dx / w)
                b = sample(lattice[(j + 1) % ny], i, dx / w)
                value = a * (1 - v) + b * v
                pixels[x, y] = shades[min(int(value * len(shades)), len(shades) - 1)]
        return self

    def voronoi(self, colors: Colors, *, cells: int = 12, border: str | None = None,
                seed: int | None = None) -> Self:
        """Color by nearest site, optionally drawing one-sided cell boundaries."""
        _integer(cells)
        shades = self._colors(colors)
        edge = self.colors[border] if border is not None else None
        rng = self._rng(seed)
        w, h = self.image.size
        sites = [divmod(p, w) for p in rng.sample(range(w * h), min(cells, w * h))]
        paint = [rng.choice(shades) for _ in sites]

        def nearest(x, y):
            best = w * w + h * h
            for index, (sy, sx) in enumerate(sites):
                dx, dy = abs(x - sx), abs(y - sy)
                distance = min(dx, w - dx) ** 2 + min(dy, h - dy) ** 2
                if distance < best:
                    best, owner = distance, index
            return owner

        owners = [[nearest(x, y) for x in range(w)] for y in range(h)]
        pixels = self.image.load()
        for y, row in enumerate(owners):
            for x, owner in enumerate(row):
                boundary = owner != row[x - 1] or owner != owners[y - 1][x]
                pixels[x, y] = edge if edge is not None and boundary else paint[owner]
        return self

    def cellular(self, color: str, *, density: float = 0.5, steps: int = 3,
                 seed: int | None = None) -> Self:
        """Overlay live cells after synchronous 3x3 majority votes including self."""
        _density(density)
        _integer(steps, 0)
        paint = self.colors[color]
        rng = self._rng(seed)
        w, h = self.image.size
        live = [[rng.random() < density for _ in range(w)] for _ in range(h)]
        for _ in range(steps):
            live = [[sum(live[j % h][i % w] for j in (y - 1, y, y + 1)
                         for i in (x - 1, x, x + 1)) >= 5
                     for x in range(w)] for y in range(h)]
        pixels = self.image.load()
        for y, row in enumerate(live):
            for x, alive in enumerate(row):
                if alive:
                    pixels[x, y] = paint
        return self

    def bricks(self, colors: Colors, mortar: str, *, width: int = 8, height: int = 4,
               seed: int | None = None) -> Self:
        """Fit staggered courses to the tile with one pixel of mortar."""
        _integer(width, 2)
        _integer(height, 2)
        shades = self._colors(colors)
        grout = self.colors[mortar]
        rng = self._rng(seed)
        w, h = self.image.size
        columns = max(1, min(w // 2, round(w / width)))
        # An even course count keeps the half-brick offset across the join.
        rows = 1 if h < 4 else 2 * min(h // 4, max(1, round(h / (2 * height))))
        pixels = self.image.load()
        for y in range(h):
            row, dy = divmod(y * rows, h)
            if dy < rows:
                course = [rng.choice(shades) for _ in range(columns)]
            offset = (row % 2) * (w // (2 * columns))
            for x in range(w):
                col, dx = divmod(((x + offset) % w) * columns, w)
                pixels[x, y] = grout if dx < columns or dy < rows else course[col]
        return self

    def wood_grain(self, colors: Colors, *, rings: int = 4, vertical: bool = False,
                   seed: int | None = None) -> Self:
        """Trace uneven growth bands along the board."""
        _integer(rings)
        shades = self._colors(colors)
        rng = self._rng(seed)
        a, b, c = (rng.random() * tau for _ in range(3))
        w, h = self.image.size
        pixels = self.image.load()
        for y in range(h):
            for x in range(w):
                u, v = (y / h, x / w) if vertical else (x / w, y / h)
                warp = 0.26 * sin(tau * u + a) + 0.13 * sin(tau * (2 * u + v) + b)
                phase = (rings * v + warp + 0.24 * cos(tau * v + c) + c) % 1
                pixels[x, y] = shades[int(phase * len(shades))]
        return self

    def clusters(self, colors: Colors, *, density: float = 0.1, size: int = 4,
                 seed: int | None = None) -> Self:
        """Grow connected patches up to size pixels, painting round(area*density) cells."""
        _density(density)
        _integer(size)
        shades = self._colors(colors)
        rng = self._rng(seed)
        w, h = self.image.size
        remaining = round(w * h * density)
        pixels = self.image.load()
        starts = list(range(w * h))
        rng.shuffle(starts)
        painted = set()
        while remaining:
            start = starts.pop()
            if start in painted:
                continue
            paint = rng.choice(shades)
            frontier = [start]
            count = 0
            while frontier and count < size and remaining:
                p = frontier.pop(rng.randrange(len(frontier)))
                if p in painted:
                    continue
                painted.add(p)
                count += 1
                remaining -= 1
                y, x = divmod(p, w)
                pixels[x, y] = paint
                frontier.extend((y * w + (x - 1) % w, y * w + (x + 1) % w,
                                 (p - w) % (w * h), (p + w) % (w * h)))
        return self

    def seamless(self) -> Self:
        """Match opposite edge pixels exactly, including the four corners."""
        w, h = self.image.size
        self.image.paste(self.image.crop((0, 0, 1, h)), (w - 1, 0))
        self.image.paste(self.image.crop((0, 0, w, 1)), (0, h - 1))
        return self
