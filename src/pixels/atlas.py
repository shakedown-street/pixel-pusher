"""Deterministic, unrotated, single-page texture packing."""
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Self

from PIL import Image

from .animation import Animation
from .grid import Point, _check
from .sprite import Piece, Rect, Sprite, _image


@dataclass(frozen=True)
class Frame:
    id: str
    image: Image.Image
    ticks: int
    events: list[dict]


@dataclass(frozen=True)
class Asset:
    id: str
    size: Point
    offset: Point
    pivot: Point
    anchors: dict[str, Point]
    collisions: tuple[Rect, ...]
    fps: float
    frames: list[Frame]


def _split(free: list[Rect], used: Rect) -> list[Rect]:
    """Subtract a placement from every overlapping free rectangle (MaxRects)."""
    x, y, w, h = used
    result = []
    pieces = set()
    for a, b, u, v in free:
        if x >= a + u or y >= b + v or x + w <= a or y + h <= b:
            result.append((a, b, u, v))
            continue
        if a < x:
            pieces.add((a, b, x - a, v))
        if y > b:
            pieces.add((a, b, u, y - b))
        if x + w < a + u:
            pieces.add((x + w, b, a + u - x - w, v))
        if y + h < b + v:
            pieces.add((a, y + h, u, b + v - y - h))
    # Unchanged rectangles were already maximal. Only new pieces can be
    # contained, so check those in descending order of area.
    for a, b, u, v in sorted(pieces, key=lambda r: -r[2] * r[3]):
        if not any(i <= a and j <= b and i + s >= a + u and j + t >= b + v
                   for i, j, s, t in result):
            result.append((a, b, u, v))
    return result


def _paste(sheet: Image.Image, image: Image.Image, x: int, y: int, border: int) -> None:
    sheet.paste(image, (x, y))
    if not border:
        return
    # Extend outer rows and columns independently, including all four corners.
    w, h = image.size
    columns = [(0, 1, -border, border), (0, w, 0, w), (w - 1, w, w, border)]
    rows = [(0, 1, -border, border), (0, h, 0, h), (h - 1, h, h, border)]
    for left, right, dx, width in columns:
        for top, bottom, dy, height in rows:
            if dx or dy:
                edge = image.crop((left, top, right, bottom))
                edge = edge.resize((width, height), Image.Resampling.NEAREST)
                sheet.paste(edge, (x + dx, y + dy))


class Atlas:
    """Capture named assets. Padding surrounds each frame and includes extrusion."""

    def __init__(self, max_size: int = 2048, padding: int = 2, *,
                 trim: bool = True, extrude: int = 0):
        if any(type(n) is not int for n in (max_size, padding, extrude)) or max_size < 1:
            raise ValueError("Use integer dimensions and a positive max_size")
        if not 0 <= extrude <= padding:
            raise ValueError("Require 0 <= extrude <= padding")
        self.max_size, self.padding = max_size, padding
        self.trim, self.extrude = trim, extrude
        self._assets: dict[str, Asset] = {}

    def add(self, name: str, source: Piece | Animation, *, pivot: Point | str | None = None,
            collisions: Iterable[Rect] | None = None) -> Self:
        """Snapshot an asset. Coordinates are in original, top-left canvas pixels."""
        if not isinstance(name, str) or not name.strip() or "#" in name or name in self._assets:
            raise ValueError("Use a unique nonempty name without '#'")
        anchors = source.anchors.copy() if isinstance(source, Sprite) else {}
        if isinstance(pivot, str):
            pivot = anchors[pivot]
        if pivot is None:
            pivot = anchors.get("pivot", (0, 0))
        _check(pivot)
        if collisions is None:
            collisions = source.collisions if isinstance(source, Sprite) else ()
        boxes = tuple(tuple(rect) for rect in collisions)
        for x, y, w, h in boxes:
            _check((x, y))
            _check((w, h))
            if min(w, h) < 1:
                raise ValueError("Collision dimensions must be positive")

        if isinstance(source, Animation):
            if not source:
                raise ValueError("Cannot pack an empty animation")
            fps = source.fps
            poses = list(source.poses())
        else:
            fps = 0
            poses = [(_image(source).convert("RGBA"), 1, [])]
        size = poses[0][0].size
        if min(size) < 1:
            raise ValueError("Images must have positive dimensions")
        crop = (0, 0, *size)
        if self.trim:
            bounds = [box for image, _, _ in poses if (box := image.getbbox(alpha_only=True))]
            if bounds:
                left, top, right, bottom = zip(*bounds)
                crop = min(left), min(top), max(right), max(bottom)
            else:
                crop = (0, 0, 1, 1)
        frames = [Frame(f"{name}#{i}" if fps else name, image.crop(crop), ticks, events)
                  for i, (image, ticks, events) in enumerate(poses)]
        self._assets[name] = Asset(name, size, crop[:2], pivot, anchors, boxes, fps, frames)
        return self

    def pack(self) -> tuple[Image.Image, dict[str, Rect]]:
        """Return the texture and content rectangles keyed by stable frame ID."""
        if not self._assets:
            raise ValueError("Add assets before packing")
        frames = [f for a in self._assets.values() for f in a.frames]
        frames.sort(key=lambda f: (-max(f.image.size), -min(f.image.size), f.id))
        free = [(0, 0, self.max_size, self.max_size)]
        rects = {}
        width = height = 0
        p = self.padding
        for frame in frames:
            w, h = frame.image.width + 2 * p, frame.image.height + 2 * p
            choices = [(max(width, x + w) * max(height, y + h), y, x)
                       for x, y, u, v in free if u >= w and v >= h]
            if not choices:
                raise ValueError(f"Cannot fit {frame.id!r} in atlas of max_size {self.max_size}")
            _, y, x = min(choices)
            free = _split(free, (x, y, w, h))
            width, height = max(width, x + w), max(height, y + h)
            rects[frame.id] = (x + p, y + p, *frame.image.size)
        sheet = Image.new("RGBA", (width, height))
        for frame in frames:
            x, y, _, _ = rects[frame.id]
            _paste(sheet, frame.image, x, y, self.extrude)
        return sheet, rects

    def export(self, path: str | Path, formats: Iterable[str] = ("json",)) -> tuple[Path, ...]:
        """Write a PNG and selected companion files using path as a filename stem."""
        from .export import write

        sheet, rects = self.pack()
        assets = [self._assets[key] for key in sorted(self._assets)]
        return write(Path(path), formats, sheet, rects, assets)
