"""Read generated images and the native Pixels atlas format on demand."""
from dataclasses import dataclass
import json
from pathlib import Path

from PIL import Image

from .sprite import Rect

IMAGES = {".png", ".apng", ".gif", ".webp", ".bmp", ".jpg", ".jpeg"}


@dataclass
class Clip:
    frames: list[Image.Image]
    durations: list[float]
    collisions: tuple[Rect, ...] = ()


@dataclass
class Entry:
    path: Path
    name: str = ""
    asset: dict | None = None

    def load(self) -> Clip:
        frames, durations = [], []
        with Image.open(self.path) as image:
            if self.asset is None:
                # An APNG may have a separate poster outside the animation.
                start = int(image.info.get("default_image", False))
                for index in range(start, getattr(image, "n_frames", 1)):
                    image.seek(index)
                    frames.append(image.convert("RGBA"))
                    durations.append(max(1, image.info.get("duration") or 100))
                return Clip(frames, durations)

            asset = self.asset
            for frame in asset["frames"]:
                x, y, w, h = frame["rect"]
                if min(w, h) <= 0 or min(x, y) < 0 or x+w > image.width or y+h > image.height:
                    raise ValueError("Frame outside atlas")
                width, height = asset["size"]
                if min(width, height) < 1:
                    raise ValueError("Invalid canvas size")
                canvas = Image.new("RGBA", (width, height))
                canvas.paste(image.crop((x, y, x+w, y+h)).convert("RGBA"), tuple(asset["offset"]))
                frames.append(canvas)
                durations.append(max(1, 1000 * frame["ticks"] / (asset["fps"] or 1)))
            if not frames:
                raise ValueError("Empty atlas entry")
            boxes = tuple(tuple(map(int, box)) for box in asset["collisions"])
            if any(len(box) != 4 for box in boxes):
                raise ValueError("Invalid collision rectangle")
            return Clip(frames, durations, boxes)


def snapshot(root: Path) -> dict:
    paths = root.rglob("*") if root.is_dir() else [root]
    result = {}
    for path in paths:
        if path.suffix.lower() in IMAGES | {".json"}:
            try:
                stat = path.stat()
            except FileNotFoundError:
                continue
            result[path] = (stat.st_mtime_ns, stat.st_size, stat.st_ino)
    # A directly opened manifest also depends on its sibling texture.
    if root.suffix.lower() == ".json" and root.is_file():
        result.update(snapshot(root.with_suffix(".png")))
    return result


def catalog(root: Path, files: dict, selected: Entry | None = None) -> list[Entry]:
    entries = []
    for path in sorted(files):
        if path.suffix.lower() in IMAGES:
            entries.append(Entry(path))
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            if path == root or (selected and selected.asset and selected.path == path.with_suffix(".png")):
                raise
            continue
        if not isinstance(data, dict) or data.get("image") != path.with_suffix(".png").name:
            continue
        if not isinstance(data.get("assets"), list):
            continue
        for asset in data["assets"]:
            if isinstance(asset, dict) and isinstance(asset.get("id"), str):
                entries.append(Entry(path.with_suffix(".png"), asset["id"], asset))
    return entries
