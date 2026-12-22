"""Local, read-only Pygame asset browser."""
from functools import lru_cache
import os
from pathlib import Path

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame as pg

from .view_assets import Clip, Entry, catalog, snapshot

INK = "#edf1fa"
MUTED = "#abb5c9"
ACCENT = "#65e6bd"
PINK = "#ff5086"
PANEL = 248


class Viewer:
    def __init__(self, root: Path, screen: pg.Surface):
        self.root = root
        self.screen = screen
        self.font = pg.font.Font(None, 21)
        self.files = None
        self.entries: list[Entry] = []
        self.index = 0
        self.clip: Clip | None = None
        self.error = ""
        self.grid = self.tile = False
        self.checker = self.boxes = self.playing = True
        self.zoom = 1
        self.pan = pg.Vector2()
        self.refresh()

    @property
    def area(self):
        w, h = self.screen.get_size()
        return pg.Rect(0, 44, max(1, w - PANEL), max(1, h - 78))

    @property
    def entry(self):
        return self.entries[self.index] if self.entries else None

    def refresh(self, force=False):
        try:
            files = snapshot(self.root)
            if files == self.files and not force:
                return
            old = self.entry
            entries = catalog(self.root, files, old)
            self.index = next((i for i, item in enumerate(entries)
                               if old and (item.path, item.name) == (old.path, old.name)), 0)
            self.entries = entries
            if not entries:
                self.clip = None
                self.error = "Waiting for images or a Pixels atlas"
            elif (force or self.error or old != self.entry
                  or files.get(old.path) != self.files.get(old.path)):
                self.select(self.index, preserve=old is not None and old.path == self.entry.path
                            and old.name == self.entry.name)
            self.files = files
        except (OSError, ValueError, TypeError) as exc:
            self.files = None
            self.error = str(exc)

    def select(self, index, preserve=False):
        if not self.entries:
            return
        self.index = index % len(self.entries)
        try:
            clip = self.entry.load()
        except (OSError, ValueError, KeyError, TypeError, SyntaxError, EOFError, OverflowError) as exc:
            self.error = f"Cannot load asset: {exc}"
            if not preserve:
                self.clip = None
            return
        self.error = ""
        self.clip = clip
        self.frame = self.elapsed = self.page = 0
        if not preserve:
            self.fit()
        self.prepare()

    def prepare(self):
        image = self.clip.frames[self.frame]
        self.source = pg.image.frombytes(image.tobytes(), image.size, "RGBA")
        self.colors = sorted(image.getcolors(4096) or image.getcolors(image.width * image.height), reverse=True)
        self.page = min(self.page, (len(self.colors)-1) // 32)

    def advance(self, ms):
        if not self.clip or not self.playing or len(self.clip.frames) == 1:
            return
        self.elapsed += ms
        old = self.frame
        while self.elapsed >= self.clip.durations[self.frame]:
            self.elapsed -= self.clip.durations[self.frame]
            self.frame = (self.frame + 1) % len(self.clip.frames)
        if old != self.frame:
            self.prepare()

    def fit(self):
        if self.clip:
            w, h = self.clip.frames[0].size
            repeat = 3 if self.tile else 1
            scale = min(max(1, self.area.w-32)/w, max(1, self.area.h-32)/h) / repeat
            self.zoom = min(64, int(scale)) if scale >= 1 else scale
            self.pan.update(0, 0)

    def magnify(self, direction, point):
        if not self.clip:
            return
        old = self.zoom
        minimum = min(1, 1 / max(self.source.get_size()))
        scale = max(minimum, min(128, old * 2**direction))
        self.zoom = round(scale) if scale >= 1 else scale
        delta = pg.Vector2(point) - self.area.center
        self.pan = delta + (self.pan - delta) * (self.zoom / old)

    def event(self, event):
        if event.type == pg.MOUSEWHEEL:
            self.magnify(event.y, pg.mouse.get_pos())
        elif event.type == pg.MOUSEMOTION and any(event.buttons[:2]):
            self.pan += event.rel
        elif event.type == pg.KEYDOWN:
            key = event.key
            if key in (pg.K_LEFT, pg.K_RIGHT):
                self.select(self.index + (1 if key == pg.K_RIGHT else -1))
            elif key in (pg.K_EQUALS, pg.K_PLUS, pg.K_MINUS):
                self.magnify(-1 if key == pg.K_MINUS else 1, self.area.center)
            elif key == pg.K_f:
                self.fit()
            elif key == pg.K_g:
                self.grid = not self.grid
            elif key == pg.K_b:
                self.checker = not self.checker
            elif key == pg.K_c:
                self.boxes = not self.boxes
            elif key == pg.K_t:
                self.tile = not self.tile
                self.fit()
            elif key == pg.K_r:
                self.refresh(force=True)
            elif key == pg.K_SPACE:
                self.playing = not self.playing
            elif self.clip and key in (pg.K_COMMA, pg.K_PERIOD):
                self.playing = False
                self.elapsed = 0
                self.frame = (self.frame + (1 if key == pg.K_PERIOD else -1)) % len(self.clip.frames)
                self.prepare()
            elif self.clip and key in (pg.K_UP, pg.K_DOWN):
                self.page = (self.page + (1 if key == pg.K_DOWN else -1)) % ((len(self.colors)+31)//32)

    @staticmethod
    @lru_cache(maxsize=1)
    def checks(size):
        pattern = pg.Surface(size)
        pattern.fill("#424957")
        for y in range(0, size[1], 8):
            for x in range(y % 16, size[0], 16):
                pattern.fill("#343a46", (x, y, 8, 8))
        return pattern

    def canvas(self, mouse):
        area = self.area
        self.screen.set_clip(area)
        self.screen.fill("#141820")
        w, h = self.source.get_size()
        width, height = max(1, round(w*self.zoom)), max(1, round(h*self.zoom))
        rect = pg.Rect(0, 0, width, height)
        rect.center = pg.Vector2(area.center) + self.pan
        copies = range(-1, 2) if self.tile else (0,)
        tiles = [rect.move(i*width, j*height) for i in copies for j in copies]
        info = ""
        for tile in tiles:
            visible = tile.clip(area)
            if not visible:
                continue
            self.screen.set_clip(visible)
            if self.checker:
                self.screen.blit(self.checks(area.size), area)
            # Crop before scaling to bound memory even at extreme zoom.
            if self.zoom >= 1:
                z = int(self.zoom)
                left = (visible.left-tile.left)//z
                top = (visible.top-tile.top)//z
                right = (visible.right-tile.left+z-1)//z
                bottom = (visible.bottom-tile.top+z-1)//z
                part = self.source.subsurface(left, top, right-left, bottom-top)
                dest = pg.Rect(tile.x+left*z, tile.y+top*z, part.width*z, part.height*z)
            else:
                part, dest = self.source, tile
            self.screen.blit(pg.transform.scale(part, dest.size), dest)
            if self.grid and self.zoom >= 5:
                for i in range(left, right):
                    x = tile.x + round(i*width/w)
                    pg.draw.line(self.screen, "#252932", (x, tile.y), (x, tile.bottom))
                for j in range(top, bottom):
                    y = tile.y + round(j*height/h)
                    pg.draw.line(self.screen, "#252932", (tile.x, y), (tile.right, y))
            if self.boxes:
                for x, y, bw, bh in self.clip.collisions:
                    box = pg.Rect(tile.x+round(x*width/w), tile.y+round(y*height/h),
                                  max(1, round(bw*width/w)), max(1, round(bh*height/h)))
                    pg.draw.rect(self.screen, PINK, box, 2)
            if visible.collidepoint(mouse):
                x, y = (mouse[0]-tile.x)*w//width, (mouse[1]-tile.y)*h//height
                info = f"Pixel ({x}, {y})    " + rgba(self.source.get_at((x, y)))
        self.screen.set_clip(None)
        return info

    def label(self, x, y, text, color=INK):
        self.screen.blit(self.font.render(text, True, color), (x, y))

    def draw(self, mouse):
        self.screen.fill("#202532")
        x = self.area.right + 16
        info = ""
        if self.entry:
            path = self.entry.path.relative_to(self.root if self.root.is_dir() else self.root.parent)
            title = f"{path}   /   {self.entry.name}" if self.entry.name else str(path)
            self.label(16, 14, title)
        if self.clip:
            info = self.canvas(mouse)
            w, h = self.source.get_size()
            self.label(x, 54, f"{w} x {h} px     {self.zoom:.3g}x zoom", ACCENT)
            n = len(self.clip.frames)
            state = "Playing" if self.playing else "Paused"
            self.label(x, 82, f"{state}   {self.frame+1} / {n}" if n > 1 else "Still image")
            self.label(x, 110, f"Palette   {len(self.colors)}   |   page {self.page+1}", MUTED)
            for i, (count, color) in enumerate(self.colors[self.page*32:][:32]):
                box = pg.Rect(x + i%8*27, 138 + i//8*27, 24, 24)
                self.screen.fill(color[:3], box)
                if color[3] < 255:
                    pg.draw.line(self.screen, MUTED, box.bottomleft, box.topright)
                if box.collidepoint(mouse):
                    pg.draw.rect(self.screen, ACCENT, box, 2)
                    info = f"{rgba(color)}    {count} pixels"
            self.label(x, 250, f"Collisions   {len(self.clip.collisions)}", PINK)
        self.label(x, 14, f"Asset   {self.index+1 if self.entry else 0} / {len(self.entries)}", ACCENT)
        for i, (name, enabled) in enumerate([("G   Grid (5x+)", self.grid), ("B   Checker", self.checker),
                                              ("C   Collisions", self.boxes), ("T   Tile", self.tile)]):
            self.label(x+i%2*111, 286+i//2*26, name, ACCENT if enabled else MUTED)
        for i, line in enumerate(["Left / Right     Browse", "Wheel / drag    Zoom / pan",
                                  "F    Fit      R    Reload", "Space    Play / pause",
                                  ",  /  .    Step frame", "Up / Down    Palette"]):
            self.label(x, 358+i*25, line, MUTED)
        self.label(16, self.area.bottom+9, self.error or info or "Hover a pixel or swatch for RGBA",
                   PINK if self.error else INK)


def rgba(color):
    return "#%02X%02X%02X%02X" % tuple(color)


def run(root: Path):
    pg.display.init()
    pg.font.init()
    try:
        screen = pg.display.set_mode((1040, 700), pg.RESIZABLE)
        pg.display.set_caption(f"Pixels   /   {root}")
        viewer = Viewer(root, screen)
        clock = pg.time.Clock()
        poll = 500
        while True:
            ms = clock.tick(60)
            events = pg.event.get()
            previous = viewer.source if viewer.clip else None
            repaint = bool(events) or poll + ms >= 500
            for event in events:
                if event.type == pg.QUIT or (event.type == pg.KEYDOWN and event.key == pg.K_ESCAPE):
                    return
                viewer.event(event)
            poll += ms
            if poll >= 500:
                viewer.refresh()
                poll = 0
            viewer.advance(ms)
            if repaint or (viewer.clip and viewer.source is not previous):
                viewer.draw(pg.mouse.get_pos())
                pg.display.flip()
    finally:
        pg.quit()
