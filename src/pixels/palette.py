"""Named RGB ramps and lossless palette operations on Pillow images."""
import json
from collections.abc import Iterator, Mapping
from colorsys import hls_to_rgb, rgb_to_hls
from pathlib import Path
from typing import NamedTuple

from PIL import Image, ImageColor

type RGB = tuple[int, int, int]


def _rgb(color: str) -> RGB:
    r, g, b, a = ImageColor.getcolor(color, "RGBA")
    if a != 255:
        raise ValueError("Palette colors must be opaque")
    return r, g, b


def _tint(color: str, degrees: float, lightness: float = 0) -> str:
    h, l, s = rgb_to_hls(*(v / 255 for v in _rgb(color)))
    l += lightness * (1 - l if lightness > 0 else l)
    rgb = hls_to_rgb((h + degrees / 360) % 1, l, s)
    return "#" + bytes(round(v * 255) for v in rgb).hex()


class Ramp(NamedTuple):
    shadow: str
    base: str
    highlight: str

    @classmethod
    def from_base(cls, base: str) -> "Ramp":
        """Cool the shadows and warm the highlights of earth tones."""
        return cls(_tint(base, -8, -0.35), base, _tint(base, 8, 0.32))


def _parse_ramps(data: dict) -> dict[str, str | Ramp]:
    if not isinstance(data, dict):
        raise ValueError("Expected an object of named ramps")
    ramps = {}
    for name, value in data.items():
        if isinstance(value, str):
            ramps[name] = value
        elif isinstance(value, list) and len(value) == 3 and all(isinstance(c, str) for c in value):
            ramps[name] = Ramp(*value)
        else:
            raise ValueError(f"Expected a base color or three colors for {name!r}")
    return ramps


def _limit(count: int, maximum: int) -> None:
    if type(maximum) is not int or maximum < 1:
        raise ValueError("max_colors must be a positive integer")
    if count > maximum:
        raise ValueError(f"Found {count} colors, limit is {maximum}")


class Palette(Mapping[str, str]):
    """A Grid mapping with base keys and .shadow and .highlight suffixes."""

    def __init__(self, ramps: Mapping[str, str | Ramp], *, max_colors: int = 256,
                 variants: Mapping[str, Mapping[str, str | Ramp]] | None = None):
        if not ramps:
            raise ValueError("Expected at least one ramp")
        self._ramps = {}
        self._colors = {}
        for name, value in ramps.items():
            if not name or "." in name or not name.isprintable():
                raise ValueError(f"Invalid ramp name {name!r}")
            ramp = Ramp.from_base(value) if isinstance(value, str) else value
            self._ramps[name] = ramp
            self._colors[name + ".shadow"] = ramp.shadow
            self._colors[name] = ramp.base
            self._colors[name + ".highlight"] = ramp.highlight
        self._rgb = {key: _rgb(color) for key, color in self.items()}
        _limit(len(set(self._rgb.values())), max_colors)
        self._max_colors = max_colors
        self._variants = {name: dict(changes) for name, changes in (variants or {}).items()}
        for changes in self._variants.values():
            for key in changes:
                if key not in self._ramps:
                    raise KeyError(key)

    def __getitem__(self, key: str) -> str:
        return self._colors[key]

    def __iter__(self) -> Iterator[str]:
        return iter(self._colors)

    def __len__(self) -> int:
        return len(self._colors)

    @classmethod
    def load(cls, path: str | Path) -> "Palette":
        """Read a project JSON file, adding .json to a suffixless path."""
        path = Path(path)
        if not path.suffix:
            path = path.with_suffix(".json")
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or "ramps" not in data:
            raise ValueError("Expected a palette object with ramps")
        variants = data.get("variants", {})
        if not isinstance(variants, dict):
            raise ValueError("Expected an object of named variants")
        return cls(_parse_ramps(data["ramps"]), max_colors=data.get("max_colors", 256),
                   variants={k: _parse_ramps(v) for k, v in variants.items()})

    def ramp(self, name: str) -> Ramp:
        return self._ramps[name]

    def variant(self, changes: str | Mapping[str, str | Ramp]) -> "Palette":
        """Replace selected ramps, keeping the same keys and color budget."""
        if isinstance(changes, str):
            changes = self._variants[changes]
        for key in changes:
            if key not in self._ramps:
                raise KeyError(key)
        return Palette({**self._ramps, **changes}, max_colors=self._max_colors,
                       variants=self._variants)

    def hue_shift(self, degrees: float) -> "Palette":
        return Palette({key: Ramp(*(_tint(c, degrees) for c in ramp))
                        for key, ramp in self._ramps.items()}, max_colors=self._max_colors,
                       variants=self._variants)

    def swap(self, image: Image.Image, target: "Palette") -> Image.Image:
        """Replace exact RGB matches simultaneously, preserving alpha and other colors."""
        replacements = {}
        for key, rgb in self._rgb.items():
            new = target._rgb[key]
            if replacements.setdefault(rgb, new) != new:
                raise ValueError(f"Ambiguous replacement for {rgb}")
        result = image.convert("RGBA")
        result.putdata([(*replacements.get((r, g, b), (r, g, b)), a) if a else (r, g, b, a)
                        for r, g, b, a in result.get_flattened_data()])
        return result

    def save_png(self, image: Image.Image, path: str | Path) -> None:
        """Write stable RGB indices, appending entries for transparency as needed."""
        entries = dict.fromkeys((*rgb, 255) for rgb in self._rgb.values())
        indices = {color: i for i, color in enumerate(entries)}
        _limit(len(indices), 256)
        data = bytearray()
        for pixel in image.convert("RGBA").get_flattened_data():
            if pixel not in indices:
                if pixel[3] and (*pixel[:3], 255) not in indices:
                    raise ValueError(f"Pixel {pixel} is outside the palette")
                _limit(len(indices) + 1, 256)
                indices[pixel] = len(indices)
            data.append(indices[pixel])
        indexed = Image.frombytes("P", image.size, bytes(data))
        indexed.putpalette(bytes(v for color in indices for v in color[:3]))
        if len(indices) > len(entries):
            indexed.info["transparency"] = bytes(color[3] for color in indices)
        indexed.save(path, format="PNG")

    def save_gpl(self, path: str | Path) -> None:
        """Write named GIMP swatches in ramp order."""
        path = Path(path)
        lines = ["GIMP Palette", f"Name: {path.stem}", "Columns: 3", "#"]
        for key, (r, g, b) in self._rgb.items():
            lines.append(f"{r:3} {g:3} {b:3}\t{key}")
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
