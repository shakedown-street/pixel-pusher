"""Writers sharing the same packed texture and frame identities."""
from collections.abc import Iterable
import json
from pathlib import Path

from PIL import Image

from ..atlas import Asset
from ..sprite import Rect
from .godot import sprite_frames
from .tiled import tileset
from .unity import unity_manifest


def _manifest(image, size, rects, assets):
    entries = []
    for asset in assets:
        frames = [dict(id=f.id, rect=rects[f.id], ticks=f.ticks, events=f.events)
                  for f in asset.frames]
        entries.append(dict(id=asset.id, size=asset.size, offset=asset.offset,
                            pivot=asset.pivot, anchors=asset.anchors,
                            collisions=asset.collisions, fps=asset.fps, frames=frames))
    return dict(image=image, size=size, assets=entries)


def write(stem: Path, formats: Iterable[str], sheet: Image.Image,
          rects: dict[str, Rect], assets: list[Asset]) -> tuple[Path, ...]:
    formats = [formats] if isinstance(formats, str) else list(dict.fromkeys(formats))
    if not formats or set(formats) - {"json", "tiled", "godot", "unity"}:
        raise ValueError("Choose one or more of json, tiled, godot, unity")
    png = Path(f"{stem}.png")
    files = {}
    manifest = _manifest(png.name, sheet.size, rects, assets)
    for fmt in formats:
        match fmt:
            case "json":
                target, data = Path(f"{stem}.json"), manifest
            case "godot":
                files[Path(f"{stem}.tres")] = sprite_frames(manifest)
                continue
            case "tiled":
                target = Path(f"{stem}.tsj")
                data = tileset(target, manifest)
            case "unity":
                target = Path(f"{stem}.unity.json")
                data = unity_manifest(manifest)
        files[target] = json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    png.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(png)
    for target, content in files.items():
        target.write_text(content, encoding="utf-8")
    return png, *files
