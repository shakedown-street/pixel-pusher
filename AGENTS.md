# Working with Pixels

Start with the relevant reference in `demos/`. Read the composition functions
first and open the drawing helpers as needed.

- `demos/character.py` shows how `guard` attaches local Grid parts to Sprite
  layers, how `action` animates poses, and how `render` validates and exports them.
- `demos/world.py` shows how `village` combines textured Terrain, Sprite
  footprints, seeded placement and lighting. It imports the same guard.

Use the parts of these workflows that fit the artwork. Keep independent artwork
in `projects/`, test-only artwork in `tests/fixtures/` and generated files in
`out/`. Only `src/pixels/` ships in the wheel.

Run `uv run python -m unittest discover -s tests` from the repository root.
For visual changes, render the affected demo with `uv run python -m demos.character`
or `uv run python -m demos.world` and inspect the result at integer zoom.
