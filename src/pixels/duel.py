"""Real-time combat for one knight in the Meridian Vault. Times are in seconds."""
from dataclasses import dataclass
from math import hypot

from .raid_room import ARENA, BOSS

HEALTH = 48
REACH = (*BOSS, 104, 68)
DASH_CD = 1.25
SWING = .48
PATTERN = ("slam", "shelter", "slam", "rifts", "shelter", "rifts")


def inside(x, y, ellipse):
    cx, cy, w, h = ellipse
    return ((x-cx)/w)**2 + ((y-cy)/h)**2 <= 1


def constrain(x, y):
    # Intersect a horizontal line through the boots with the octagonal floor.
    y = min(411, max(264, y))
    edges = [a + (c-a)*(y-b)/(d-b)
             for (a,b),(c,d) in zip(ARENA, ARENA[1:] + ARENA[:1])
             if min(b,d) <= y < max(b,d)]
    return max(min(edges)+12, min(max(edges)-12, x)), y


@dataclass
class Cast:
    kind: str
    duration: float
    zones: list
    age: float = 0

    def dangerous(self, x, y):
        marked = any(inside(x, y, zone) for zone in self.zones)
        return not marked if self.kind == "shelter" else marked


class Duel:
    def __init__(self):
        self.x, self.y = 384, 382
        self.facing = 1
        self.hp, self.boss, self.flasks = 100, HEALTH, 2
        self.time = self.dash = self.cooldown = self.swing = 0
        self.hit = self.hurt = self.heal = self.end_time = 0
        self.velocity = (0, 0)
        self.moving = False
        self.rest = 1.6
        self.cast = None
        self.turn = 0
        self.state = "ready"

    @property
    def phase_two(self):
        return self.boss <= HEALTH // 2

    @property
    def in_range(self):
        return inside(self.x, self.y, REACH)

    def windup(self):
        kind = PATTERN[self.turn % len(PATTERN)]
        self.turn += 1
        if kind == "shelter":
            # The nearer half always offers a reachable refuge.
            x = 232 if self.x < BOSS[0] else 536
            zones = [(x, 341, 69, 44)]
            duration = 1.7
        elif kind == "rifts":
            zones = [(x, y, 122, 65) for x,y in
                     [(202,330), (384,295), (566,330)]]
            duration = 1.3
        else:
            zones = [(round(self.x), round(self.y), 102, 60)]
            duration = 1.12
        self.cast = Cast(kind, duration * (.82 if self.phase_two else 1), zones)

    def step(self, dt, direction=(0, 0), attack=False, dash=False, drink=False):
        """Advance a small step and return audio cues for the renderer."""
        if self.state != "fight":
            if self.state in ("won", "lost"):
                self.end_time += dt
            return []
        sounds = []
        self.time += dt
        for name in ("hit", "hurt", "heal", "cooldown", "dash"):
            setattr(self, name, max(0, getattr(self, name)-dt))
        dx, dy = direction
        length = hypot(dx, dy)
        if length:
            dx, dy = dx/length, dy/length
        if dash and not self.cooldown:
            self.velocity = (dx, dy) if length else (self.facing, 0)
            self.cooldown, self.dash, self.swing = DASH_CD, .24, 0
            sounds.append("dash")
        if self.dash:
            dx, dy = self.velocity
        speed = 460 if self.dash else 172
        self.moving = bool(dx or dy)
        self.x, self.y = constrain(self.x+dx*speed*dt, self.y+dy*speed*dt)
        self.facing = 1 if self.x <= BOSS[0] else -1
        if drink and self.flasks and self.hp < 100:
            self.hp = min(100, self.hp+45)
            self.flasks -= 1
            self.heal = .55
            sounds.append("heal")

        if attack and not self.dash and not self.swing:
            self.swing = SWING
        if self.swing > .26 >= self.swing-dt:
            if self.in_range:
                self.boss -= 1
                self.hit = .13
                sounds.append("hit")
            else:
                sounds.append("miss")
        self.swing = max(0, self.swing-dt)
        if self.boss == 0:
            self.state = "won"
            self.cast = None
            return sounds + ["won"]

        if self.cast is None:
            self.rest -= dt
            if self.rest <= 0:
                self.windup()
                sounds.append("warn")
        else:
            c = self.cast
            c.age += dt
            if c.age-dt < c.duration <= c.age:
                sounds.append("blast")
                if not self.dash and c.dangerous(self.x, self.y):
                    self.hp = max(0, self.hp-(36 if self.phase_two else 28))
                    self.hurt = .35
                    if self.hp == 0:
                        self.state = "lost"
                        sounds.append("lost")
            if c.age >= c.duration+.45:
                self.cast = None
                self.rest = .68 if self.phase_two else 1.15
        return sounds
