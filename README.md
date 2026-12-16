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
