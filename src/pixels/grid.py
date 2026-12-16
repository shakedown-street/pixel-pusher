"""Native pixel geometry. Coordinates are pixel centers, y increases down."""
from collections.abc import Iterable
from math import cos, floor, sin

from PIL import Image, ImageColor, ImageDraw

type Point = tuple[int, int]


def snap(x: float, y: float) -> Point:
    """Round to nearest pixel, ties toward positive infinity."""
    return floor(x + 0.5), floor(y + 0.5)


def joint(start: Point, length: float, radians: float) -> Point:
    """Resolve a clockwise bone angle from +x before rasterizing."""
    x, y = start
    return snap(x + length * cos(radians), y + length * sin(radians))


def _check(p: Point) -> None:
    x, y = p
    if type(x) is not int or type(y) is not int:
        raise TypeError("Use integer coordinates or snap(x, y) first")


def line_points(a: Point, b: Point) -> list[Point]:
    """Evenly distribute minor-axis steps with direction-independent ties."""
    _check(a)
    _check(b)
    x, y = a
    dx, dy = b[0] - x, b[1] - y
    n = max(abs(dx), abs(dy))
    if not n:
        return [a]
    return [(x + (i * dx + n // 2) // n, y + (i * dy + n // 2) // n)
            for i in range(n + 1)]


def clean_path(points: Iterable[Point]) -> list[Point]:
    """Remove repeats and redundant L elbows from an ordered, open stroke."""
    result = []
    for p in points:
        _check(p)
        if result and p == result[-1]:
            continue
        while len(result) >= 2:
            (x, y), (u, v) = result[-2:]
            if (abs(x - p[0]) == abs(y - p[1]) == 1
                    and (u, v) in ((x, p[1]), (p[0], y))):
                result.pop()
            else:
                break
        result.append(p)
    return result


class Grid:
    """Palette-keyed drawing on a transparent RGBA canvas. Edges clip."""

    def __init__(self, width: int, height: int, palette: dict[str, str]):
        _check((width, height))
        if min(width, height) < 1:
            raise ValueError("Grid dimensions must be positive")
        self.colors = {k: ImageColor.getcolor(v, "RGBA") for k, v in palette.items()}
        self.image = Image.new("RGBA", (width, height))
        self._draw = ImageDraw.Draw(self.image)

    def pixel(self, p: Point, color: str) -> None:
        _check(p)
        self._draw.point(p, fill=self.colors[color])

    def span(self, y: int, left: int, right: int, color: str) -> None:
        """Fill an inclusive horizontal run."""
        _check((left, y))
        _check((right, y))
        self._draw.line((left, y, right, y), fill=self.colors[color])

    def polygon(self, vertices: Iterable[Point], color: str) -> None:
        points = list(vertices)
        for p in points:
            _check(p)
        self._draw.polygon(points, fill=self.colors[color])

    def stroke(self, vertices: Iterable[Point], color: str, *, clean: bool = False) -> None:
        """Join integer vertices. Clean only strokes intended to be smooth."""
        points: list[Point] = []
        for p in vertices:
            _check(p)
            if points:
                points.extend(line_points(points[-1], p)[1:])
            else:
                points.append(p)
        if points:
            self._draw.point(clean_path(points) if clean else points, fill=self.colors[color])

    def outline(self, color: str, *, diagonals: bool = False) -> None:
        """Grow a one-cell border into transparent neighbors, including holes."""
        mask = self.image.getchannel("A")
        w, h = self.image.size
        offsets = [(1, 0), (-1, 0), (0, 1), (0, -1)]
        if diagonals:
            offsets += [(1, 1), (-1, -1), (1, -1), (-1, 1)]
        for y in range(h):
            for x in range(w):
                if not mask.getpixel((x, y)) and any(
                    0 <= x + dx < w and 0 <= y + dy < h
                    and mask.getpixel((x + dx, y + dy)) for dx, dy in offsets
                ):
                    self.pixel((x, y), color)
