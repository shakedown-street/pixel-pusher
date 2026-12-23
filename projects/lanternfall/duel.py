"""Boss fight rules, without any drawing. The view reads this state each frame.

Everything the boss can do follows from its Genome: each arm is a swing, weapon
length is reach, legs set the pace, eyes fire volleys and horns pick the signature
move. Ground distances shrink vertically by SQUASH to match the camera.
"""

from dataclasses import dataclass
from math import atan2, cos, hypot, pi, sin, tau
from random import Random

from projects.lanternfall.boss import LENGTH, Genome, blend, raised, rest, strike

DT = 1 / 60
SQUASH = 0.62
CENTER = (192, 142)
RING = (162, 84)
HEADROOM = 134  # Keep the tallest horns on screen.

HERO_HP = 6
WALK, ROLL = 82, 215
SWING_TIME, SWING_HIT = 0.42, 0.21
ROLL_TIME, ROLL_WAIT = 0.30, 0.28
MERCY = 1.1

WINDUP = {"claw": 0.62, "blade": 0.78, "hammer": 0.95, "orb": 0.7}
STAGGER = {"claw": 0.34, "blade": 0.44, "hammer": 0.62, "orb": 0.5}
LAND, RETURN = 0.16, 0.26
REACH = {kind: 48 + length for kind, length in LENGTH.items()}
PACE = {"spider": 46, "robe": 34, "trunk": 24}
HEALTH = {"spider": 30, "robe": 32, "trunk": 38}


def ground(ax, ay, bx, by):
    return hypot(bx - ax, (by - ay) / SQUASH)


@dataclass
class Controls:
    x: float = 0
    y: float = 0
    attack: bool = False
    dodge: bool = False


@dataclass
class Hero:
    x: float
    y: float
    hp: int = HERO_HP
    face: int = 1
    state: str = "idle"
    clock: float = 0
    mercy: float = 0
    chill: float = 0
    rest: float = 0
    vx: float = 0
    vy: float = 0

    def enter(self, state):
        self.state, self.clock = state, 0

    @property
    def rolling(self):
        return self.state == "roll"

    def move(self, controls, dt):
        """Shared by the village and the arena. Returns True as a swing lands."""
        self.clock += dt
        self.mercy = max(0, self.mercy - dt)
        self.chill = max(0, self.chill - dt)
        self.rest = max(0, self.rest - dt)
        if self.state == "death":
            self.vx = self.vy = 0
            return False
        size = max(1, hypot(controls.x, controls.y))
        dx, dy = controls.x / size, controls.y / size
        landed = False
        if self.state == "attack":
            landed = self.clock - dt < SWING_HIT <= self.clock
            if self.clock >= SWING_TIME:
                self.enter("idle")
        elif self.state == "roll" and self.clock >= ROLL_TIME:
            self.rest = ROLL_WAIT
            self.enter("idle")
        if self.state in ("idle", "walk"):
            if dx:
                self.face = 1 if dx > 0 else -1
            if controls.dodge and not self.rest:
                self.enter("roll")
                if not (dx or dy):
                    dx = self.face
                self.vx, self.vy = dx * ROLL, dy * ROLL * SQUASH
            elif controls.attack:
                self.enter("attack")
            elif (state := "walk" if dx or dy else "idle") != self.state:
                self.enter(state)
        if self.state != "roll":
            speed = WALK * (0.55 if self.chill else 1) * (0.35 if self.state == "attack" else 1)
            self.vx, self.vy = dx * speed, dy * speed * 0.8
        self.x += self.vx * dt
        self.y += self.vy * dt
        return landed


@dataclass
class Strike:
    """One telegraphed hit. arm is None for lightning, which has no weapon."""

    arm: int | None
    kind: str
    x: float
    y: float
    ox: float
    oy: float
    windup: float
    clock: float = 0
    done: bool = False

    @property
    def radius(self):
        return {"claw": 14, "blade": 8, "hammer": 21, "bolt": 13, "orb": 0}[self.kind]

    def covers(self, x, y, margin=3):
        if self.kind == "orb":
            return False
        if self.kind != "blade":
            return ground(self.x, self.y, x, y) <= self.radius + margin
        return _beside(self.ox, self.oy, self.x, self.y, x, y) <= self.radius + margin


@dataclass
class Shot:
    x: float
    y: float
    vx: float
    vy: float
    life: float = 3.2


@dataclass
class Wave:
    x: float
    y: float
    r: float = 8
    limit: float = 54


@dataclass
class Patch:
    x: float
    y: float
    r: float = 11
    life: float = 2.6


@dataclass
class Lane:
    """The marked path of a charge."""

    x: float
    y: float
    windup: float
    clock: float = 0


def _beside(ax, ay, bx, by, x, y):
    """Ground distance from a point to a segment."""
    ay, by, y = ay / SQUASH, by / SQUASH, y / SQUASH
    dx, dy = bx - ax, by - ay
    t = ((x - ax) * dx + (y - ay) * dy) / max(1, dx * dx + dy * dy)
    t = min(1, max(0, t))
    return hypot(ax + dx * t - x, ay + dy * t - y)


class Boss:
    def __init__(self, genome):
        self.genome = genome
        self.x, self.y = float(CENTER[0]), float(HEADROOM)
        self.max_hp = self.hp = HEALTH[genome.lower] + 3 * (genome.girth // 4)
        self.width = 25 + genome.girth
        self.flash = 0.0
        self.stare = False
        self.dashing = False
        self.stunned = False
        self.halo = genome.horns == "halo"

    @property
    def raging(self):
        return self.hp * 2 <= self.max_hp

    @property
    def tempo(self):
        return 1.22 if self.raging else 1


class Duel:
    """Advance with step(). The same seed and controls always replay exactly."""

    def __init__(self, seed: int):
        self.genome = Genome.roll(seed)
        self.rng = Random(f"duel-{seed}")
        self.hero = Hero(CENTER[0] - 118, CENTER[1] + 16)
        self.boss = Boss(self.genome)
        self.time = 0.0
        self.strikes: list[Strike] = []
        self.shots: list[Shot] = []
        self.waves: list[Wave] = []
        self.patches: list[Patch] = []
        self.lane: Lane | None = None
        self.events: list[tuple[str, float, float]] = []
        self._script = self._mind()
        self._wait = 0.8

    @property
    def over(self):
        return "won" if self.boss.hp <= 0 else "lost" if self.hero.hp <= 0 else None

    def step(self, controls, dt=DT):
        self.events.clear()
        self.time += dt
        hero, boss = self.hero, self.boss
        landed = hero.move(controls, dt)
        boss.flash = max(0, boss.flash - dt)
        if self.over:
            self._confine()
            return
        if landed:
            self._hero_hit()
        self._wait -= dt
        while self._wait <= 0 and not self.over:
            self._wait += next(self._script)
        if self.genome.element == "void" and any(not s.done for s in self.strikes):
            gap = max(1, hypot(boss.x - hero.x, boss.y - hero.y))
            hero.x += (boss.x - hero.x) / gap * 24 * dt
            hero.y += (boss.y - hero.y) / gap * 24 * SQUASH * dt
        self._confine()
        self._hazards(dt)
        if self.over:
            self.strikes.clear()
            self.shots.clear()
            self.waves.clear()
            self.lane = None
            boss.stare = boss.dashing = False

    # Hero
    def _hero_hit(self):
        hero, boss = self.hero, self.boss
        x, y = hero.x + hero.face * 9, hero.y
        if ((x - boss.x) / (boss.width + 20)) ** 2 + ((y - boss.y) / 27) ** 2 > 1:
            self.events.append(("whiff", x + hero.face * 12, y - 10))
            return
        boss.hp -= 2 if boss.stunned else 1
        boss.flash = 0.09
        self.events.append(("hit", x + hero.face * 14, y - 14))
        if boss.hp <= 0:
            self.events.append(("won", boss.x, boss.y))

    def _hurt(self, x, y):
        hero = self.hero
        if hero.mercy or hero.rolling or self.over:
            return
        hero.hp -= 1
        hero.mercy = MERCY
        if self.genome.element == "frost":
            hero.chill = 2.2
        gap = max(1, hypot(hero.x - x, hero.y - y))
        hero.x += (hero.x - x) / gap * 9
        hero.y += (hero.y - y) / gap * 6
        self.events.append(("hurt", hero.x, hero.y - 12))
        if not hero.hp:
            hero.enter("death")
            self.events.append(("lost", hero.x, hero.y))

    def _confine(self):
        hero, boss = self.hero, self.boss
        # The boss is solid on the ground, except while charging through.
        if boss.hp > 0 and not boss.dashing:
            dx, dy = (hero.x - boss.x) / boss.width, (hero.y - boss.y) / 11
            size = hypot(dx, dy)
            if size < 1:
                dx, dy = (dx / size, dy / size) if size else (0, 1)
                hero.x, hero.y = boss.x + dx * boss.width, boss.y + dy * 11
        for body, inset in ((hero, 6), (boss, 34)):
            rx, ry = RING[0] - inset, RING[1] - inset * SQUASH
            dx, dy = (body.x - CENTER[0]) / rx, (body.y - CENTER[1]) / ry
            size = hypot(dx, dy)
            if size > 1:
                body.x, body.y = CENTER[0] + dx / size * rx, CENTER[1] + dy / size * ry
        boss.y = max(boss.y, HEADROOM)

    # Boss choreography. Each yield is a delay in seconds.
    def _mind(self):
        genome = self.genome
        signature = {"ram": "charge", "antler": "charge", "halo": "nova", "spike": "spikes"}
        moves = ["swings", "swings", "volley", signature[genome.horns]]
        last = None
        while True:
            yield from self._approach()
            last = self.rng.choice([m for m in moves if m != last or m == "swings"])
            yield from getattr(self, f"_{last}")()
            yield 0.95 / self.boss.tempo

    def _approach(self):
        boss, hero = self.boss, self.hero
        speed = PACE[self.genome.lower]
        orbit = self.rng.choice((-1, 1)) if self.genome.lower == "robe" else 0
        close = 34 + boss.width // 2
        for _ in range(self.rng.randint(35, 85)):
            gap = ground(boss.x, boss.y, hero.x, hero.y)
            dx, dy = (hero.x - boss.x) / max(1, gap), (hero.y - boss.y) / max(1, gap)
            pull = speed * boss.tempo * (1 if gap > close else 0)
            boss.x += (dx * pull - dy * orbit * 22) * DT
            boss.y += (dy * pull + dx * orbit * 22 * SQUASH) * DT
            yield DT

    def _swings(self):
        """Every arm attacks once, starting on the hero's side."""
        genome, boss, hero = self.genome, self.boss, self.hero
        near = 1 if hero.x > boss.x else 0
        order = sorted(range(genome.arms), key=lambda i: (i // 2, i % 2 != near))
        for n, i in enumerate(order):
            kind = genome.weapons[i // 2]
            windup = WINDUP[kind] / boss.tempo
            # Alternate swings lead the hero, so running one way is not enough.
            lead = windup * 0.6 if n % 2 and not hero.rolling else 0
            x, y = hero.x + hero.vx * lead, hero.y + hero.vy * lead
            gap = max(1, ground(boss.x, boss.y, x, y))
            scale = REACH[kind] / gap if kind == "blade" else min(1, REACH[kind] / gap)
            x, y = boss.x + (x - boss.x) * scale, boss.y + (y - boss.y) * scale
            self.strikes.append(Strike(i, kind, x, y, boss.x, boss.y, windup))
            yield STAGGER[kind] / boss.tempo
        yield max(WINDUP[k] for k in genome.weapons) / boss.tempo

    def _volley(self):
        boss, hero = self.boss, self.hero
        boss.stare = True
        self.events.append(("stare", boss.x, boss.y - 95))
        yield 0.7 / boss.tempo
        for _ in range(3 if boss.raging else 2):
            self._fan(boss.x, boss.y, self.genome.eyes, 0.3)
            yield 0.45
        boss.stare = False

    def _charge(self):
        boss, hero = self.boss, self.hero
        gap = max(1, ground(boss.x, boss.y, hero.x, hero.y))
        x = boss.x + (hero.x - boss.x) / gap * 150
        y = boss.y + (hero.y - boss.y) / gap * 150
        self.lane = Lane(x, y, 0.85 / boss.tempo)
        yield self.lane.windup
        boss.dashing = True
        distance = max(1, hypot(x - boss.x, y - boss.y))
        dx, dy = (x - boss.x) / distance, (y - boss.y) / distance
        for k in range(round(150 / 270 / DT)):
            boss.x += dx * distance / 150 * 270 * DT
            boss.y += dy * distance / 150 * 270 * DT
            if ground(boss.x, boss.y, hero.x, hero.y) < boss.width + 3:
                self._hurt(boss.x, boss.y)
            if self.genome.element == "ember" and k % 7 == 0:
                self.patches.append(Patch(boss.x, boss.y))
            yield DT
        boss.dashing = False
        self.lane = None
        self.events.append(("slam", boss.x, boss.y))
        boss.stunned = True
        yield 1.3
        boss.stunned = False

    def _nova(self):
        """A ring of light with one gap to slip through."""
        boss = self.boss
        boss.stare = True
        self.events.append(("stare", boss.x, boss.y - 104))
        yield 0.9 / boss.tempo
        for _ in range(2 if boss.raging else 1):
            gap = self.rng.randrange(20)
            for k in range(20):
                if (k - gap) % 20 > 3:
                    self._shoot(boss.x, boss.y, tau * k / 20, 62)
            yield 0.8
        boss.stare = False

    def _spikes(self):
        """Bones erupt in a line toward the hero."""
        boss, hero = self.boss, self.hero
        angle = atan2((hero.y - boss.y) / SQUASH, hero.x - boss.x)
        spread = (-0.5, 0, 0.5) if boss.raging else (0,)
        for k in range(1, 6):
            for turn in spread:
                r = boss.width + 25 * k - 10
                x = boss.x + r * cos(angle + turn)
                y = boss.y + r * sin(angle + turn) * SQUASH
                self.strikes.append(Strike(None, "bolt", x, y, x, y, 0.75))
            yield 0.13
        yield 0.7

    def _fan(self, x, y, count, spread):
        aim = atan2((self.hero.y - y) / SQUASH, self.hero.x - x)
        for k in range(count):
            self._shoot(x, y, aim + (k - (count - 1) / 2) * spread, 92)

    def _shoot(self, x, y, angle, speed):
        self.shots.append(Shot(x, y, speed * cos(angle), speed * sin(angle) * SQUASH))

    # Everything on the ground that can hurt
    def _hazards(self, dt):
        hero, element = self.hero, self.genome.element
        if self.lane:
            self.lane.clock += dt
        for s in list(self.strikes):
            s.clock += dt
            if not s.done and s.clock >= s.windup:
                s.done = True
                self._land(s)
            if s.clock >= s.windup + LAND + (RETURN if s.arm is not None else 0):
                self.strikes.remove(s)
        for shot in self.shots:
            if element == "venom" and shot.life > 1.6:
                turn = atan2((hero.y - shot.y) / SQUASH, hero.x - shot.x) - atan2(
                    shot.vy / SQUASH, shot.vx)
                turn = max(-0.8 * dt, min(0.8 * dt, (turn + pi) % tau - pi))
                vx, vy = shot.vx, shot.vy / SQUASH
                shot.vx = vx * cos(turn) - vy * sin(turn)
                shot.vy = (vx * sin(turn) + vy * cos(turn)) * SQUASH
            shot.x += shot.vx * dt
            shot.y += shot.vy * dt
            shot.life -= dt
            if ground(shot.x, shot.y, hero.x, hero.y) < 8 and not hero.rolling:
                self._hurt(shot.x, shot.y)
                shot.life = 0
        for wave in self.waves:
            wave.r += 88 * dt
            if abs(ground(wave.x, wave.y, hero.x, hero.y) - wave.r) < 4:
                self._hurt(wave.x, wave.y)
        for patch in self.patches:
            patch.life -= dt
            if ground(patch.x, patch.y, hero.x, hero.y) < patch.r:
                self._hurt(patch.x, patch.y)
        self.shots = [s for s in self.shots if s.life > 0]
        self.waves = [w for w in self.waves if w.r < w.limit]
        self.patches = [p for p in self.patches if p.life > 0]

    def _land(self, s):
        hero, element = self.hero, self.genome.element
        if s.kind == "orb":
            self.events.append(("cast", s.x, s.y))
            self._fan(self.boss.x + (18 if s.arm % 2 else -18), self.boss.y, 3, 0.42)
            return
        self.events.append(("bolt" if s.arm is None else "slam", s.x, s.y))
        if s.covers(hero.x, hero.y):
            self._hurt(s.ox if s.kind == "blade" else s.x, s.y)
        if s.kind == "hammer":
            self.waves.append(Wave(s.x, s.y))
        if s.arm is None:
            return
        if element == "ember":
            self.patches.append(Patch(s.x, s.y))
        if element == "storm":
            self.strikes.append(Strike(None, "bolt", hero.x, hero.y, hero.x, hero.y, 0.8))

    # Poses follow the rules, so what lands on screen is what hits.
    def arms(self, tick):
        poses = [rest(self.genome, i, tick) for i in range(self.genome.arms)]
        for s in self.strikes:
            if s.arm is None:
                continue
            target = round(s.x - self.boss.x), round(s.y - self.boss.y)
            idle = poses[s.arm]
            high = raised(self.genome, s.arm, target)
            t = s.clock / s.windup
            if s.kind == "orb":
                late = max(0, s.clock - s.windup) / (LAND + RETURN)
                poses[s.arm] = blend(idle, high, min(1, t * 1.6) * (1 - late))
            elif t < 0.86:
                poses[s.arm] = blend(idle, high, min(1, t / 0.6))
            elif t < 1:
                poses[s.arm] = blend(high, strike(self.genome, s.arm, target), (t - 0.86) / 0.14)
            else:
                late = max(0, s.clock - s.windup - LAND) / RETURN
                poses[s.arm] = blend(strike(self.genome, s.arm, target), idle, min(1, late))
        return poses


def bot(duel):
    """A plain player for balance tests: leave danger, otherwise close in and swing."""
    hero, boss = duel.hero, duel.boss
    controls = Controls()
    away = [0.0, 0.0]

    def flee(x, y, weight=1.0):
        gap = max(1, hypot(hero.x - x, hero.y - y))
        away[0] += (hero.x - x) / gap * weight
        away[1] += (hero.y - y) / gap * weight

    urgent = False
    for s in duel.strikes:
        if not s.done and s.covers(hero.x, hero.y, 8):
            if s.kind == "blade":
                dx, dy = s.x - s.ox, s.y - s.oy
                side = 1 if dx * (hero.y - s.oy) - dy * (hero.x - s.ox) > 0 else -1
                size = max(1, hypot(dx, dy))
                away[0] -= dy / size * side
                away[1] += dx / size * side
            else:
                flee(s.x, s.y)
            urgent |= s.windup - s.clock < 0.16
    for shot in duel.shots:
        gap = ground(shot.x, shot.y, hero.x, hero.y)
        if gap < 26 and shot.vx * (hero.x - shot.x) + shot.vy * (hero.y - shot.y) > 0:
            away[0] -= shot.vy / 60
            away[1] += shot.vx / 60
            urgent |= gap < 17
    for wave in duel.waves:
        gap = ground(wave.x, wave.y, hero.x, hero.y) - wave.r
        if 0 < gap < 14:
            flee(wave.x, wave.y, -1)
            urgent |= gap < 11
    for patch in duel.patches:
        if ground(patch.x, patch.y, hero.x, hero.y) < patch.r + 6:
            flee(patch.x, patch.y)
    if duel.lane and not boss.stunned:
        if _beside(boss.x, boss.y, duel.lane.x, duel.lane.y, hero.x, hero.y) < boss.width + 8:
            dx, dy = duel.lane.x - boss.x, duel.lane.y - boss.y
            size = max(1, hypot(dx, dy))
            away[0] -= dy / size
            away[1] += dx / size
            urgent |= boss.dashing
    if hypot(*away) > 0.05:
        controls.x, controls.y = away
        controls.dodge = urgent
        return controls
    side = 1 if hero.x > boss.x else -1
    dx, dy = boss.x + side * (boss.width + 10) - hero.x, boss.y + 6 - hero.y
    if hypot(dx, dy) > 6:
        controls.x, controls.y = dx / 10, dy / 10
    elif hero.face == side:
        controls.x = -side
    else:
        controls.attack = True
    return controls
