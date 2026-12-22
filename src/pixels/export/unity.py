"""Unity JsonUtility accepts field arrays but no dictionaries or jagged arrays."""
from copy import deepcopy


def unity_manifest(manifest: dict) -> dict:
    result = deepcopy(manifest)
    for asset in result["assets"]:
        asset["anchors"] = [dict(name=name, point=point)
                            for name, point in sorted(asset["anchors"].items())]
        asset["collisions"] = [dict(rect=rect) for rect in asset["collisions"]]
        px, py = asset["pivot"]
        ox, oy = asset["offset"]
        for frame in asset["frames"]:
            # Sprite.Create measures from the bottom left. Our anchors are pixel centers.
            x, y, w, h = frame["rect"]
            frame["rect"] = (x, result["size"][1] - y - h, w, h)
            frame["pivot"] = ((px - ox + 0.5) / w, 1 - (py - oy + 0.5) / h)
    return result
