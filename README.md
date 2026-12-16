# Pixels

Script pixel art with Python 3.13 and Pillow. From the project root, run
`uv run pixels` to install the locked environment and render the example.
Run `uv run python -m unittest discover -s tests` to check the drawing tools.

Edit [demo.py](src/pixels/demo.py) and rerun the command. Each run replaces
four generated files in the ignored `out/` directory.

| File | Contents |
| --- | --- |
| jelly.png | Transparent 128×64 sheet, four columns by two rows of 32×32 frames, no padding |
| preview.png | Sheet at 8× for checking silhouettes and motion |
| grid.png | First frame at 16× with pixel guides |
| loop.png | Animated PNG at 10×, eight frames per second |

## Start a script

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

## Knight

Run `uv run python -m pixels.knight` to rebuild [the knight](src/pixels/knight.py).
The transparent `out/knight/knight.png` uses 48×48 cells, six columns and four
rows ordered idle, run, slash, guard. Frames play left to right. Use the
zero-based row indices, local origin and millisecond timings in `knight.json`.
The separate animated PNGs are enlarged previews.

## Vesper, the Hollow Sun

Run `uv run python -m pixels.raid_boss` to rebuild the [40-player raid boss](src/pixels/raid_boss.py).
Open `out/raid_boss/raid.png` to see Vesper alongside 40 knights at the same scale.

The transparent `raid_boss.png` sheet uses eight 208×208 cells per row.
Rows play left to right in idle, eclipse, slam and defeat order. Anchor each
cell at (104, 196). Read `raid_boss.json` for millisecond timings and
zero-based event frames. Eclipse releases on frame 5 and slam lands on
frame 4. Only idle loops in game. Defeat ends on a transparent cell.
The individual animated PNGs show each move at 3× scale.

## Meridian Vault

Run `uv run python -m pixels.raid_room` to rebuild [Vesper’s encounter room](src/pixels/raid_room.py)
in `out/raid_room/`. Use the empty 768×432 `room.png` as the background.
The `floor` polygon, `boss_origin` and 40 `knight_origins` in `room.json`
use native pixel coordinates measured from the upper left. Knights on the
right face left, so their mirrored local origin is (26, 41).

The 2× previews show the empty hall in `preview.png`, the full raid in
`encounter.png` and an animated idle loop in `idle.png`.

## Play the solo duel

Run `uv run duel` from the project root. Pygame Community Edition builds
the room and sprites in memory, so no export step is needed.

Press Enter to begin. Move with WASD or the arrow keys. Hold Space to
strike inside the gold ring. The knight automatically faces Vesper.
Use Shift to dash in the movement direction, or toward Vesper while
standing still. The blue bar at the upper right tracks dash recovery.
Press E to use one of two flasks, each restoring up to 45 health.

Keep your feet outside the red areas or inside the blue ward when the
cast bar fills. A timed dash also avoids damage. Vesper speeds up at half
health. Escape pauses or resumes. Press R while paused or after the duel
to retry, or Q from a menu to quit.
