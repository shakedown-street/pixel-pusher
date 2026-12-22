"""Command-line tools for generated pixel art."""
import argparse
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(prog="pixels")
    commands = parser.add_subparsers(required=True)
    view = commands.add_parser("view", help="inspect images and Pixels atlases")
    view.add_argument("path", type=Path, help="asset directory, image or atlas JSON")
    args = parser.parse_args()
    if not args.path.exists():
        view.error(f"Path does not exist: {args.path}")

    from .viewer import run
    run(args.path)
