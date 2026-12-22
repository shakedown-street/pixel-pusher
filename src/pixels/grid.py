"""Native pixel geometry. Coordinates are pixel centers, y increases down."""
from collections.abc import Callable, Iterable, Iterator, Mapping
from contextlib import contextmanager
from math import cos, floor, sin
from random import Random

from PIL import Image, ImageChops, ImageColor, ImageDraw

type Point = tuple[int, int]
type RGBA = tuple[int, int, int, int]

_BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))


def _box(a: Point, b: Point) -> tuple[int, int, int, int]:
    _check(a)
    _check(b)
    return min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])


def _bounds(center: Point, radius: Point) -> tuple[int, int, int, int]:
    _check(center)
    _check(radius)
    x, y = center
    rx, ry = radius
    if min(radius) < 0:
        raise ValueError("Radii must be nonnegative")
    return x - rx, y - ry, x + rx, y + ry


def _width(width: int) -> None:
    if type(width) is not int or width < 1:
        raise ValueError("Stroke width must be a positive integer")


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

    def __init__(self, width: int, height: int, palette: Mapping[str, str]):
        _check((width, height))
        if min(width, height) < 1:
            raise ValueError("Grid dimensions must be positive")
        self.colors = {k: ImageColor.getcolor(v, "RGBA") for k, v in palette.items()}
        self.image = Image.new("RGBA", (width, height))
        self._draw = ImageDraw.Draw(self.image)

        self._mask: Image.Image | None = None
        self._flips: tuple[Image.Transpose, ...] = ()

    @contextmanager
    def clip(self, mask: Image.Image) -> Iterator["Grid"]:
        """Restrict writes to nonzero mask cells. RGBA masks use alpha."""
        if mask.size != self.image.size:
            raise ValueError("Mask must match the grid size")
        previous = self._mask
        channel = mask.getchannel("A") if "A" in mask.getbands() else mask.convert("L")
        binary = channel.point(lambda v: 255 if v else 0)
        self._mask = binary if previous is None else ImageChops.darker(previous, binary)
        try:
            yield self
        finally:
            self._mask = previous

    @contextmanager
    def mirror(self, axis: str = "x") -> Iterator["Grid"]:
        """Reflect writes across the canvas midpoint in x, y, or both."""
        if axis not in ("x", "y", "both"):
            raise ValueError("Expected x, y or both")
        previous = self._flips
        flips = list(previous)
        for name, flip in (("x", Image.Transpose.FLIP_LEFT_RIGHT),
                           ("y", Image.Transpose.FLIP_TOP_BOTTOM)):
            if axis in (name, "both") and flip not in flips:
                flips.append(flip)
        self._flips = tuple(flips)
        try:
            yield self
        finally:
            self._flips = previous

    def _paint(self, color: RGBA, draw: Callable) -> None:
        if self._mask is None and not self._flips:
            draw(self._draw, color)
            return
        # Track coverage separately so transparent paint can erase pixels.
        coverage = Image.new("L", self.image.size)
        draw(ImageDraw.Draw(coverage), 255)
        for flip in self._flips:
            coverage = ImageChops.lighter(coverage, coverage.transpose(flip))
        if self._mask is not None:
            coverage = ImageChops.darker(coverage, self._mask)
        self.image.paste(color, (0, 0, *self.image.size), coverage)

    def pixel(self, p: Point, color: str) -> None:
        _check(p)
        self._paint(self.colors[color], lambda d, c: d.point(p, c))

    def span(self, y: int, left: int, right: int, color: str) -> None:
        """Fill an inclusive horizontal run."""
        _check((left, y))
        _check((right, y))
        self._paint(self.colors[color], lambda d, c: d.line((left, y, right, y), c))

    def polygon(self, vertices: Iterable[Point], color: str) -> None:
        points = list(vertices)
        for p in points:
            _check(p)
        self._paint(self.colors[color], lambda d, c: d.polygon(points, c))

    def rect(self, a: Point, b: Point, color: str) -> None:
        box = _box(a, b)
        self._paint(self.colors[color], lambda d, c: d.rectangle(box, c))

    def rounded_rect(self, a: Point, b: Point, radius: int, color: str) -> None:
        box = _box(a, b)
        _check((radius, radius))
        if radius < 0:
            raise ValueError("Radius must be nonnegative")
        self._paint(self.colors[color], lambda d, c: d.rounded_rectangle(box, radius, c))

    def ellipse(self, center: Point, radius: Point, color: str) -> None:
        box = _bounds(center, radius)
        if 0 in radius:
            self.rect(box[:2], box[2:], color)
        else:
            self._paint(self.colors[color], lambda d, c: d.ellipse(box, c))

    def circle(self, center: Point, radius: int, color: str) -> None:
        self.ellipse(center, (radius, radius), color)

    def arc(self, center: Point, radius: Point | int, start: float, end: float,
            color: str, *, width: int = 1) -> None:
        """Draw clockwise from +x in degrees, with width extending inward."""
        _width(width)
        box = _bounds(center, (radius, radius) if isinstance(radius, int) else radius)
        self._paint(self.colors[color], lambda d, c: d.arc(box, start, end, c, width))

    def bezier(self, vertices: Iterable[Point], color: str, *, width: int = 1,
               clean: bool = False) -> None:
        """Sample a quadratic or cubic Bézier with integer de Casteljau steps."""
        points = list(vertices)
        if len(points) not in (3, 4):
            raise ValueError("Expected three or four control points")
        for p in points:
            _check(p)
        # Bound the displacement between samples by one pixel per axis.
        degree = len(points) - 1
        steps = max(1, degree * max(max(abs(x-u), abs(y-v))
                                    for (x, y), (u, v) in zip(points, points[1:])))
        scale = steps ** degree

        def sample(i: int) -> Point:
            row = points
            while len(row) > 1:
                row = [((steps-i)*x + i*u, (steps-i)*y + i*v)
                       for (x, y), (u, v) in zip(row, row[1:])]
            x, y = row[0]
            return (x + scale//2)//scale, (y + scale//2)//scale

        self.stroke((sample(i) for i in range(steps + 1)), color, width=width, clean=clean)

    def stroke(self, vertices: Iterable[Point], color: str, *, clean: bool = False,
               width: int = 1) -> None:
        """Join integer vertices with a square brush. Even widths favor +x and +y."""
        _width(width)
        points: list[Point] = []
        for p in vertices:
            _check(p)
            if points:
                points.extend(line_points(points[-1], p)[1:])
            else:
                points.append(p)
        if clean:
            points = clean_path(points)

        def draw(d, c):
            if width == 1:
                d.point(points, c)
            else:
                lo, hi = (width - 1) // 2, width // 2
                for x, y in points:
                    d.rectangle((x-lo, y-lo, x+hi, y+hi), c)

        if points:
            self._paint(self.colors[color], draw)

    def flood_fill(self, start: Point, color: str) -> None:
        """Replace the four-connected region matching the seed RGBA exactly."""
        _check(start)
        fill = self.colors[color]
        w, h = self.image.size
        pixels = self.image.load()
        x, y = start
        if not (0 <= x < w and 0 <= y < h):
            return
        target = pixels[start]
        region = set()
        todo = [start]
        while todo:
            x, y = p = todo.pop()
            if (not (0 <= x < w and 0 <= y < h) or p in region
                    or (self._mask is not None and not self._mask.getpixel(p))
                    or pixels[p] != target):
                continue
            region.add(p)
            todo.extend(((x-1, y), (x+1, y), (x, y-1), (x, y+1)))
        self._paint(fill, lambda d, c: d.point(list(region), c))

    def _pattern_size(self) -> Point:
        """Generate each reflected pair once, using the left/top as source."""
        w, h = self.image.size
        if Image.Transpose.FLIP_LEFT_RIGHT in self._flips:
            w = (w + 1) // 2
        if Image.Transpose.FLIP_TOP_BOTTOM in self._flips:
            h = (h + 1) // 2
        return w, h

    def scatter(self, color: str, density: float, *, seed: int | None = None) -> None:
        """Independently sample cells in row-major order with a local RNG."""
        if not 0 <= density <= 1:
            raise ValueError("Density must be in [0, 1]")
        rng = Random(seed)
        w, h = self._pattern_size()
        points = [(x, y) for y in range(h) for x in range(w) if rng.random() < density]
        self._paint(self.colors[color], lambda d, c: d.point(points, c))

    def dither(self, first: str, second: str, *, pattern: str = "checker",
               density: float = 0.5) -> None:
        """Tile a checkerboard or ordered 4x4 Bayer pattern across the grid."""
        if not 0 <= density <= 1:
            raise ValueError("Density must be in [0, 1]")
        self._dither(first, second, pattern, lambda x, y: density)

    def _dither(self, first: str, second: str, pattern: str,
                weight: Callable[[int, int], float]) -> None:
        if pattern not in ("checker", "bayer"):
            raise ValueError("Expected checker or bayer")
        w, h = self._pattern_size()
        a, b = self.colors[first], self.colors[second]
        points = []
        for y in range(h):
            for x in range(w):
                threshold = ((x+y) % 2 + 0.5) / 2 if pattern == "checker" else (
                    _BAYER[y % 4][x % 4] + 0.5) / 16
                if weight(x, y) > threshold:
                    points.append((x, y))
        self._paint(a, lambda d, c: d.rectangle((0, 0, w-1, h-1), c))
        self._paint(b, lambda d, c: d.point(points, c))

    def gradient(self, first: str, second: str, direction: str = "down", *,
                 dither: bool = False) -> None:
        """Interpolate RGBA channels or use only the two keys with Bayer dithering."""
        if direction not in ("up", "down", "left", "right"):
            raise ValueError("Expected up, down, left or right")
        w, h = self._pattern_size()
        vertical = direction in ("up", "down")
        last = (h if vertical else w) - 1

        def weight(x, y):
            i = y if vertical else x
            return (last - i if direction in ("up", "left") else i) / max(1, last)

        if dither:
            self._dither(first, second, "bayer", weight)
            return
        a, b = self.colors[first], self.colors[second]
        for i in range(last + 1):
            t = weight(i, i)
            rgba = tuple(floor(u + (v-u)*t + 0.5) for u, v in zip(a, b))
            line = (0, i, w-1, i) if vertical else (i, 0, i, h-1)
            self._paint(rgba, lambda d, c: d.line(line, c))

    def outline(self, color: str, *, diagonals: bool = False,
                only: Iterable[str] | None = None) -> None:
        """Grow into transparent neighbors of all visible cells or selected colors."""
        if isinstance(only, str):
            only = [only]
        selected = None if only is None else {self.colors[k] for k in only}
        pixels = self.image.load()
        w, h = self.image.size
        offsets = [(1, 0), (-1, 0), (0, 1), (0, -1)]
        if diagonals:
            offsets += [(1, 1), (-1, -1), (1, -1), (-1, 1)]
        border = set()
        for y in range(h):
            for x in range(w):
                source = pixels[x, y]
                if not source[3] or (selected is not None and source not in selected):
                    continue
                for dx, dy in offsets:
                    u, v = x + dx, y + dy
                    if 0 <= u < w and 0 <= v < h and not pixels[u, v][3]:
                        border.add((u, v))
        with self.clip(self.image.getchannel("A").point(lambda v: 0 if v else 255)):
            self._paint(self.colors[color], lambda d, c: d.point(list(border), c))
