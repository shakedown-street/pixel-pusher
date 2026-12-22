"""Godot 4 SpriteFrames resource with source canvas margins."""
import json


def sprite_frames(manifest: dict) -> str:
    def quote(value):
        return json.dumps(value, ensure_ascii=False)

    lines = ['[gd_resource type="SpriteFrames" format=3]', '',
             f'[ext_resource type="Texture2D" path={quote(manifest["image"])} id="1"]', '']
    animations = []
    index = 0
    for asset in manifest["assets"]:
        name = asset["id"]
        if any(c in name for c in ':/,'):
            raise ValueError(f"Invalid Godot animation name {name!r}")
        frames = []
        for frame in asset["frames"]:
            index += 1
            region = f"AtlasTexture_{index}"
            x, y, w, h = frame["rect"]
            left, top = asset["offset"]
            width, height = asset["size"]
            lines.extend([f'[sub_resource type="AtlasTexture" id="{region}"]',
                          'atlas = ExtResource("1")',
                          f'region = Rect2({x}, {y}, {w}, {h})',
                          f'margin = Rect2({left}, {top}, {width-w}, {height-h})',
                          'filter_clip = true', ''])
            frames.append(f'{{"duration": {frame["ticks"]}.0, "texture": SubResource("{region}")}}')
        animations.append('{"frames": [' + ', '.join(frames) + '], "loop": true, '
                          f'"name": &{quote(name)}, "speed": {asset["fps"] or 1}}}')
    lines.extend(['[resource]', 'animations = [' + ',\n'.join(animations) + ']',
                  'metadata/pixels = ' + quote(manifest), ''])
    return '\n'.join(lines)
