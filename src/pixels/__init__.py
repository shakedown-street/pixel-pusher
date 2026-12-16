from .grid import Grid, clean_path, joint, line_points, snap
from .sheet import pack, preview

__all__ = ["Grid", "clean_path", "joint", "line_points", "pack", "preview", "snap"]


def main() -> None:
    from .demo import render
    render()
