# Pixels

The Python 3.13 and Pillow library lives in [src/pixels](src/pixels).
It provides drawing, palette, sprite composition, sheet and preview tools. The standalone
scripts and their artwork data live in [projects](projects). Only the library
ships in the wheel.

From the repository root, run `uv run python -m unittest discover -s tests`
for the library and `uv run python -m unittest projects.test_projects` for
the example projects.

## Interactive asset viewer

Run `uv run pixels view out/brambleford` to browse a generated folder and
its subfolders. You can also open an image or a Pixels atlas JSON directly.
To try it with the included animation demo, run these commands.

```sh
uv run python projects/animation_demo.py
uv run pixels view out/animation
```

| Control | Action |
| --- | --- |
| Left / Right | Previous / next asset |
| Wheel or + / - | Zoom around the pointer or window center |
| Left or middle drag, F | Pan, fit to window |
| G, B | Toggle pixel grid (5× and above), transparency checkerboard |
| Space, comma / period | Play or pause, step backward / forward |
| Hover a pixel or swatch | Read RGBA hex and coordinates or pixel count |
| Up / Down | Page through the current frame’s colors, most common first |
| C | Toggle pink collision rectangles from the atlas |
| T | Toggle a 3×3 repeat to check tile seams |
| R, Esc | Reload, close |

GIFs and animated PNGs play with their embedded timing. Export your
atlas with the default JSON format to inspect individual assets with
their original canvas, frame holds and collision boxes. The packed PNG
also appears as a separate sheet. A standalone static sheet has no frame
timing or collision data.

The viewer checks for file changes every half second. Leave it open and
rerun your generator to refresh the art while keeping your zoom and pan.

## Sprite demo

Run `uv run python projects/sprite_demo.py` and open
`out/sprites/comparison.png`. Read the eight panels from left to right.
The [demo](projects/sprite_demo.py) builds an apple tree from a translucent
shadow, trunk, masked leaf highlights and six seeded apple placements.
The same bird sits behind and then in front of the canopy as its layer
changes draw order.

The bottom row shows the autumn palette swap, a doubled bird with a
repositioned perch, and rotated falling leaves. Cyan crosses mark the
feet and perch anchors. Pink marks the collision rectangle. The matching
`out/sprites/sheet.png` contains all eight 48×64 frames in four columns,
including the final debug overlay.

## Palette demo

Run `uv run python projects/palette_demo.py` and open
`out/palettes/comparison.png`. The [demo](projects/palette_demo.py) draws a
48×48 watchtower once and swaps its colors four ways. Winter and Night
come from [medieval.json](projects/palettes/medieval.json). Azure changes
only the cloth on the roof and flag. Hue +90 rotates every ramp by 90°.

Each column shows all seven ramps in shadow, base, highlight order.
The same folder contains five indexed PNG sprites and matching GIMP
palettes. The project tests compare each exported sprite with a fresh
render drawn directly in its target colors.

## Jellyfish demo

Run `uv run python projects/jellyfish.py` to render the animation.
Edit [jellyfish.py](projects/jellyfish.py) and rerun the command. Each run replaces
four generated files in the ignored `out/` directory.

| File        | Contents                                                                       |
| ----------- | ------------------------------------------------------------------------------ |
| jelly.png   | Transparent 128×64 sheet, four columns by two rows of 32×32 frames, no padding |
| preview.png | Sheet at 8× for checking silhouettes and motion                                |
| grid.png    | First frame at 16× with pixel guides                                           |
| loop.png    | Animated PNG at 10×, eight frames per second                                   |

## Landscape demo

Run `uv run python projects/landscape.py` to render a 128×80 lakeside sunset
to `out/landscape.png` and an 8× view to `out/landscape-preview.png`.
The jellyfish files stay unchanged.

In [landscape.py](projects/landscape.py), the sky uses a gradient and
the lake starts with a flood fill. A clipping mask confines Bayer dithering
and seeded scatter to the sun’s reflection. Look for the Bézier smoke,
arc-shaped birds, and selective outline around the cabin.

## Using the library

Save this as `spark.py` in the project root and run `uv run python spark.py`.

```python
from pixels import Grid, pack, preview

frames = []
for radius in (1, 2, 4, 2):
    g = Grid(13, 13, {"gold": "#ffbd58", "white": "#fffbd9", "ink": "#422347"})
    g.span(6, 6 - radius, 6 + radius, "gold")
    g.stroke([(6, 6 - radius), (6, 6 + radius)], "gold")
    g.pixel((6, 6), "white")
    g.outline("ink")
    frames.append(g.image)

sheet = pack(frames, columns=4)
sheet.save("spark.png")
preview(sheet, 12, grid=True).save("spark-grid.png")
```

## Procedural textures

```python
from pixels import Texture

grass = Texture(16, 16)
grass.fill("grass")
grass.clusters("grass_light", density=0.12)
grass.clusters("grass_dark", density=0.08)
grass.seamless()
grass.image.save("grass.png")
```

Pass a mapping or a `Palette` as the third argument to replace the three
default grass colors. A texture starts transparent. Each method paints in
place and returns the texture, which you can paste directly into a sprite
layer. Use `seed=` on the constructor (default 0) for a reproducible sequence
or on an individual generator to leave the sequence untouched.

| Method | Effect |
|---|---|
| `noise(colors, scale=1)` | Random pixels at scale 1, broader patches at larger scales |
| `voronoi(colors, cells=12, border=None)` | Nearest-site regions with optional cracks |
| `cellular(color, density=0.5, steps=3)` | Overlay a random mask smoothed by repeated 3×3 majority votes |
| `bricks(colors, mortar, width=8, height=4)` | Staggered bricks sized to fit whole courses, including mortar |
| `wood_grain(colors, rings=4, vertical=False)` | Wavy bands running horizontally or vertically |
| `clusters(colors, density=0.1, size=4)` | Paint a fraction of the tile in connected groups of up to `size` pixels |

Use one palette key or a sequence of keys for `colors`. Noise and wood grain
use the sequence in order. Generators wrap across tile boundaries. Call
`seamless()` only if you also want identical edge pixels. It copies the first
column and row onto the last, which can double the width of mortar lines.

Run `uv run python projects/texture_demo.py` to generate a six-tile
`out/textures/sheet.png` and inspect each tile repeated 3×3 in
`out/textures/comparison.png`.

## Sprite composition

Build a sprite from grids, Pillow images or other sprites. Each paste takes
a snapshot. `render()` returns a fresh RGBA image for `pack` or `preview`.

```python
from pixels import Grid, Sprite, preview

colors = {"shade": "#232435", "bark": "#854c32", "leaf": "#448549",
          "apple": "#ec4035", "shine": "#ffe398"}
shadow = Grid(48, 64, colors)
shadow.ellipse((24, 60), (15, 3), "shade")
trunk = Grid(48, 64, colors)
trunk.rect((20, 28), (27, 60), "bark")
canopy = Grid(48, 64, colors)
canopy.circle((24, 23), 21, "leaf")
apple = Grid(5, 5, colors)
apple.circle((2, 2), 2, "apple")
apple.pixel((1, 1), "shine")

tree = Sprite(48, 64)
tree.layer("shadow").paste(shadow).opacity(0.4)
tree.layer("trunk").paste(trunk)
tree.layer("foliage").paste(canopy)
tree.layer("fruit").scatter(apple, count=6, mask=canopy, seed=164)
tree.anchor("feet", (24, 60))
tree.collision((18, 52, 12, 10))
preview(tree.render(), 6).save("tree.png")
```

Layers draw in creation order at equal `z` (default 0). Higher values draw
later. Use `tree.layer("fruit", z=2)` to reorder an existing layer or set
its `visible` attribute to hide or show it. Call `layer.recolor(source, target)`
with two palettes to recolor existing pixels. A sprite-sized `layer.mask(image)`
multiplies layer alpha by mask alpha or grayscale intensity before opacity.
Clear it with `layer.mask(None)`.

Scatter accepts one piece or a sequence of variants. It samples distinct
centers from nonzero mask pixels or the whole canvas. Pieces can overlap
and clip at the edges. A seed makes placement repeatable.

Use `scene.layer("trees").paste(tree, (80, 90), pivot="feet")` to plant
the tree at a point. The destination can also be a named scene anchor.
Paste applies `flip_x` and `flip_y`, then clockwise `rotate` in multiples
of 90 degrees, then positive integer `scale`. A pivot follows these transforms
and aligns the center pixel of its scaled block (ties go right and down).
Without a pivot, the destination positions the transformed top left.
Local `sprite.anchors` and `sprite.collisions` (left, top, width, height)
stay with the source sprite when pasted.

## Palettes

Pass a `Palette` directly to `Grid`. Each ramp has three hex colors. For
example, `wood.shadow`, `wood.base` and `wood.highlight` correspond to
the drawing keys `"wood.shadow"`, `"wood"` and `"wood.highlight"`.

```python
from pixels import Grid, Palette, Ramp

palette = Palette.load("projects/palettes/medieval.json")
wood = palette.ramp("wood")
g = Grid(12, 12, palette)
g.rect((2, 3), (9, 9), "wood")
g.span(3, 2, 9, "wood.highlight")
g.outline("wood.shadow")

winter = palette.variant("winter")
winter.save_png(palette.swap(g.image, winter), "winter.png")
winter.save_gpl("winter.gpl")
```

[medieval.json](projects/palettes/medieval.json) belongs to the example
projects. Pass your own file path to `Palette.load`. A path without a suffix
gets `.json` appended. The required `ramps` object maps each name to a base
color or a list in shadow, base, highlight order. Optional `variants` map
names to ramp overrides. The optional `max_colors` sets the color budget.

The medieval palette includes wood, stone, grass, water, steel, gold
and cloth. Try `palette.variant("night")`, rotate every hue in degrees
with `palette.hue_shift(30)`, or recolor just one faction with
`palette.variant({"cloth": "#3268bb"})`. A base color generates a darker
shadow and lighter highlight with small hue shifts. For custom ramps,
use `Palette({"ink": Ramp("#141122", "#302843", "#58476b")}, max_colors=3)`.

The limit counts distinct opaque RGB colors across all ramps and defaults
to 256. Swapping preserves alpha and leaves unmatched pixels alone.
If two keys share a color, they must agree on its replacement.
Indexed PNGs include the full palette in ramp order. Extra alpha entries
must fit within PNG's 256 slots. Visible off-palette pixels raise an error,
so use `dither=True` for gradients you plan to export.

## Keeping the grid clean

- Draw at the final frame size. The top left is (0, 0), with y increasing
  downward. Coordinates and span endpoints are inclusive. Drawing clips at
  the edges, so leave a pixel of space for outlines.
- Use `stroke([a, b], color)` for straight edges. It distributes steps
  evenly in either direction. Use `line_points(a, b)` to inspect the cells.
- For a thin curved stroke, try `clean=True`. It turns a three-pixel L
  into a diagonal pair. Apply it selectively because it can cut a deliberate
  square corner. The standalone `clean_path` works on ordered pixel paths.
- For rounded silhouettes, edit consecutive span widths. Gradually shorten
  the horizontal runs as an edge steepens. Inspect the enlarged preview for
  stray bumps. Use `polygon` for solid angular shapes.
- Animate joint positions with `joint(start, length, radians)`. Angles
  increase clockwise from the right. Reuse the returned point as the next
  segment's start. For custom motion, use `snap(x, y)` once per shared
  vertex. Redraw each pose on a fresh grid to avoid rotating raster pixels.
- Export the native sheet. Display it at integer multiples with nearest
  sampling and disable texture filtering in the target renderer. Grid
  guides are for inspection only.

## Drawing primitives

Shapes are filled and include both endpoints. Rectangles accept opposite
corners in either order. Ellipse radii are horizontal and vertical distances
from the center. A circle of radius 5 spans 11 pixels.

```python
from pixels import Grid

palette = {
    "wood": "#825136", "leaf": "#63864b", "stone": "#908998",
    "water": "#4385ae", "light": "#ffe39a", "dark": "#392947",
    "grass": "#a6c754",
}
g = Grid(17, 17, palette)
g.gradient("light", "dark", direction="down")
g.rect((2, 2), (14, 14), "wood")
g.flood_fill((4, 4), "water")
g.ellipse((8, 8), radius=(6, 4), color="leaf")
g.circle((8, 8), 5, "stone")
g.scatter("grass", density=0.15, seed=42)
```

Flood fill replaces matching RGBA pixels connected through sides. Scatter
uses an independent random draw per cell. Gradients run down, up, left or
right and interpolate RGBA values between the two palette entries. Pass
`dither=True` to keep every pixel one of the two original colors.

### Masks, patterns and symmetry

Use a same-size image as a mask. Nonzero alpha allows drawing, or nonzero
brightness for images without alpha. Nested masks intersect. Flood fill
stops at mask boundaries. Mirroring copies each mark before clipping.
Choose `"x"` for left-right symmetry, `"y"` for top-bottom, or `"both"`.
Gradients, dithering and scatter generate the left or top half first when
mirrored along that dimension.

```python
mask = Grid(17, 17, palette)
mask.rounded_rect((2, 2), (14, 14), radius=3, color="stone")
g = Grid(17, 17, palette)
with g.clip(mask.image):
    g.dither("leaf", "grass", pattern="bayer", density=0.25)
    with g.mirror("x"):
        g.stroke([(5, 6), (5, 8)], "dark", width=2)
g.outline("dark", only={"leaf", "grass"}, diagonals=True)
```

The default `checker` pattern alternates the two colors evenly. Use
`bayer` for a 4×4 ordered pattern with density in steps of 1/16 for the
second color. Outlines grow one pixel into transparent cells, including
holes. With `only`, the source pixels must match a selected palette color.

### Curves and thick strokes

```python
g = Grid(17, 17, palette)
g.bezier([(1, 8), (8, 0), (15, 8)], "leaf", width=2)
g.bezier([(1, 8), (4, 2), (12, 14), (15, 8)], "grass", clean=True)
g.arc((8, 8), radius=(7, 5), start=0, end=180, color="wood", width=2)
```

Béziers take three points for a quadratic or four for a cubic, including
the endpoints. Strokes and Béziers use a square brush. Even widths extend
one extra pixel right and down. Arcs take a circular radius or a pair of
ellipse radii and measure degrees clockwise from the right. Arc width
extends inward.

## Autotiling and terrain

Run `uv run python projects/terrain_demo.py` to generate a 47-tile water
sheet and an enlarged lake with a terraced island in `out/terrain/`.

```python
from pixels import Terrain, blob_mask, neighbor_mask, pack

water = Terrain("water", tile_size=16)
water.transition("sand", width=2)
water.transition("foam", width=1)
tiles = water.generate_blob_set()
sheet = pack(list(tiles.values()), columns=8)

rows = [
    ["sand", "water", "water"],
    ["water", "water", "water"],
    ["water", "water", "sand"],
]
center = tiles[blob_mask(neighbor_mask(rows, 1, 1))]
layer = water.render(rows)
```

The sheet uses ascending mask order with one empty cell at the end.
`neighbor_mask` compares each neighbor with the center. Bits 0–3 represent
north, east, south and west. Bits 4–7 represent northeast, southeast,
southwest and northwest. `blob_mask` keeps a diagonal only when both
adjacent sides connect. `corners(mask)` returns inside and outside flags
using those diagonal bits. Pass `directions=4` to `neighbor_mask` or
`render` to ignore diagonals. Four-way rendering omits inside corners.

Each terrain paints only cells bearing its name. Other cells stay transparent
for compositing. Every exposed edge, including the map boundary, gets the
same transition bands in declaration order, starting at the perimeter.
The built-in palette covers water, sand and foam. Supply a `palette` mapping
for custom keys. The terrain name supplies the default fill color.

```python
grass = Terrain("g", palette={"g": "#78984a", "light": "#92ad53",
                              "rock": "#916447", "shadow": "#543d38"})
grass.variation("g", weight=4).variation("light", weight=1)
grass.cliff("rock", width=3).cliff("shadow")
hill = grass.render(["ggg", "ggg"], heights=[[0, 2, 1], [0, 0, 0]], seed=42)
```

Variations replace the default fill. Each can be a palette key or a tile-sized
Pillow image, including a rendered `Texture` or `Grid.image`. Weights are
relative. A seed repeats the choices per map cell or per atlas entry.
Cliff stripes repeat once per level down to an adjacent cell, extending
inward on the higher tile and taking precedence over transition bands.
The tile bounds clip tall cliffs.

### Wang tiles

```python
from pixels import WangTile, wang_tiles

a = WangTile(tiles[0], north=0, east=1, south=1, west=0)
b = WangTile(tiles[255], north=1, east=0, south=0, west=1)
checker = wang_tiles([a, b], width=8, height=6, seed=7)
```

Give matching edges equal labels. The solver tries compatible RGBA tiles
by relative `weight` and backtracks when a placement blocks the next cell.
The perimeter is unconstrained. Impossible layouts raise `ValueError`.

## Scene composition

Build a map in tile coordinates and render to an RGBA image. Run
`uv run python -m projects.scene_demo` for a [watchtower and orchard](projects/scene_demo.py)
with a lighting overlay saved to `out/scene/valley.png`.

```python
from PIL import Image
from pixels import Scene, Terrain
from projects.sprite_demo import tree

scene = Scene(40, 30, tile_size=16, seed=42)
grass = Image.new("RGBA", (16, 16), "#91b757")
river_path = [(x, y) for y in range(30) for x in range(18, 21)]
scene.fill("ground", grass)
scene.paint("water", river_path, Terrain("water").transition("sand"), solid=True)
oak = tree()
scene.place(oak, (8, 6))
scene.scatter(oak, region=(2, 4, 35, 25), spacing=3)
blocked = scene.collision_map()  # blocked[y][x]
scene.render(scale=4).save("orchard.png")
```

- Each named layer uses one tile-sized image, Grid, Texture, Sprite or Terrain.
  `paint(name, cells)` adds cells and `erase(name, cells)` removes them. Terrain
  recomputes edges at render time. New layers named water, sand or foam can
  use the built-in terrain colors directly. Supplying a replacement tile
  changes every painted cell on that layer.
- Tile layers default to `depth=0` and objects to `depth=1`. Higher depths draw
  later. At equal depth, tiles draw in creation order, followed by objects
  sorted by feet or bottom edge. Placement order breaks ties.
- Objects start at the tile's top left. A Sprite with a `feet` anchor aligns
  that pixel to the tile's bottom center. Hitboxes reserve every tile they
  touch, falling back to the full image when absent. Artwork can overhang
  the map if the footprint fits. Use `overlap=True` to place on reserved
  cells or solid terrain.
- `occupied((x, y))` checks object footprints. Objects with `solid=False`
  still reserve space. Only solid objects and solid layers block movement.
  Scatter takes a rectangle tuple (left, top, width, height) or an iterable
  of cells. Spacing 3 leaves two clear cells between object footprints,
  including diagonally.
- `lighting(overlay)` composites a scene-sized RGBA image over the finished
  scene before nearest-neighbor scaling. Multiple passes apply in call order.

## Animation

Run `uv run python projects/animation_demo.py` to generate the knight walk,
an enlarged pose sheet and an onion-skin preview in `out/animation/`.

```python
from pixels import Animation, preview
from projects.animation_demo import draw_knight

walk = Animation(fps=8)
for phase in walk.cycle(8):
    frame = draw_knight(stride=phase.sin(4), bob=phase.cos(1))
    walk.add(frame)

walk.event(2, "right").event(6, "left")
walk.export("walk")
preview(walk.onion_skin(1), scale=12).save("onion.png")
```

Each phase has a zero-based `index` and a fraction `t` from 0 up to but
excluding 1. The sine and cosine helpers take an amplitude, with optional
`cycles` and `offset` in turns. Round the resulting coordinates before drawing.

```python
from pixels import Keyframe, Timeline, ease_in_out, step

stride = Timeline(Keyframe(0, -4, ease_in_out), Keyframe(4, 4, step), Keyframe(6, 0))
poses = Animation(fps=12)
for i in range(7):
    poses.add(draw_knight(stride=stride.at(i), bob=0))
```

A key's easing controls the segment leading to the next key. Choose
`linear` (default), `ease_in`, `ease_out`, `ease_in_out`, `step`, or a callable
that maps a fraction to a fraction. Sampling outside the keys returns the
nearest endpoint value.

- `add` snapshots a Pillow image, Grid, Sprite or Texture. All sizes must match.
  `walk.add(frame, hold=3, event="step")` adds three ticks and marks the first.
- `len(walk)` counts ticks. Read a copy with `walk.frame(i)` and get event
  names with `walk.events_at(i)`. Atlas exports include these events.
- `walk.ping_pong()` returns a new loop that plays the interior poses
  in reverse after the forward pass, preserving holds and event offsets.
- `walk.onion_skin(i, opacity=0.3, wrap=True)` shows the adjacent ticks
  behind the current tick. Pass `wrap=False` to stop at the ends.
- `walk.export("walk")` returns paths for looping `walk.gif`, looping
  `walk.apng` and the sprite sheet `walk.png`. Supply one of those extensions
  to write only that file. The sheet contains one cell per tick in a single
  row unless you set `columns`. Use `walk.sheet(columns=4)` for an in-memory image.
  GIF uses up to 255 visible colors, an alpha cutoff of 128 and 10 ms timing.
  APNG preserves RGBA with millisecond timing.

## Texture atlases and engine export

Use `Atlas` for mixed sizes and `pack(frames, columns)` for a regular grid.

```python
from pixels import Atlas

atlas = Atlas(max_size=2048, padding=2, extrude=1)
atlas.add("oak", oak, pivot="roots")  # Sprite with a "roots" anchor
atlas.add("house", house, collisions=[(2, 12, 20, 4)])
atlas.add("torch", torch_animation)

paths = atlas.export("out/assets", formats=["json", "tiled", "godot", "unity"])
```

`add` snapshots a Pillow image, Grid, Texture, Sprite or Animation. The name
is the stable asset ID. Static frame IDs match the asset ID. Animation poses
use `torch#0`, `torch#1`, etc., so names must be unique and cannot contain
`#`. Changing a hold or adding another asset keeps these IDs intact.

- `atlas.pack()` returns an RGBA image and a dictionary mapping frame IDs to
  `(left, top, width, height)` content rectangles. The packer uses a single
  page, never rotates frames and raises `ValueError` if placement fails.
- Each side gets `padding` pixels (default 2). `extrude` copies the edge
  pixels into that space, including the corners. It defaults to 0.
- Trimming uses the union of visible pixels across an animation to keep
  poses aligned. Fully transparent assets use a 1×1 region. Pass
  `trim=False` to retain the canvas. Paste a cropped frame at `offset` on
  a transparent canvas of `size` to reconstruct it.
- Pivots are integer pixel centers measured from the original top left.
  Pass a point or Sprite anchor name. The default is the Sprite's `pivot`
  anchor if present, otherwise `(0, 0)`. Sprites also supply their collision
  rectangles unless overridden. For an Animation, pass the pivot and boxes
  to `add` once for all poses.

`export` takes a filename stem and returns paths starting with the PNG.
Keep companion files beside the PNG and regenerate them together when
repacking. The default format is JSON.

| Format | Output | Usage |
| --- | --- | --- |
| `json` | `assets.json` | Read `assets` for source coordinates, anchors, collisions and ordered frames. For animations, divide each frame's `ticks` by `fps` for seconds. Event ticks start at zero within each pose. Static assets have zero fps. |
| `tiled` | `assets.tsj` | Open as a [Tiled 1.9+ image collection](https://doc.mapeditor.org/en/stable/reference/json-map-format/#tile-definition). Tiles use PNG subrectangles, local collision objects and pivot properties. The first tile of each sequence plays the animation. Keep the TSJ when rebuilding to retain existing numeric tile IDs. |
| `godot` | `assets.tres` | Assign to a Godot 4 AnimatedSprite2D as SpriteFrames. Each asset is an animation. [AtlasTexture](https://docs.godotengine.org/en/stable/classes/class_atlastexture.html) margins restore the source canvas. Read `sprite_frames.get_meta("pixels")` for pivots, boxes and events. |
| `unity` | `assets.unity.json` | Copy [PixelsAtlas.cs](src/pixels/export/PixelsAtlas.cs) into your Unity project once. Import the PNG at original resolution with point filtering. The loader calls [Sprite.Create](https://docs.unity3d.com/6000.0/Documentation/ScriptReference/Sprite.Create.html) with bottom-left frame rectangles and normalized frame pivots. Asset coordinates remain in source pixels. |

In Unity, supply the JSON as a TextAsset and the PNG as a Texture2D.
Cache the created sprites for playback.

```csharp
var atlas = PixelsAtlas.Load(manifest);
var oak = System.Array.Find(atlas.assets, asset => asset.id == "oak");
spriteRenderer.sprite = oak.frames[0].CreateSprite(texture, pixelsPerUnit: 16f);
```

## Pixel art validation

`validate` snapshots the artwork and runs checks immediately. Each check returns
a tuple of issues. Running it again replaces that group's findings, so you can
adjust a threshold without duplicating warnings.

```python
from pixels import validate
from projects.sprite_demo import tree

sprite = tree()
report = validate(sprite)
report.check_palette(max_colors=24)
report.check_outlines()
report.check_alignment()
for issue in report.issues:
    print(issue.code, issue.frame, issue.point, issue.message)
report.export_preview("out/validation/tree.png")
```

`export_preview()` returns a magnified Pillow image with magenta boxes around
locations on the canvas. Pass a path to save it. Frames appear in reading order.
Global findings such as the palette limit appear only in `report.issues`.

- **Sprites, grids and Pillow images** get a shared palette limit of 24 visible
  RGBA colors. The palette check also flags colors within 2 levels in every
  channel. Use `tolerance=0` to disable near-color warnings. Fully transparent
  pixels don't count.
- **Outlines and boundaries** flag visible pixels with no neighbors in any of
  eight directions, transparent one-pixel gaps between matching horizontal or
  vertical neighbors, and visible pixels touching a canvas edge.
- **Animations and equal-size sequences** compare named anchors with the first
  pose and check for anchors outside the canvas. A reversal of the silhouette
  center on either axis suggests jitter. Use
  `report.check_alignment(tolerance=1, loop=True)` to allow a pixel of movement
  and include the loop join. Frame numbers are zero-based pose indices. Held
  poses count once. Intentional motion and moving attachments can trigger warnings.
- **Repeating textures** get `check_seams()` in place of outline and boundary
  checks. Opposite edges must match as in `Texture.seamless()`. Use
  `validate(image, tile=True)` for a tile stored as an ordinary image.
- **Atlases** use `validate(atlas)` or `validate((sheet, rects))` to check
  packed content rectangles for overlap. Touching edges are allowed.

### Visual regression tests

Compare a single canvas with a reviewed PNG using
`self.assertEqual(validate(sprite).check_regression("expected.png"), ())` in
a unittest. The check reports dimension changes or each changed pixel, including
alpha changes. RGB differences under zero alpha are ignored. Use the same report
to export a marked preview after a failure.

The orchard and bird references in `tests/fixtures` cover the sprite demo.
Run `uv run python -m unittest discover -s tests` to compare current renders.
When artwork changes intentionally, inspect the new render before replacing
its reference PNG. Tests never update the references.
