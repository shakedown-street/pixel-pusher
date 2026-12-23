"""Walk Lanternford at dusk, cross the bridge and fight what the seed grew."""

import argparse
from functools import lru_cache
from math import cos, sin, tau
from random import Random, randrange

import pygame
from PIL import Image, ImageChops

from demos.character import FEET as HERO_FEET
from demos.character import RED, action
from demos.world import FLAME, HOUSE_FEET, HOUSES, LAMP_FEET, LAMPS, TILE, WINDOWS, village
from pixels import Ramp
from projects.lanternfall import art
from projects.lanternfall.boss import COUNT, FEET, SIZE, Genome, draw
from projects.lanternfall.duel import DT, HERO_HP, SQUASH, SWING_TIME, Controls, Duel, Hero, bot

TICKS = 16
CLIPS = {"idle": 8, "walk": 14, "attack": 8 / SWING_TIME, "death": 8, "roll": 24}
RISE = 2.4
FADE = 0.45
BRIDGE = (176, 224)
SENTRIES = [(120, 159), (264, 159)]
HERO = RED.variant({"cloth": Ramp("#43216e", "#8a48c8", "#e8a8ff")})

WEAPON_HINT = {"claw": "CLAWS THAT NEVER REST", "blade": "BLADES AS LONG AS OARS",
               "hammer": "HAMMERS. ROLL THROUGH THE RING", "orb": "STAVES THAT SPIT LIGHT"}
ELEMENT_HINT = {"ember": "THE GROUND BURNS WHERE IT STRIKES", "frost": "ITS TOUCH SLOWS THE BLOOD",
                "venom": "ITS SHOTS FOLLOW YOU. RUN WIDE", "void": "IT DRAGS YOU IN. KEEP MOVING",
                "storm": "AFTER EACH BLOW, LIGHTNING. MOVE"}
HORN_HINT = {"ram": "WHEN IT CHARGES, SIDESTEP. THEN STRIKE",
             "antler": "WHEN IT CHARGES, SIDESTEP. THEN STRIKE",
             "halo": "THE HALO LEAVES ONE GAP. FIND IT",
             "spike": "BONES RISE IN A LINE. STEP ASIDE"}


def surface(image):
    return pygame.image.frombytes(image.convert("RGBA").tobytes(), image.size, "RGBA")


@lru_cache(maxsize=256)
def label(message, color="#fff5d6"):
    return surface(art.text(message, color))


@lru_cache(maxsize=32)
def card(lines, color="#fff5d6"):
    return surface(art.panel(lines, color))


def center(target, image, x, y):
    x = min(target.get_width() - image.get_width() - 2, max(2, round(x - image.get_width() / 2)))
    target.blit(image, (x, round(y)))


class HeroView:
    def __init__(self):
        self.frames = {}
        for name in ("idle", "walk", "attack", "death"):
            clip = action(name, palette=HERO)
            right = [surface(clip.frame(i)) for i in range(len(clip))]
            self.frames[name] = right, [pygame.transform.flip(f, True, False) for f in right]
        self.frames["roll"] = self.frames["walk"]

    def image(self, hero):
        frames = self.frames[hero.state][hero.face < 0]
        i = int(hero.clock * CLIPS[hero.state])
        once = hero.state in ("attack", "death")
        return frames[min(i, len(frames) - 1) if once else i % len(frames)]

    def draw(self, target, hero, trail=()):
        image = self.image(hero)
        x = HERO_FEET[0] if hero.face > 0 else image.get_width() - 1 - HERO_FEET[0]
        for k, (tx, ty) in enumerate(trail):
            ghost = image.copy()
            ghost.fill((120, 190, 255, 40 + 25 * k), special_flags=pygame.BLEND_RGBA_MULT)
            target.blit(ghost, (round(tx) - x, round(ty) - HERO_FEET[1]))
        if hero.hp > 0 and hero.mercy and int(hero.mercy * 14) % 2:
            return
        if hero.chill:
            image = image.copy()
            image.fill((150, 210, 255), special_flags=pygame.BLEND_RGB_MULT)
        target.blit(image, (round(hero.x) - x, round(hero.y) - HERO_FEET[1]))


class Village:
    """Night falls as the hero crosses the bridge, and does not lift going back."""

    def __init__(self, seed, genome, hero_view):
        self.genome, self.view = genome, hero_view
        self.hero = Hero(44, 146)
        self.time = 0.0
        self.dark = 0.0
        self.grid = village(0, seed=seed).collision_map()
        # Posts and people only block at their feet, not across a whole tile.
        self.posts = SENTRIES + [(x * TILE + 8, y * TILE + 15) for x, y in LAMPS]
        for x, y in self.posts:
            for column in ((x - 7) // TILE, (x + 7) // TILE):
                self.grid[y // TILE][column] = False
        self.frames = []
        cache = {}
        for tick in range(TICKS):
            ground, props = art.split(village(tick, seed=seed))
            placed = []
            for baseline, origin, image in props:
                key = image.tobytes()
                if key not in cache:
                    cache[key] = surface(image)
                placed.append((baseline, origin, cache[key]))
            self.frames.append((surface(ground), placed))
        self.lights = []
        for x, y in HOUSES:
            for wx, wy in WINDOWS:
                self.lights.append((x * TILE + 8 + wx - HOUSE_FEET[0],
                                    y * TILE + 15 + wy - HOUSE_FEET[1], 22, (255, 158, 51)))
        for x, y in LAMPS:
            self.lights.append((x * TILE + 8 + FLAME[0] - LAMP_FEET[0],
                                y * TILE + 15 + FLAME[1] - LAMP_FEET[1], 50, (255, 158, 51)))

    def blocked(self, x, y):
        if x < 6 or not 6 < y < 238:
            return True
        if any(abs(x - px) < 10 and -4 < y - py < 5 for px, py in self.posts):
            return True
        return any(self.grid[int(v) // TILE][min(23, int(u) // TILE)]
                   for u in (x - 5, x + 5) for v in (y - 4, y))

    def step(self, controls):
        self.time += DT
        hero = self.hero
        x, y = hero.x, hero.y
        hero.move(controls, DT)
        # Resolve each axis on its own so the hero slides along walls.
        nx, ny = hero.x, hero.y
        hero.x = x if self.blocked(nx, y) else nx
        hero.y = y if self.blocked(hero.x, ny) else ny
        west, east = BRIDGE
        self.dark = max(self.dark, min(1, max(0, (hero.x - west) / (east - west))))
        return hero.x > 377

    def draw(self, target):
        hero = self.hero
        ground, props = self.frames[int(self.time * 8) % TICKS]
        target.blit(ground, (0, 0))
        waiting = True
        for baseline, origin, image in props:
            if waiting and baseline > hero.y:
                self.view.draw(target, hero)
                waiting = False
            target.blit(image, origin)
        if waiting:
            self.view.draw(target, hero)
        if self.dark:
            flicker = 2 * sin(self.time * 6)
            lights = [(x, y, r + (flicker if r > 40 else 0), rgb) for x, y, r, rgb in self.lights]
            lights.append((hero.x, hero.y - 12, 30, (255, 190, 110)))
            target.blit(surface(art.night(art.SCREEN, lights, self.dark)), (0, 0))
        self._talk(target)

    def _talk(self, target):
        hero, genome = self.hero, self.genome
        arms, kind = COUNT[genome.arms], genome.weapons[0]
        lines = [
            (f"{arms} ARMS, THEY SAY.", WEAPON_HINT[kind]),
            (HORN_HINT[genome.horns], ELEMENT_HINT[genome.element]),
        ]
        for (x, y), words in zip(SENTRIES, lines):
            if abs(hero.x - x) < 42 and abs(hero.y - y) < 34:
                center(target, card(words, "#f6ad3d"), x, y - 74)
                return
        if hero.x < 84:
            center(target, card(("LANTERNFORD", "WASD OR ARROWS TO WALK", "J ATTACK   K ROLL",
                                 "SOMETHING WAITS EAST OF THE BRIDGE"), "#f6ad3d"), 192, 176)


class Arena:
    def __init__(self, seed, hero_view):
        self.view = hero_view
        self.duel = Duel(seed)
        self.genome = self.duel.genome
        palette = self.genome.palette
        self.color = palette["glow"]
        self.glow = {k: pygame.Color(palette[f"glow{k}"]) for k in ("", ".shadow", ".highlight")}
        self.rgb = tuple(self.glow[".shadow"])[:3]
        ground, props = art.arena(self.genome)
        self.ground = surface(ground)
        self.props = [(baseline, origin, surface(image)) for baseline, origin, image in props]
        self.hearts = [surface(art.heart(full)) for full in (False, True)]
        self.time = 0.0
        self.ended = 0.0
        self.shake = 0.0
        self.pause = 0.0
        self.sparks = []
        self.trail = []
        self.pose = None
        rng = Random(7)
        noise = Image.new("L", SIZE)
        noise.putdata([rng.randrange(1, 255) for _ in range(SIZE[0] * SIZE[1])])
        # Double the grain so the boss breaks up in visible chunks.
        self.noise = noise.resize((SIZE[0] // 2, SIZE[1] // 2), 0).resize(SIZE, 0)
        self.boss_key = self.boss_image = None

    def step(self, controls):
        self.time += DT
        self.shake = max(0, self.shake - DT)
        for spark in self.sparks:
            spark[0] += spark[2] * DT
            spark[1] += spark[3] * DT
            spark[3] += 90 * DT
            spark[4] -= DT
        self.sparks = [spark for spark in self.sparks if spark[4] > 0]
        if self.time < RISE:
            if int(self.time * 60) % 3 == 0:
                boss = self.duel.boss
                self._burst(boss.x + randrange(-30, 31), boss.y, 2, 40)
            self.shake = max(self.shake, 0.05)
            return
        if self.pause > 0:
            # A few frozen frames give each hit some weight.
            self.pause -= DT
            return
        duel = self.duel
        duel.step(controls)
        if duel.over:
            self.ended += DT
            if duel.over == "won" and self.ended < 1.6 and int(self.ended * 60) % 2 == 0:
                self._burst(duel.boss.x + randrange(-35, 36), duel.boss.y - randrange(100), 3, 70)
        self.trail = [*self.trail, (duel.hero.x, duel.hero.y)][-9:] if duel.hero.rolling else []
        for name, x, y in duel.events:
            match name:
                case "hit":
                    self._burst(x, y, 9, 90)
                    self.pause = 0.045
                case "slam":
                    self._burst(x, y, 8, 70)
                    self.shake = max(self.shake, 0.14)
                case "bolt":
                    self._burst(x, y - 8, 7, 60)
                case "hurt":
                    self.shake, self.pause = 0.22, 0.08
                case "won" | "lost":
                    self.shake, self.pause = 0.5, 0.25

    def _burst(self, x, y, count, speed):
        for _ in range(count):
            a = tau * randrange(360) / 360
            v = speed * randrange(40, 101) / 100
            self.sparks.append([x, y, v * cos(a), v * sin(a) * 0.7 - speed * 0.4,
                                randrange(20, 50) / 100])

    def draw(self, target):
        duel, hero, boss = self.duel, self.duel.hero, self.duel.boss
        target.blit(self.ground, (0, 0))
        ground = pygame.Surface(target.get_size(), pygame.SRCALPHA)
        self._hazards(ground)
        self._shadow(ground)
        target.blit(ground, (0, 0))

        items = [(baseline, lambda o=origin, i=image: target.blit(i, o))
                 for baseline, origin, image in self.props]
        items.append((boss.y, lambda: self._boss(target)))
        items.append((hero.y, lambda: self.view.draw(target, hero, self.trail[::3])))
        for _, paint in sorted(items, key=lambda item: item[0]):
            paint()

        dawn = max(0, 1 - max(0, self.ended - 1) / 3) if duel.over == "won" else 1
        lights = [(x * TILE + 8, y * TILE - 6, 26, self.rgb) for x, y in art.STONES]
        lights.append((hero.x, hero.y - 12, 44, (255, 190, 110)))
        if boss.hp > 0:
            lights.append((boss.x, boss.y - 52, 105 + 5 * sin(self.time * 5), self.rgb))
        lights += [(s.x, s.y - 9, 18, self.rgb) for s in duel.shots]
        lights += [(p.x, p.y, 20, self.rgb) for p in duel.patches]
        # Danger lights itself, so the markers stay readable in the dark.
        lights += [(s.x, s.y, s.radius + 16, self.rgb) for s in duel.strikes if s.radius]
        for ax, ay, bx, by in self._lanes():
            lights += [(ax + (bx - ax) * k / 4, ay + (by - ay) * k / 4, 34, self.rgb)
                       for k in range(5)]
        if dawn:
            target.blit(surface(art.night(art.SCREEN, lights, dawn)), (0, 0))
        self._lights(target)
        if self.shake:
            copy = target.copy()
            target.blit(copy, (randrange(-2, 3), randrange(-2, 3)))
        self._hud(target)

    def _lanes(self):
        duel, boss = self.duel, self.duel.boss
        lanes = [(s.ox, s.oy, s.x, s.y) for s in duel.strikes if s.kind == "blade" and not s.done]
        if duel.lane and not boss.stunned:
            lanes.append((boss.x, boss.y, duel.lane.x, duel.lane.y))
        return lanes

    def _ellipse(self, target, color, x, y, r, width=0):
        box = pygame.Rect(0, 0, round(2 * r), round(2 * r * SQUASH))
        box.center = round(x), round(y)
        if box.width > 1 and box.height > 1:
            pygame.draw.ellipse(target, color, box, width)

    def _hazards(self, target):
        duel, dim, lit = self.duel, self.glow[".shadow"], self.glow[""]
        for patch in duel.patches:
            wobble = sin(self.time * 9 + patch.x)
            fade = min(1, patch.life)
            self._ellipse(target, (*dim[:3], round(190 * fade)), patch.x, patch.y, patch.r + wobble)
            self._ellipse(target, (*lit[:3], round(220 * fade)), patch.x, patch.y, patch.r * 0.55)
        for s in duel.strikes:
            if s.kind == "orb" or s.done:
                continue
            t = s.clock / s.windup
            if s.kind == "blade":
                self._lane(target, s.ox, s.oy, s.x, s.y, s.radius, t)
            else:
                self._ellipse(target, (*dim[:3], 130), s.x, s.y, s.radius)
                self._ellipse(target, (*lit[:3], 190), s.x, s.y, s.radius * t)
                self._ellipse(target, lit, s.x, s.y, s.radius, 1)
        if duel.lane and not duel.boss.stunned:
            lane, boss = duel.lane, duel.boss
            self._lane(target, boss.x, boss.y, lane.x, lane.y, boss.width,
                       min(1, lane.clock / lane.windup))
        for wave in duel.waves:
            self._ellipse(target, dim, wave.x, wave.y, wave.r + 2, 4)
            self._ellipse(target, self.glow[".highlight"], wave.x, wave.y, wave.r, 1)

    def _lane(self, target, ax, ay, bx, by, radius, t):
        """Draw a rounded path on the squashed ground, filling along its length."""
        dx, dy = bx - ax, (by - ay) / SQUASH
        size = max(1, (dx * dx + dy * dy) ** 0.5)
        nx, ny = -dy / size * radius, dx / size * radius * SQUASH
        dim, lit = self.glow[".shadow"], self.glow[""]
        for end, color in ((1, (*dim[:3], 110)), (t, (*lit[:3], 165))):
            ex, ey = ax + (bx - ax) * end, ay + (by - ay) * end
            pygame.draw.polygon(target, color, [(ax + nx, ay + ny), (ex + nx, ey + ny),
                                                (ex - nx, ey - ny), (ax - nx, ay - ny)])
        for side in (-1, 1):
            pygame.draw.line(target, lit, (ax + nx * side, ay + ny * side),
                             (bx + nx * side, by + ny * side))

    def _shadow(self, target):
        boss = self.duel.boss
        if boss.hp > 0:
            grow = min(1, self.time / RISE)
            self._ellipse(target, (16, 14, 34, 110), boss.x, boss.y, (boss.width + 12) * grow)

    def _boss(self, target):
        duel, boss = self.duel, self.duel.boss
        gone = min(1, self.ended / 1.5) if boss.hp <= 0 else 0
        if gone == 1:
            return
        tick = int(self.time * (12 if boss.raging else 8))
        # Redraw at 20 poses a second. Holding poses keeps the pixel art crisp.
        key = tick, int(self.time * 20), boss.stare, bool(boss.flash), gone
        if key != self.boss_key:
            self.boss_key = key
            image = draw(self.genome, tick, duel.arms(tick), stare=boss.stare).render()
            if gone:
                keep = self.noise.point(lambda v: 255 if v > gone * 255 else 0)
                image.putalpha(ImageChops.multiply(image.getchannel("A"), keep))
            self.boss_image = surface(image)
            if boss.flash:
                self.boss_image.fill((70, 70, 70), special_flags=pygame.BLEND_RGB_ADD)
        rise = min(1, self.time / (RISE - 0.5))
        sunk = round((1 - rise * rise * (3 - 2 * rise)) * 150)
        x, y = round(boss.x) - FEET[0], round(boss.y) - FEET[1]
        # During the entrance, hide whatever is still below the ground.
        area = (0, 0, SIZE[0], FEET[1] + 4 - sunk) if sunk else None
        target.blit(self.boss_image, (x, y + sunk), area)

    def _lights(self, target):
        """Shots and sparks glow, so they go on top of the night."""
        dim, lit, hot = (self.glow[k] for k in (".shadow", "", ".highlight"))
        for shot in self.duel.shots:
            x, y = round(shot.x), round(shot.y) - 9
            pygame.draw.circle(target, art.INK, (x, y), 5)
            pygame.draw.circle(target, dim, (x, y), 4)
            pygame.draw.circle(target, lit, (x, y), 3)
            target.fill(hot, (x - 1, y - 1, 2, 2))
        for s in self.duel.strikes:
            if s.arm is None and s.done:
                self._pillar(target, s.x, s.y)
        for x, y, _, _, life in self.sparks:
            target.fill(hot if life > 0.25 else lit if life > 0.12 else dim,
                        (round(x), round(y), 2, 2))

    def _pillar(self, target, x, y):
        """Lightning for storms, erupting bone for spiked bosses."""
        x, y = round(x), round(y)
        if self.genome.horns == "spike" and self.genome.element != "storm":
            for dx, h in ((-7, 14), (7, 16), (0, 27)):
                points = [(x + dx - 4, y + 2), (x + dx, y - h), (x + dx + 4, y + 2)]
                pygame.draw.polygon(target, "#ffe5ae", points)
                pygame.draw.polygon(target, art.INK, points, 1)
            return
        points = [(x + randrange(-7, 8) * (k > 0), y - 24 * k) for k in range(y // 24 + 2)]
        pygame.draw.lines(target, self.glow[""], False, points, 5)
        pygame.draw.lines(target, self.glow[".highlight"], False, points, 2)

    def _hud(self, target):
        duel, boss, genome = self.duel, self.duel.boss, self.genome
        for i in range(HERO_HP):
            target.blit(self.hearts[i < duel.hero.hp], (6 + 12 * i, 6))
        if self.time > RISE and boss.hp > 0:
            width = 200
            x, y = (target.get_width() - width) // 2, 228
            target.fill(art.INK, (x - 1, y - 1, width + 2, 7))
            target.fill("#3b3050", (x, y, width, 5))
            left = round(width * boss.hp / boss.max_hp)
            target.fill(self.glow[".shadow"], (x, y, left, 5))
            target.fill(self.glow[""], (x, y, left, 2))
            target.fill(art.INK, (x + width // 2, y, 1, 5))
            center(target, label(f"{genome.name}, {genome.title}", self.color), 192, y - 10)
        if 0.5 < self.time < RISE + 0.6:
            center(target, card((genome.name, genome.title), self.color), 192, 196)
        if duel.over == "won" and self.ended > 2:
            center(target, card(("DAWN", f"{genome.name} IS UNMADE IN {duel.time:.0f} SECONDS",
                                 "N NEXT SEED   R FIGHT AGAIN"), "#f6ad3d"), 192, 20)
        if duel.over == "lost" and self.ended > 1:
            center(target, card(("THE LANTERN GOES OUT", "R TRY AGAIN   N NEXT SEED"), "#ff7950"),
                   192, 20)


class Game:
    def __init__(self, seed):
        self.view = HeroView()
        self.load(seed)

    def load(self, seed):
        self.seed = seed
        self.genome = Genome.roll(seed)
        self.scene = Village(seed, self.genome, self.view)
        self.fade, self.next = FADE, None

    def go(self, action):
        if not self.next:
            self.next, self.fade = action, FADE

    def fight(self):
        self.scene = Arena(self.seed, self.view)

    def step(self, controls):
        self.fade = max(0, self.fade - DT)
        if self.next:
            if not self.fade:
                action, self.next = self.next, None
                action()
                self.fade = FADE
            return
        if self.scene.step(controls) and isinstance(self.scene, Village):
            self.go(self.fight)

    def key(self, key):
        if key == pygame.K_n:
            self.go(lambda: self.load(self.seed + 1))
        if key == pygame.K_r and isinstance(self.scene, Arena):
            self.go(self.fight)

    def draw(self, target):
        self.scene.draw(target)
        if self.fade:
            level = self.fade / FADE
            veil = pygame.Surface(target.get_size())
            veil.fill(art.INK)
            veil.set_alpha(round(255 * (1 - level if self.next else level)))
            target.blit(veil, (0, 0))


def controls(keys, pressed):
    def held(*names):
        return any(keys[name] for name in names)

    return Controls(
        x=held(pygame.K_d, pygame.K_RIGHT) - held(pygame.K_a, pygame.K_LEFT),
        y=held(pygame.K_s, pygame.K_DOWN) - held(pygame.K_w, pygame.K_UP),
        attack=held(pygame.K_j, pygame.K_SPACE) or bool(pressed & {pygame.K_j, pygame.K_SPACE}),
        dodge=bool(pressed & {pygame.K_k, pygame.K_LSHIFT, pygame.K_RSHIFT}),
    )


def play(seed, scale=3, *, arena=False, demo=False):
    pygame.init()
    window = pygame.display.set_mode([side * scale for side in art.SCREEN])
    clock = pygame.time.Clock()
    canvas = pygame.Surface(art.SCREEN)
    game = Game(seed)
    if arena:
        game.fight()
    pending, pressed = 0.0, set()
    while True:
        pygame.display.set_caption(f"Lanternfall, seed {game.seed}")
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return pygame.quit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return pygame.quit()
                pressed.add(event.key)
                game.key(event.key)
        # Fixed steps keep the rules identical at any frame rate.
        pending = min(0.1, pending + clock.tick(60) / 1000)
        while pending >= DT:
            fighting = isinstance(game.scene, Arena)
            auto = demo and fighting
            game.step(bot(game.scene.duel) if auto else controls(pygame.key.get_pressed(), pressed))
            pressed.clear()
            pending -= DT
        game.draw(canvas)
        pygame.transform.scale(canvas, window.get_size(), window)
        pygame.display.flip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=23, help="grows the woods and the boss")
    parser.add_argument("--scale", type=int, default=3, help="integer window zoom")
    parser.add_argument("--arena", action="store_true", help="skip straight to the fight")
    parser.add_argument("--demo", action="store_true", help="let the bot fight for you")
    options = parser.parse_args()
    play(options.seed, options.scale, arena=options.arena or options.demo, demo=options.demo)


if __name__ == "__main__":
    main()
