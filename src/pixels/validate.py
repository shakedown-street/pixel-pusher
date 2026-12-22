"""Non-destructive pixel art checks. Coordinates are native canvas pixels."""
from collections import Counter
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from itertools import combinations, product
from math import isqrt
from pathlib import Path

from PIL import Image, ImageDraw

from .animation import Animation
from .atlas import Atlas
from .grid import Point, RGBA
from .sheet import pack, preview
from .sprite import Piece, Rect, Sprite, _image
from .texture import Texture

type PackedAtlas = tuple[Image.Image, Mapping[str, Rect]]


@dataclass(frozen=True)
class Issue:
    code: str
    message: str
    frame: int | None = None
    point: Point | None = None


def _visible(color: RGBA) -> RGBA:
    return color if color[3] else (0, 0, 0, 0)


def _palette(images: list[Image.Image], limit: int, tolerance: int) -> Iterator[Issue]:
    counts = Counter()
    first = {}
    for i, image in enumerate(images):
        for n, color in enumerate(image.get_flattened_data()):
            if color[3]:
                counts[color] += 1
                first.setdefault(color, (i, n))
    if len(counts) > limit:
        yield Issue("palette_size", f"{len(counts)} visible colors exceed limit {limit}")
    if not tolerance:
        return

    # Index common colors first. Search only adjacent RGB cubes.
    buckets = {}
    side = tolerance + 1
    for color, _ in counts.most_common():
        cube = tuple(channel // side for channel in color[:3])
        for key in product(*(range(v-1, v+2) for v in cube)):
            match = next((other for other in buckets.get(key, ())
                          if all(abs(a - b) <= tolerance for a, b in zip(color, other))), None)
            if match:
                i, n = first[color]
                width = images[i].width
                yield Issue("color_variation", f"{color} is close to {match}", i,
                            (n % width, n // width))
                break
        buckets.setdefault(cube, []).append(color)


class ValidationReport:
    """Each check replaces its own findings and returns the current group."""

    def __init__(self, images: list[Image.Image], anchors: list[dict[str, Point]],
                 entries: Mapping[str, Rect] | None):
        if not images or min(images[0].size) < 1:
            raise ValueError("Provide at least one nonempty canvas")
        if any(image.size != images[0].size for image in images):
            raise ValueError("Frames must have the same size")
        self._images = images
        self._anchors = anchors
        self._entries = entries
        self._groups: dict[str, tuple[Issue, ...]] = {}

    @property
    def issues(self) -> tuple[Issue, ...]:
        return tuple(issue for group in self._groups.values() for issue in group)

    def check_palette(self, max_colors: int = 24, *, tolerance: int = 2) -> tuple[Issue, ...]:
        """Count visible RGBA colors across poses and flag near duplicates."""
        if type(max_colors) is not int or max_colors < 1:
            raise ValueError("max_colors must be a positive integer")
        if type(tolerance) is not int or not 0 <= tolerance <= 255:
            raise ValueError("tolerance must be an integer from 0 to 255")
        self._groups["palette"] = tuple(_palette(self._images, max_colors, tolerance))
        return self._groups["palette"]

    def check_outlines(self, *, gaps: bool = True) -> tuple[Issue, ...]:
        """Find detached pixels and optionally gaps between matching strokes."""
        issues = []
        for i, image in enumerate(self._images):
            pixels = image.load()
            w, h = image.size
            for y in range(h):
                for x in range(w):
                    if pixels[x, y][3]:
                        if not any(pixels[u, v][3]
                                   for v in range(max(0, y-1), min(h, y+2))
                                   for u in range(max(0, x-1), min(w, x+2))
                                   if (u, v) != (x, y)):
                            issues.append(Issue("isolated_pixel", "No visible neighbor", i, (x, y)))
                        continue
                    if not gaps:
                        continue
                    for dx, dy in ((1, 0), (0, 1)):
                        if dx <= x < w-dx and dy <= y < h-dy:
                            left, right = pixels[x-dx, y-dy], pixels[x+dx, y+dy]
                            if left[3] and left == right:
                                issues.append(Issue("broken_outline", "One-pixel gap", i, (x, y)))
                                break
        self._groups["outlines"] = tuple(issues)
        return self._groups["outlines"]

    def check_boundaries(self) -> tuple[Issue, ...]:
        """Locate visible pixels on the outermost rows and columns."""
        issues = []
        for i, image in enumerate(self._images):
            w, h = image.size
            pixels = image.load()
            for y in range(h):
                columns = range(w) if y in (0, h-1) else sorted({0, w-1})
                for x in columns:
                    if pixels[x, y][3]:
                        issues.append(Issue("boundary", "Visible edge pixel", i, (x, y)))
        self._groups["boundaries"] = tuple(issues)
        return self._groups["boundaries"]

    def check_seams(self) -> tuple[Issue, ...]:
        """Test exact opposite-edge agreement for a repeating tile."""
        issues = []
        for i, image in enumerate(self._images):
            w, h = image.size
            pixels = image.load()
            for y in range(h):
                if _visible(pixels[0, y]) != _visible(pixels[w-1, y]):
                    issues.append(Issue("tile_seam", "Left/right mismatch", i, (0, y)))
            for x in range(w):
                if _visible(pixels[x, 0]) != _visible(pixels[x, h-1]):
                    issues.append(Issue("tile_seam", "Top/bottom mismatch", i, (x, 0)))
        self._groups["seams"] = tuple(issues)
        return self._groups["seams"]

    def check_alignment(self, *, tolerance: int = 0, loop: bool = False,
                        jitter: bool = True) -> tuple[Issue, ...]:
        """Check anchors and optionally flag one-pose silhouette reversals."""
        if type(tolerance) is not int or tolerance < 0:
            raise ValueError("tolerance must be a nonnegative integer")
        issues = []
        w, h = self._images[0].size
        reference = self._anchors[0]
        for i, anchors in enumerate(self._anchors):
            for name in sorted(reference.keys() | anchors.keys()):
                point = anchors.get(name)
                if point != reference.get(name):
                    issues.append(Issue("anchor_mismatch",
                                        f"{name}: expected {reference.get(name)}, got {point}",
                                        i, point or reference[name]))
                if point and not (0 <= point[0] < w and 0 <= point[1] < h):
                    issues.append(Issue("anchor_bounds", f"{name} outside canvas", i, point))

        if jitter and len(self._images) >= 3:
            issues.extend(self._jitter(tolerance, loop))
        self._groups["alignment"] = tuple(issues)
        return self._groups["alignment"]

    def _jitter(self, tolerance: int, loop: bool) -> Iterator[Issue]:
        boxes = [image.getbbox(alpha_only=True) for image in self._images]
        n = len(boxes)
        for i in range(n) if loop else range(1, n-1):
            a, b, c = boxes[i-1], boxes[i], boxes[(i+1) % n]
            if not (a and b and c):
                continue
            # Doubled centers retain half-pixel changes without rounding.
            for axis in (0, 1):
                before, here, after = (box[axis] + box[axis+2] for box in (a, b, c))
                if max(before, after) + 2*tolerance < here or min(before, after) - 2*tolerance > here:
                    yield Issue("jitter", "Silhouette center reverses direction", i, b[:2])
                    break

    def check_overlaps(self) -> tuple[Issue, ...]:
        """Check content rectangles, allowing shared edges."""
        if self._entries is None:
            raise ValueError("Provide an Atlas or the result of Atlas.pack()")
        issues = []
        for (name, (x, y, w, h)), (other, (a, b, u, v)) in combinations(self._entries.items(), 2):
            left, top = max(x, a), max(y, b)
            if left < min(x+w, a+u) and top < min(y+h, b+v):
                issues.append(Issue("atlas_overlap", f"{name} overlaps {other}", 0, (left, top)))
        self._groups["overlaps"] = tuple(issues)
        return self._groups["overlaps"]

    def check_regression(self, baseline: str | Path | Image.Image) -> tuple[Issue, ...]:
        """Compare one canvas with a reference image, ignoring invisible RGB."""
        if len(self._images) != 1:
            raise ValueError("Compare one canvas at a time")
        if isinstance(baseline, Image.Image):
            expected = baseline.convert("RGBA")
        else:
            with Image.open(baseline) as reference:
                expected = reference.convert("RGBA")
        actual = self._images[0]
        issues = []
        if actual.size != expected.size:
            issues.append(Issue("size_changed", f"Expected {expected.size}, got {actual.size}"))
        else:
            for n, (old, new) in enumerate(zip(expected.get_flattened_data(),
                                               actual.get_flattened_data())):
                if _visible(old) != _visible(new):
                    point = n % actual.width, n // actual.width
                    issues.append(Issue("pixel_changed", f"Expected {old}, got {new}", 0, point))
        self._groups["regression"] = tuple(issues)
        return self._groups["regression"]

    def export_preview(self, path: str | Path | None = None, *, scale: int = 4) -> Image.Image:
        """Return a marked contact sheet, optionally saving it to disk."""
        columns = isqrt(len(self._images)-1) + 1
        sheet = preview(pack(self._images, columns), scale)
        draw = ImageDraw.Draw(sheet)
        w, h = self._images[0].size
        for issue in self.issues:
            if issue.frame is None or issue.point is None:
                continue
            x, y = issue.point
            if 0 <= x < w and 0 <= y < h:
                x = (issue.frame % columns * w + x) * scale
                y = (issue.frame // columns * h + y) * scale
                draw.rectangle((x, y, x+scale-1, y+scale-1), outline="#ff00ff")
        if path is not None:
            path = Path(path)
            path.parent.mkdir(parents=True, exist_ok=True)
            sheet.save(path)
        return sheet


def validate(source: Piece | Sequence[Piece] | Animation | Atlas | PackedAtlas, *,
             tile: bool | None = None) -> ValidationReport:
    """Snapshot artwork. Call check_outlines() for gaps or check_alignment() for jitter."""
    if isinstance(source, Atlas):
        source = source.pack()
    if isinstance(source, tuple) and len(source) == 2 and isinstance(source[1], Mapping):
        sheet, entries = source
        report = ValidationReport([sheet.convert("RGBA")], [{}], dict(entries))
        report.check_overlaps()
        return report

    images, anchors = [], []
    if isinstance(source, Animation):
        tick = 0
        for image, hold, _ in source.poses():
            images.append(image)
            anchors.append(source.anchors_at(tick))
            tick += hold
    else:
        for piece in source if isinstance(source, Sequence) else [source]:
            images.append(_image(piece).convert("RGBA"))
            anchors.append(piece.anchors.copy() if isinstance(piece, Sprite) else {})
    report = ValidationReport(images, anchors, None)
    report.check_palette()
    report.check_alignment(jitter=False)
    if tile is None:
        tile = isinstance(source, Texture)
    if tile:
        report.check_seams()
    else:
        report.check_outlines(gaps=False)
        report.check_boundaries()
    return report
