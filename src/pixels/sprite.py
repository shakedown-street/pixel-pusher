"""Layered pixel sprites with integer placement and named attachment points."""
from __future__ import annotations

from collections.abc import Sequence
from random import Random
from typing import Self

from PIL import Image, ImageChops

from .grid import Grid, Point, _check
from .palette import Palette
from .texture import Texture

type Piece = Image.Image | Grid | Sprite | Texture
type Rect = tuple[int, int, int, int]


def _image(piece: Piece) -> Image.Image:
    if isinstance(piece, Image.Image):
        return piece
    if isinstance(piece, Grid):
        return piece.image
    return piece.render()


def _coverage(mask: Piece, size: Point) -> Image.Image:
    image = _image(mask)
    if image.size != size:
        raise ValueError("Mask must match the sprite size")
    return image.getchannel("A") if "A" in image.getbands() else image.convert("L")


class Sprite:
    """A fixed canvas with layers drawn by increasing z, then creation order."""

    def __init__(self, width: int, height: int):
        _check((width, height))
        if min(width, height) < 1:
            raise ValueError("Sprite dimensions must be positive")
        self.size = width, height
        self.anchors: dict[str, Point] = {}
        self.collisions: list[Rect] = []
        self._layers: dict[str, Layer] = {}

    def layer(self, name: str, *, z: int | None = None) -> Layer:
        """Get or create a layer. Supplying z also reorders an existing layer."""
        if name not in self._layers:
            self._layers[name] = Layer(self)
        layer = self._layers[name]
        if z is not None:
            layer.z = z
        return layer

    def anchor(self, name: str, point: Point) -> Self:
        _check(point)
        self.anchors[name] = point
        return self

    def collision(self, rect: Rect) -> Self:
        """Add a local (left, top, width, height) hitbox."""
        x, y, w, h = rect
        _check((x, y))
        _check((w, h))
        if min(w, h) < 1:
            raise ValueError("Collision dimensions must be positive")
        self.collisions.append(rect)
        return self

    def render(self) -> Image.Image:
        result = Image.new("RGBA", self.size)
        for layer in sorted(self._layers.values(), key=lambda layer: layer.z):
            if layer.visible:
                result.alpha_composite(layer.render())
        return result


class Layer:
    """Paste snapshots into a local canvas. Apply mask and opacity at render time."""

    def __init__(self, sprite: Sprite):
        self._sprite = sprite
        self._canvas = Image.new("RGBA", sprite.size)
        self._mask: Image.Image | None = None
        self._opacity = 1.0
        self.z = 0
        self.visible = True

    def paste(self, piece: Piece, at: Point | str = (0, 0), *,
              pivot: Point | str | None = None, flip_x: bool = False,
              flip_y: bool = False, rotate: int = 0, scale: int = 1) -> Self:
        """Place the transformed top left or a specified source pixel at a destination."""
        if isinstance(at, str):
            at = self._sprite.anchors[at]
        _check(at)
        if isinstance(pivot, str):
            if not isinstance(piece, Sprite):
                raise TypeError("Named pivots require a Sprite")
            pivot = piece.anchors[pivot]
        if pivot is not None:
            _check(pivot)
        if type(scale) is not int or scale < 1:
            raise ValueError("Scale must be a positive integer")
        if type(rotate) is not int or rotate % 90:
            raise ValueError("Rotation must be a multiple of 90 degrees")

        image = _image(piece).convert("RGBA")
        x, y = pivot or (0, 0)
        if flip_x:
            x = image.width - 1 - x
            image = image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        if flip_y:
            y = image.height - 1 - y
            image = image.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        for _ in range((rotate // 90) % 4):
            x, y = image.height - 1 - y, x
            image = image.transpose(Image.Transpose.ROTATE_270)
        if scale != 1:
            image = image.resize((image.width * scale, image.height * scale),
                                 Image.Resampling.NEAREST)
        if pivot is not None:
            at = at[0] - x * scale - scale // 2, at[1] - y * scale - scale // 2
        self._canvas.alpha_composite(image, at)
        return self

    def scatter(self, pieces: Piece | Sequence[Piece], count: int, *,
                seed: int | None = None, mask: Piece | None = None) -> Self:
        """Sample distinct centers, optionally confined to nonzero mask pixels."""
        if type(count) is not int or count < 0:
            raise ValueError("Count must be a nonnegative integer")
        choices = list(pieces) if isinstance(pieces, Sequence) else [pieces]
        if not choices:
            raise ValueError("Provide at least one piece")
        width, height = self._canvas.size
        cells: Sequence[int] = range(width * height)
        if mask is not None:
            coverage = _coverage(mask, self._canvas.size)
            cells = [i for i, value in enumerate(coverage.get_flattened_data()) if value]
        rng = Random(seed)
        centers = rng.sample(cells, count)
        images = [_image(piece).convert("RGBA") for piece in choices]
        for index in centers:
            image = rng.choice(images)
            at = index % width - image.width // 2, index // width - image.height // 2
            self._canvas.alpha_composite(image, at)
        return self

    def recolor(self, source: Palette, target: Palette) -> Self:
        """Swap colors in the current layer contents, preserving alpha."""
        self._canvas = source.swap(self._canvas, target)
        return self

    def mask(self, mask: Piece | None) -> Self:
        self._mask = None if mask is None else _coverage(mask, self._canvas.size)
        return self

    def opacity(self, value: float) -> Self:
        if not 0 <= value <= 1:
            raise ValueError("Opacity must be between 0 and 1")
        self._opacity = value
        return self

    def render(self) -> Image.Image:
        result = self._canvas.copy()
        if self._mask is not None or self._opacity != 1:
            alpha = result.getchannel("A")
            if self._mask is not None:
                alpha = ImageChops.multiply(alpha, self._mask)
            result.putalpha(alpha.point(lambda a: round(a * self._opacity)))
        return result
