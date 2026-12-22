"""Frame-based animation, scalar keyframes and pixel-art exports."""
from bisect import bisect_right
from collections.abc import Callable, Iterator
from dataclasses import dataclass
import math
from pathlib import Path
from typing import Self

from PIL import Image

from .grid import Point
from .sheet import pack
from .sprite import Piece, Sprite, _image


def linear(t: float) -> float:
    return t


def ease_in(t: float) -> float:
    return t * t


def ease_out(t: float) -> float:
    return t * (2 - t)


def ease_in_out(t: float) -> float:
    return t * t * (3 - 2 * t)


def step(t: float) -> float:
    return float(t >= 1)


def _positive(value: int, name: str) -> None:
    if type(value) is not int or value < 1:
        raise ValueError(f"{name} must be a positive integer")


@dataclass(frozen=True)
class Keyframe:
    frame: int
    value: float
    ease: Callable[[float], float] = linear


class Timeline:
    """Interpolate numeric values using the easing of the outgoing key."""

    def __init__(self, *keys: Keyframe):
        self._keys = sorted(keys, key=lambda key: key.frame)
        indices = {key.frame for key in keys}
        if not keys or len(indices) != len(keys) or any(
            type(key.frame) is not int or key.frame < 0 for key in keys
        ):
            raise ValueError("Provide keys at distinct nonnegative integer frames")

    def at(self, frame: float) -> float:
        i = bisect_right(self._keys, frame, key=lambda key: key.frame)
        if i == 0:
            return self._keys[0].value
        start = self._keys[i - 1]
        if i == len(self._keys) or frame == start.frame:
            return start.value
        end = self._keys[i]
        t = (frame - start.frame) / (end.frame - start.frame)
        return start.value + (end.value - start.value) * start.ease(t)


@dataclass(frozen=True)
class Phase:
    index: int
    t: float

    def sin(self, amplitude: float = 1, *, cycles: float = 1, offset: float = 0) -> float:
        return amplitude * math.sin(math.tau * (self.t * cycles + offset))

    def cos(self, amplitude: float = 1, *, cycles: float = 1, offset: float = 0) -> float:
        return amplitude * math.cos(math.tau * (self.t * cycles + offset))


class Animation:
    """One cycle of playback. Each index is a tick lasting 1/fps seconds."""

    def __init__(self, fps: float = 8):
        if isinstance(fps, bool) or not math.isfinite(fps) or fps <= 0:
            raise ValueError("fps must be positive and finite")
        self.fps = fps
        self._frames: list[Image.Image] = []
        self._anchors: dict[int, dict[str, Point]] = {}
        self._starts: list[int] = []
        self._events: dict[int, list[str]] = {}

    def __len__(self) -> int:
        return len(self._frames)

    @staticmethod
    def cycle(count: int) -> Iterator[Phase]:
        """Sample one turn without repeating its first pose at the end."""
        _positive(count, "count")
        return (Phase(i, i / count) for i in range(count))

    def add(self, frame: Piece, *, hold: int = 1, event: str | None = None) -> Self:
        """Capture a pose for hold ticks, firing an optional event on entry."""
        _positive(hold, "hold")
        image = _image(frame).convert("RGBA")
        if self._frames and image.size != self._frames[0].size:
            raise ValueError("All animation frames must be the same size")
        index = len(self)
        if isinstance(frame, Sprite):
            self._anchors[index] = frame.anchors.copy()
        self._starts.append(index)
        self._frames.extend([image] * hold)
        if event is not None:
            self.event(index, event)
        return self

    def _check_index(self, index: int) -> None:
        if type(index) is not int or not 0 <= index < len(self):
            raise IndexError("Frame index outside animation")

    def frame(self, index: int) -> Image.Image:
        self._check_index(index)
        return self._frames[index].copy()

    def anchors_at(self, index: int) -> dict[str, Point]:
        """Return a copy of the sprite anchors captured for this tick."""
        self._check_index(index)
        start = self._starts[bisect_right(self._starts, index) - 1]
        return self._anchors.get(start, {}).copy()

    def event(self, index: int, name: str) -> Self:
        self._check_index(index)
        self._events.setdefault(index, []).append(name)
        return self

    def events_at(self, index: int) -> tuple[str, ...]:
        self._check_index(index)
        return tuple(self._events.get(index, ()))

    def poses(self) -> Iterator[tuple[Image.Image, int, list[dict]]]:
        """Yield each captured pose, its hold and events with pose-relative ticks."""
        for start, end in zip(self._starts, [*self._starts[1:], len(self)]):
            events = [{"tick": i - start, "name": name}
                      for i in range(start, end) for name in self.events_at(i)]
            yield self.frame(start), end - start, events

    def ping_pong(self) -> Self:
        """Return a new loop, reversing interior poses with their holds."""
        result = type(self)(self.fps)
        result._anchors = self._anchors.copy()
        result._frames = self._frames.copy()
        result._events = {i: names.copy() for i, names in self._events.items()}
        starts = self._starts
        result._starts = starts.copy()
        for i in range(len(starts) - 2, 0, -1):
            if starts[i] in self._anchors:
                result._anchors[len(result)] = self._anchors[starts[i]]
            result._starts.append(len(result))
            for tick in range(starts[i], starts[i + 1]):
                if tick in self._events:
                    result._events[len(result)] = self._events[tick].copy()
                result._frames.append(self._frames[tick])
        return result

    def onion_skin(self, index: int, *, opacity: float = 0.3,
                   wrap: bool = True) -> Image.Image:
        """Place the previous and next tick beneath the current frame."""
        self._check_index(index)
        if not 0 <= opacity <= 1:
            raise ValueError("opacity must be between 0 and 1")
        result = Image.new("RGBA", self._frames[index].size)
        seen = {index}
        for i in (index - 1, index + 1):
            if wrap:
                i %= len(self)
            if 0 <= i < len(self) and i not in seen:
                seen.add(i)
                ghost = self.frame(i)
                ghost.putalpha(ghost.getchannel("A").point(lambda a: round(a * opacity)))
                result.alpha_composite(ghost)
        result.alpha_composite(self._frames[index])
        return result

    def sheet(self, columns: int | None = None) -> Image.Image:
        return pack(self._frames, len(self) if columns is None else columns)

    def _durations(self, units: int) -> list[int]:
        # Round boundaries so 8 fps alternates 12 and 13 centiseconds in GIF.
        if self.fps > units:
            raise ValueError(f"Format supports at most {units} fps")
        boundaries = [round(i * units / self.fps) for i in range(len(self) + 1)]
        return [(end - start) * (1000 // units)
                for start, end in zip(boundaries, boundaries[1:])]

    def export(self, path: str | Path, *, columns: int | None = None) -> tuple[Path, ...]:
        """Write all formats for a stem or select one by .gif, .apng or .png."""
        if not self:
            raise ValueError("Add frames before exporting")
        path = Path(path)
        if not path.suffix:
            return tuple(self.export(path.with_suffix(ext), columns=columns)[0]
                         for ext in (".gif", ".apng", ".png"))
        path.parent.mkdir(parents=True, exist_ok=True)
        match path.suffix.lower():
            case ".png":
                self.sheet(columns).save(path)
            case ".apng":
                self._frames[0].save(path, format="PNG", save_all=True, loop=0,
                                     append_images=self._frames[1:], duration=self._durations(1000),
                                     blend=0, disposal=0)
            case ".gif":
                frames = [_gif_frame(image) for image in self._frames]
                frames[0].save(path, save_all=True, loop=0, append_images=frames[1:],
                               duration=self._durations(100), disposal=2, optimize=False,
                               transparency=255, background=255)
            case _:
                raise ValueError("Use a path stem or .gif, .apng or .png")
        return (path,)


def _gif_frame(image: Image.Image) -> Image.Image:
    """Reserve palette index 255 for transparent pixels."""
    frame = image.convert("RGB").quantize(colors=255, dither=Image.Dither.NONE)
    frame.paste(255, mask=image.getchannel("A").point(lambda a: 255 if a < 128 else 0))
    return frame
