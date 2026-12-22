"""Tiled image collection using sub-rectangles of one PNG."""
import json
from pathlib import Path


def _ids(path: Path) -> dict[str, int]:
    if not path.exists():
        return {}
    old = json.loads(path.read_text(encoding="utf-8"))
    return {prop["value"]: tile["id"] for tile in old["tiles"]
            for prop in tile.get("properties", []) if prop["name"] == "frame_id"}


def tileset(path: Path, manifest: dict) -> dict:
    ids = _ids(path)
    next_id = max(ids.values(), default=-1) + 1
    tiles = []
    for asset in manifest["assets"]:
        frames = asset["frames"]
        for frame in frames:
            if frame["id"] not in ids:
                ids[frame["id"]] = next_id
                next_id += 1
        ox, oy = asset["offset"]
        px, py = asset["pivot"]
        for i, frame in enumerate(frames):
            x, y, w, h = frame["rect"]
            tile = dict(id=ids[frame["id"]], image=manifest["image"],
                        imagewidth=manifest["size"][0], imageheight=manifest["size"][1],
                        x=x, y=y, width=w, height=h, properties=[
                            dict(name="frame_id", type="string", value=frame["id"]),
                            dict(name="asset", type="string", value=asset["id"]),
                            dict(name="pivot_x", type="int", value=px - ox),
                            dict(name="pivot_y", type="int", value=py - oy),
                            dict(name="events", type="string", value=json.dumps(frame["events"])),
                        ])
            if asset["collisions"]:
                objects = [dict(id=j, x=a - ox, y=b - oy, width=u, height=v, visible=True)
                           for j, (a, b, u, v) in enumerate(asset["collisions"], 1)]
                tile["objectgroup"] = dict(type="objectgroup", objects=objects)
            if i == 0 and asset["fps"]:
                tick = previous = 0
                tile["animation"] = []
                for pose in frames:
                    tick += pose["ticks"]
                    end = round(tick * 1000 / asset["fps"])
                    if end <= previous:
                        raise ValueError("Tiled requires at least one millisecond per pose")
                    tile["animation"].append(dict(tileid=ids[pose["id"]], duration=end - previous))
                    previous = end
            tiles.append(tile)
    return dict(type="tileset", version="1.10", name=path.stem, columns=0,
                tilewidth=max(t["width"] for t in tiles), tileheight=max(t["height"] for t in tiles),
                tilecount=len(tiles), tiles=sorted(tiles, key=lambda t: t["id"]))
