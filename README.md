# Pixels

Pixels is a Python library for drawing pixel art, assembling layered sprites,
animating characters and building tile maps. It uses Pillow for rendering and
pygame-ce for the interactive viewer. Requires Python 3.13 or newer.

## Quick start

With [uv](https://docs.astral.sh/uv/) installed, run these commands from the
repository root. The first run prepares the project environment.

```sh
uv run python -m demos.character
uv run python -m demos.world
uv run pixels view out/demos
```

| Demo | Start reading at | Open in the viewer |
| --- | --- | --- |
| [River guard](demos/character.py) | `guard()` attaches equipment to the body. `action()` animates idle, walk, attack and death. | `out/demos/character/guard.json` for eight playable clips or `poses.png` for all poses |
| [Lanternford](demos/world.py) | `village()` places two idle guards facing the bridge. Change `seed` to vary the trees, flowers and ripples. | `out/demos/world/day.apng` and `night.apng` for animated water, smoke and lanterns |

[Lanternfall](projects/lanternfall) turns both demos into a small game. Each seed
grows a different boss, and its anatomy decides how it fights. Run
`uv run python -m projects.lanternfall --seed 23`. Add `--demo` to watch a bot
play, or run `uv run python -m projects.lanternfall.boss` for a gallery.

Only [src/pixels](src/pixels) ships in the wheel. Examples that import
`demos` or load its palette require a repository checkout. Generated files in
`out/` are ignored by Git.

[Viewer](#viewer) · [Sprites](#sprites) · [Drawing](#drawing) ·
[Palettes](#palettes) · [Animation](#animation) · [Maps](#maps) ·
[Validation](#validation) · [Export](#export) · [Development](#development)

## Viewer

`uv run pixels view PATH` accepts a directory, an image or a Pixels atlas JSON.
Open the JSON to see individual clips on their original canvases with timing
and collision boxes. Opening the packed PNG shows the whole sheet. The viewer
checks for changes every half second, so you can leave it open while rendering.

| Control | Action |
| --- | --- |
| Left / Right | Previous / next asset |
| Wheel or + / - | Zoom at the pointer or window center |
| Left or middle drag, F | Pan, fit to window |
| Space, comma / period | Play or pause, step backward / forward |
| G, B | Toggle the grid at 5× or higher, toggle the checkerboard |
| C, T | Toggle collision boxes, toggle a 3×3 tile preview |
| Hover a pixel or swatch | Inspect RGBA and coordinates or pixel count |
| Up / Down | Page through colors by frequency |
| R, Esc | Reload, close |

## Sprites

Draw parts on a `Grid`, then place them on named `Sprite` layers. This example
attaches a badge to a shield and exports a native image and a magnified copy.
Save it as `shield.py` in the repository root and run `uv run python shield.py`.

```python
from pathlib import Path
from pixels import Grid, Sprite, preview

colors = {"rim": "#f6ad3d", "red": "#ba3346", "light": "#fff5b5", "ink": "#261933"}
base = Grid(17, 19, colors)
base.polygon([(2, 3), (8, 1), (14, 3), (13, 12), (8, 17), (3, 12)], "rim")
base.polygon([(4, 4), (8, 3), (12, 4), (11, 11), (8, 14), (5, 11)], "red")
base.outline("ink")

badge = Grid(5, 7, colors)
badge.span(2, 0, 4, "light")
badge.stroke([(2, 0), (2, 6)], "light")

shield = Sprite(17, 19).anchor("center", (8, 8))
shield.layer("metal").paste(base)
shield.layer("crest").paste(badge, "center", pivot=(2, 2))

out = Path("out/examples")
out.mkdir(parents=True, exist_ok=True)
image = shield.render()
image.save(out / "shield.png")
preview(image, scale=12, grid=True).save(out / "shield-grid.png")
```

- **Placement** · `layer.paste(piece, at, pivot=...)` snapshots a Grid, Texture,
  Sprite or Pillow image. The destination can name an anchor on the parent.
  A named pivot requires a Sprite source. Without a pivot, `at` sets the
  transformed top left.
- **Transforms** · Flips come first, then clockwise rotation in multiples of
  90°, then positive integer scaling. The pivot follows the transforms.
  Source anchors and collision boxes stay on the source.
- **Layers** · Higher `z` draws later. Ties follow creation order. Use
  `shield.layer("crest").visible = False` to hide the badge. A layer also
  supports `opacity()`, `recolor(source, target)` and `mask(image)`. A mask
  multiplies alpha by its alpha or grayscale intensity. Clear it with `mask(None)`.
- **Scatter** · `layer.scatter(piece, count, mask=mask, seed=42)` chooses
  distinct centers from nonzero mask pixels. Pieces can overlap or clip.
  Pass a sequence of pieces to vary the artwork.

## Drawing

Work at native resolution. Integer coordinates start at the top left and
increase right and down. Endpoints are inclusive. Drawing clips at the canvas
edge, so leave space for outlines. See [Grid](src/pixels/grid.py) for signatures.

| Task | Methods and conventions |
| --- | --- |
| Fill shapes | `pixel`, `span(y, left, right, color)`, `rect`, `rounded_rect`, `polygon`, `circle`, `ellipse`. A radius of 5 spans 11 pixels. |
| Draw paths | `stroke` joins points. `bezier` takes three or four points. Both use a square brush. `clean=True` removes small L-shaped corners. |
| Draw arcs | `arc` measures degrees clockwise from the right. Width extends inward. |
| Fill and shade | `flood_fill` follows matching RGBA pixels through shared sides. `gradient` interpolates RGBA. Use `dither=True` to retain the two input colors. |
| Add patterns | `dither` supports checkerboard and 4×4 Bayer patterns. `scatter` samples each pixel independently. |
| Finish edges | `outline` grows one pixel into transparency, including holes. Restrict source colors with `only` or include diagonals with `diagonals=True`. |

Use `line_points(a, b)` to inspect a line and `clean_path(points)` to simplify
an ordered path. For articulated parts, `joint(start, length, radians)` measures
clockwise from the right. Use `snap(x, y)` to round a shared vertex once.

### Masks and symmetry

A Grid clip accepts nonzero alpha or brightness on a same-size image. Nested
clips intersect. Mirroring reflects marks before clipping. Use `"x"` for
left and right, `"y"` for top and bottom, or `"both"`.

```python
from pixels import Grid

colors = {"leaf": "#63864b", "grass": "#a6c754", "dark": "#392947"}
mask = Grid(17, 17, colors)
mask.rounded_rect((2, 2), (14, 14), 3, "leaf")
g = Grid(17, 17, colors)
with g.clip(mask.image):
    g.dither("leaf", "grass", pattern="bayer", density=0.25)
    with g.mirror("x"):
        g.stroke([(5, 6), (5, 8)], "dark", width=2)
g.outline("dark", only={"leaf", "grass"}, diagonals=True)
```

## Palettes

A [Palette](src/pixels/palette.py) maps each ramp to three drawing keys.
For wood these are `wood.shadow`, `wood` and `wood.highlight`. Pass a base
color to derive the other shades or supply an explicit `Ramp`.

```python
from pathlib import Path
from pixels import Grid, Palette

palette = Palette.load("demos/medieval.json")
tile = Grid(12, 12, palette)
tile.rect((2, 3), (9, 9), "wood")
tile.span(3, 2, 9, "wood.highlight")
tile.outline("wood.shadow")

winter = palette.variant("winter")
out = Path("out/examples")
out.mkdir(parents=True, exist_ok=True)
winter.save_png(palette.swap(tile.image, winter), out / "winter.png")
winter.save_gpl(out / "winter.gpl")
```

[medieval.json](demos/medieval.json) defines `ramps` in shadow, base, highlight
order and optional named `variants`. Try `palette.variant({"cloth": "#3268bb"})`
or `palette.hue_shift(30)`. The `max_colors` budget counts distinct opaque RGB
colors and defaults to 256.

Swaps preserve alpha and unmatched pixels. Keys sharing a color must agree
on its replacement. Indexed PNGs store the full palette in ramp order.
Transparency entries must also fit within 256 slots. Visible off-palette
pixels raise an error.

## Animation

Build a clip from equal-size poses. This walk fires a footstep event twice
per cycle and saves a sheet, an animated PNG and a GIF.

```python
from demos.character import guard
from pixels import Animation, preview

walk = Animation(fps=8)
for phase in walk.cycle(8):
    walk.add(guard(
        stride=round(phase.sin(6)),
        lift=round(phase.cos(3)),
        bob=-round(abs(phase.cos(2))),
    ))
walk.event(2, "right").event(6, "left")
walk.export("out/examples/walk", columns=4)
preview(walk.onion_skin(1), scale=6).save("out/examples/onion.png")
```

- **Motion** · `phase.index` starts at zero. `phase.t` runs from zero up to
  but excluding one. Sine and cosine take amplitude, `cycles` and an `offset`
  in turns. Round coordinates before drawing.
- **Keyframes** · `Timeline(Keyframe(0, -4, ease_in_out), Keyframe(4, 4))`
  interpolates with the first key's easing. Sample with `.at(i)`. Outside
  the interval, the nearest endpoint holds. See `action()` in
  [character.py](demos/character.py) for the attack and collapse.
- **Timing** · `add(pose, hold=3, event="step")` snapshots one pose for three
  ticks and fires on entry. `len(clip)`, `frame(i)` and `events_at(i)` use ticks.
  `ping_pong()` appends interior poses in reverse. `onion_skin(i, wrap=False)`
  stops at the ends.
- **Output** · Use a suffix to export just `.apng`, `.gif` or `.png`. APNG
  preserves RGBA and millisecond timing. GIF uses 10 ms timing and up to
  255 visible colors. `sheet(columns=4)` returns one cell per tick.

## Maps

Use `Texture` for a tile surface, `Terrain` for neighboring edges and `Scene`
for map layers and objects. Scene positions use tile coordinates. Sprite
anchors and hitboxes use pixels.

```python
from pathlib import Path
from demos.world import tree
from pixels import Scene, Terrain, Texture

grass = Texture(16, 16, seed=42).fill("grass")
grass.clusters("grass_light", density=0.12).clusters("grass_dark", density=0.08)
water = Terrain("water", tile_size=16).transition("sand", 2).transition("foam")
scene = Scene(24, 15, tile_size=16, seed=42)
scene.fill("ground", grass)
scene.paint("river", [(x, y) for x in range(10, 13) for y in range(15)], water, solid=True)
oak = tree()
scene.place(oak, (5, 6))
scene.scatter(oak, region=(1, 3, 22, 12), spacing=3)
blocked = scene.collision_map()  # blocked[y][x]
Path("out/examples").mkdir(parents=True, exist_ok=True)
scene.render(scale=3).save("out/examples/orchard.png")
```

### Textures

[Texture](src/pixels/texture.py) starts transparent. Methods paint in place
and return the texture. Pass a palette as the third constructor argument to
replace the default grass colors. A constructor seed controls the sequence.
A per-method seed leaves that sequence untouched.

| Generator | Effect |
| --- | --- |
| `noise(colors, scale=1)` | Random pixels or larger patches |
| `voronoi(colors, cells=12, border=None)` | Nearest-site regions with optional cracks |
| `cellular(color, density=0.5, steps=3)` | Random mask smoothed by 3×3 majority votes |
| `bricks(colors, mortar, width=8, height=4)` | Staggered courses sized to fit the tile |
| `wood_grain(colors, rings=4, vertical=False)` | Horizontal or vertical bands |
| `clusters(colors, density=0.1, size=4)` | Connected groups of up to `size` pixels |

Generators wrap at tile boundaries. `seamless()` additionally copies the first
row and column to the last. This can double the width of mortar lines.

### Terrain and autotiling

`water.render(rows)` paints only cells named `"water"`. Exposed edges,
including map boundaries, get transition bands from the perimeter inward.
Use `variation(surface, weight=1)` with a color key or tile-sized Pillow image.
Render with a seed to repeat the surface choices. With `heights=`, bands
added by `cliff(color, width)` repeat per level on the higher tile and take
precedence over transitions.

```python
from pixels import Terrain, blob_mask, neighbor_mask, pack

water = Terrain("water").transition("sand", 2).transition("foam")
rows = [["sand", "water", "water"], ["water"] * 3, ["water", "water", "sand"]]
tiles = water.generate_blob_set()
center = tiles[blob_mask(neighbor_mask(rows, 1, 1))]
sheet = pack(list(tiles.values()), columns=8)
```

The 47 tiles use ascending mask order. Bits 0–3 represent north, east,
south and west. Bits 4–7 represent northeast, southeast, southwest and
northwest. `blob_mask` keeps a diagonal only when both adjacent sides connect.
`corners(mask)` returns inside and outside flags. Use `directions=4` on
`neighbor_mask` or `render` to ignore diagonals.

For edge-labeled tiles, [WangTile and wang_tiles](src/pixels/autotile.py)
match equal edge labels. The solver uses relative weights, backtracks on
conflicts and raises `ValueError` for impossible layouts.

### Scene placement

- `paint(name, cells)` adds tiles and `erase(name, cells)` removes them.
  Changing a layer's tile, depth or solidity affects every cell in it.
- Tile layers default to depth 0 and objects to depth 1. Higher depths draw
  later. At equal depth, tiles draw first, then objects sorted by feet or
  bottom edge. Placement order breaks ties.
- A Sprite's `feet` anchor aligns to the cell's bottom center. Otherwise the
  image starts at the cell's top left. Collision rectangles use
  `(left, top, width, height)`. Without them the full image reserves space.
- `occupied((x, y))` checks object footprints, including non-solid objects.
  Only solid objects and layers block movement. Use `overlap=True` to place
  on reserved or blocked cells. Scatter spacing 3 leaves two clear cells
  between footprints, including diagonally.
- `lighting(overlay)` composites a scene-sized RGBA pass before scaling.
  Multiple passes apply in order. See [Lanternford](demos/world.py).

## Validation

`validate(source)` snapshots the artwork. Each check returns a tuple of issues
and replaces its previous findings. Read `report.issues` for all current findings.

```python
from demos.character import action
from pixels import validate

report = validate(action("walk"))
for issue in report.issues:
    print(issue.code, issue.frame, issue.point, issue.message)
report.export_preview("out/examples/walk-check.png")
```

| Input | Default checks |
| --- | --- |
| Sprites, grids and images | Palette size, near duplicates, isolated pixels, visible edge pixels and anchor bounds |
| Animations and equal-size sequences | The same checks across poses, plus anchor changes relative to pose zero. Held poses count once. |
| Textures or `tile=True` | Opposite-edge equality replaces outline and boundary checks |
| Atlas or `atlas.pack()` result | Overlapping content rectangles. Shared edges are allowed. |

The palette limit is 24 visible RGBA colors across all poses. Near duplicates
differ by at most two levels per channel. Adjust with
`report.check_palette(max_colors=32, tolerance=0)` to disable similarity warnings.

Two checks are opt-in because gaps and motion can be intentional.

- `report.check_outlines()` includes single-pixel gaps between matching
  horizontal or vertical neighbors. Pass `gaps=False` to restore the default.
- `report.check_alignment(tolerance=1, loop=True)` checks silhouette center
  reversals with one pixel of tolerance across the loop join. Pass
  `jitter=False` to return to anchor checks alone.

`export_preview()` marks locations in magenta. For a visual regression test,
compare a single canvas with `report.check_regression("expected.png")`.
An empty tuple means a match. Fully transparent RGB differences are ignored.

## Export

Use `pack(frames, columns=4)` for equal-size RGBA images in reading order.
Unused cells stay transparent. Use `preview(sheet, scale=8, grid=True)` for
inspection. Grid guides require a scale of at least 3. Keep the native sheet
for the game and display it with nearest-neighbor sampling.

Use `Atlas` for mixed sizes, pivots, collisions and animation events.

```python
from demos.character import FEET, HITBOX, action
from demos.world import tree
from pixels import Atlas

atlas = Atlas(max_size=2048, padding=2, extrude=1)
atlas.add("oak", tree(), pivot="feet")
atlas.add("walk", action("walk"), pivot=FEET, collisions=[HITBOX])
atlas.export("out/examples/assets", formats=["json", "tiled", "godot", "unity"])
```

- `add` snapshots its input. Asset IDs must be unique and cannot contain
  `#`. Static frame IDs match asset IDs. Animation pose IDs use `walk#0`,
  `walk#1` and so on. Changing a hold preserves the pose IDs.
- `pack()` returns one RGBA page and a mapping from frame IDs to content
  rectangles. Frames never rotate. Packing raises `ValueError` if they do
  not fit. Padding defaults to two pixels per side. `extrude` copies edge
  pixels into that space and defaults to zero.
- Trimming uses the union of visible bounds across poses. Fully transparent
  assets use a 1×1 region. Pass `trim=False` to retain the canvas. To restore
  a frame, paste its crop at `offset` on a transparent canvas of `size`.
- Pivots are pixel centers on the original canvas. A Sprite supplies its
  collision boxes and defaults to its `pivot` anchor or `(0, 0)`. For an
  Animation, pass the pivot and boxes once for the whole clip.

`export` takes a filename stem and returns paths starting with the PNG. Keep
the companion files beside the image and regenerate them together.

| Format | Companion file | How to use it |
| --- | --- | --- |
| `json` (default) | `assets.json` | Read source coordinates, anchors, collisions and ordered frames. Divide pose `ticks` by `fps` for seconds. Events use zero-based ticks within a pose. Static assets have zero fps. |
| `tiled` | `assets.tsj` | Open the [image collection](https://doc.mapeditor.org/en/stable/reference/json-map-format/#tile-definition) in Tiled. The first tile of each sequence plays the animation. Keep the TSJ when rebuilding to preserve numeric tile IDs. |
| `godot` | `assets.tres` | Assign the SpriteFrames resource to a Godot 4 AnimatedSprite2D. [AtlasTexture](https://docs.godotengine.org/en/stable/classes/class_atlastexture.html) margins restore the canvas. Read `sprite_frames.get_meta("pixels")` for pivots, boxes and events. |
| `unity` | `assets.unity.json` | Copy [PixelsAtlas.cs](src/pixels/export/PixelsAtlas.cs) into Assets. Import the PNG at original resolution with point filtering. The loader passes bottom-left rectangles and normalized pivots to [Sprite.Create](https://docs.unity3d.com/6000.0/Documentation/ScriptReference/Sprite.Create.html). |

In Unity, pass the manifest as a TextAsset and the PNG as a Texture2D.
Cache the created sprites for playback.

```csharp
var atlas = PixelsAtlas.Load(manifest);
var oak = System.Array.Find(atlas.assets, asset => asset.id == "oak");
spriteRenderer.sprite = oak.frames[0].CreateSprite(texture, pixelsPerUnit: 16f);
```

## Development

Run the library, demo and project tests from the repository root.

```sh
uv run python -m unittest discover -s tests
```

Review intentional artwork changes before replacing reference PNGs in
[tests/fixtures](tests/fixtures). Tests never update those files.

Independent artwork lives in [projects](projects). To regenerate the raid
bosses and their encounter previews, run both modules.

```sh
uv run python -m projects.raid_boss
uv run python -m projects.eclipse
```
