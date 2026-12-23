"""Seeded boss anatomy. Render a gallery with python -m projects.lanternfall.boss.

A Genome fixes what the boss looks like, and duel.py reads the same genes to
decide how it fights. Coordinates are relative to the feet, with y down.
"""

from dataclasses import dataclass
from functools import lru_cache
from math import atan2, cos, hypot, pi, sin, tau
from pathlib import Path
from random import Random

from pixels import Grid, Palette, Ramp, Sprite, pack, preview

SIZE = (321, 261)
FEET = (160, 180)
BODY = (145, 150)
BODY_FEET = (72, 140)
FRAMES = 8

BONE = Ramp("#986052", "#d5a373", "#ffe5ae")
GOLD = Ramp("#8e4928", "#dc922e", "#ffe184")
ELEMENTS = {
    "ember": {
        "hide": Ramp("#251935", "#403052", "#75618b"),
        "plate": Ramp("#641e3b", "#b03040", "#ff7950"),
        "glow": Ramp("#ff671c", "#ffba48", "#fffde1"),
    },
    "frost": {
        "hide": Ramp("#1c2746", "#33507a", "#6d93b8"),
        "plate": Ramp("#2f4a86", "#5f8fd0", "#c4ecf6"),
        "glow": Ramp("#3f9be0", "#8eeaff", "#f4ffff"),
    },
    "venom": {
        "hide": Ramp("#1d2a2c", "#35503f", "#6c8a55"),
        "plate": Ramp("#4a2a58", "#7b3f86", "#c072b4"),
        "glow": Ramp("#4fae3a", "#a8ea4a", "#f6ffc0"),
    },
    "void": {
        "hide": Ramp("#1b1433", "#35265c", "#6a55a0"),
        "plate": Ramp("#4b1a4e", "#96307c", "#e86aa6"),
        "glow": Ramp("#9a3df0", "#dd86ff", "#fff0ff"),
    },
    "storm": {
        "hide": Ramp("#232a3c", "#434f68", "#8594ad"),
        "plate": Ramp("#234a5c", "#3b8088", "#8fd6bd"),
        "glow": Ramp("#e8a520", "#ffe863", "#fffff0"),
    },
}
# Length is measured from the hand to the tip. It extends the attack reach.
LENGTH = {"claw": 17, "blade": 42, "hammer": 31, "orb": 30}
UPPER, FORE = 25, 25
HORNS = ("ram", "antler", "spike", "halo")
LOWERS = ("robe", "spider", "trunk")
HEADS = ("skull", "visor", "maw")
CHESTS = ("ribs", "plate", "core")
COUNT = {1: "ONE", 2: "TWO", 3: "THREE", 4: "FOUR", 6: "SIX"}
ADJECTIVE = {"ember": "CINDER", "frost": "RIME", "venom": "BLIGHT", "void": "HOLLOW",
             "storm": "THUNDER"}
NOUN = {"claw": "RENDER", "blade": "REAPER", "hammer": "BREAKER", "orb": "SEER"}


@dataclass(frozen=True)
class Genome:
    seed: int
    name: str
    element: str
    hue: int
    weapons: tuple[str, ...]  # One entry per pair of arms.
    horns: str
    eyes: int
    head: str
    lower: str
    chest: str
    girth: int

    @classmethod
    def roll(cls, seed: int) -> "Genome":
        rng = Random(f"boss-{seed}")
        main = rng.choice(list(LENGTH))
        weapons = [main]
        for _ in range(rng.choice((0, 1, 1, 2, 2))):
            weapons.append(rng.choice(list(LENGTH)) if rng.random() < 0.4 else main)
        name = rng.choice(("VOR", "KAL", "MOR", "ZUL", "THA", "OR", "GRI", "SKA", "NYX", "UL"))
        name += rng.choice(("", "A", "GA", "DRA", "VE", "MI", "ZO"))
        name += rng.choice(("THUL", "GOTH", "RAX", "MIR", "KESH", "DUN", "VANE", "ROTH"))
        return cls(
            seed=seed,
            name=name,
            element=rng.choice(list(ELEMENTS)),
            hue=rng.randrange(-12, 13, 4),
            weapons=tuple(weapons),
            horns=rng.choice(HORNS),
            eyes=rng.randint(1, 4),
            head=rng.choice(HEADS),
            lower=rng.choice(LOWERS),
            chest=rng.choice(CHESTS),
            girth=rng.randrange(0, 9, 2),
        )

    @property
    def arms(self) -> int:
        return 2 * len(self.weapons)

    @property
    def title(self) -> str:
        return f"THE {ADJECTIVE[self.element]} {NOUN[self.weapons[0]]}"

    @property
    def palette(self) -> Palette:
        return _palette(self.element, self.hue)


@lru_cache
def _palette(element, hue):
    tinted = Palette(ELEMENTS[element]).hue_shift(hue)
    ramps = {name: tinted.ramp(name) for name in ELEMENTS[element]}
    return Palette({**ramps, "bone": BONE, "gold": GOLD, "ink": "#100e22"})


@dataclass(frozen=True)
class Arm:
    """A hand position and the direction its weapon points, in radians."""

    hand: tuple[int, int]
    angle: float
    behind: bool = False


def shoulder(genome, i):
    pair, side = i // 2, 1 if i % 2 else -1
    return side * (23 + genome.girth - 4 * pair), -73 + 10 * pair


def rest(genome, i, tick=0):
    """Fan the pairs so every weapon has its own space in the silhouette."""
    pair, side = i // 2, 1 if i % 2 else -1
    sway = round(2 * sin(tau * (tick / FRAMES + pair / 3)))
    total = len(genome.weapons)
    # The first pair hangs in front. Later pairs spread out and then upward.
    x, y, angle = [(42, -34, 0.95), (57, -62, -0.25), (47, -99, -1.0)][pair]
    if total == 2 and pair == 1:
        x, y, angle = 54, -84, -0.8
    if genome.weapons[pair] == "orb":
        angle = -1.25 + 0.2 * pair
    x += genome.girth
    return Arm((side * x, y + sway), angle if side > 0 else pi - angle, pair > 0)


def raised(genome, i, target):
    """Draw the weapon up and away from the target before it falls."""
    x, y = shoulder(genome, i)
    side = 1 if i % 2 else -1
    angle = atan2(target[1] + 60, target[0] - x)
    lean = -1.15 if cos(angle) > 0 else 1.15
    return Arm((x + side * 24, y - 26), -pi / 2 - lean * 0.45, i > 1)


def strike(genome, i, target):
    """Solve for the hand that puts this weapon's tip on the target."""
    x, y = shoulder(genome, i)
    tx, ty = target
    angle = atan2(ty - y, tx - x)
    length = LENGTH[genome.weapons[i // 2]]
    hand = round(tx - length * cos(angle)), round(ty - length * sin(angle))
    return Arm(hand, angle, ty < -4)


def blend(a, b, t):
    """Move between poses, turning the weapon through the shorter angle."""
    turn = (b.angle - a.angle + pi) % tau - pi
    hand = tuple(round(u + (v - u) * t) for u, v in zip(a.hand, b.hand))
    return Arm(hand, a.angle + turn * t, a.behind if t < 0.5 else b.behind)


def draw(genome, tick=0, arms=None, *, stare=False):
    """Assemble one frame. Arms default to rest and stretch if out of reach."""
    tick %= FRAMES
    if arms is None:
        arms = [rest(genome, i, tick) for i in range(genome.arms)]
    actor = Sprite(*SIZE).anchor("feet", FEET)
    back = Grid(*SIZE, genome.palette)
    front = Grid(*SIZE, genome.palette)
    bob = _bob(genome, tick)
    for i in reversed(range(genome.arms)):
        _arm(back if arms[i].behind else front, genome, i, arms[i], bob)
    actor.layer("back").paste(back)
    legs, torso, head = _body(genome, tick, stare)
    actor.layer("legs").paste(legs, "feet", pivot=BODY_FEET)
    actor.layer("torso").paste(torso, "feet", pivot=BODY_FEET)
    actor.layer("arms").paste(front)
    actor.layer("head").paste(head, "feet", pivot=BODY_FEET)
    return actor


def _bob(genome, tick):
    depth = 3 if genome.lower == "robe" else 1
    return round(depth * sin(tau * tick / FRAMES))


def _limb(g, points, width, ramp):
    g.stroke(points, "ink", width=width + 4)
    g.stroke(points, f"{ramp}.shadow", width=width + 2)
    g.stroke([(x - 1, y - 1) for x, y in points], ramp, width=max(1, width - 1))
    g.stroke([(x - width // 3, y - width // 3) for x, y in points], f"{ramp}.highlight")


def _inked(g, points, color):
    g.stroke([*points, points[0]], "ink", width=3)
    g.polygon(points, color)


def _arm(g, genome, i, arm, bob):
    fx, fy = FEET
    sx, sy = shoulder(genome, i)
    side = 1 if i % 2 else -1
    a = fx + sx, fy + sy + bob
    b = fx + arm.hand[0], fy + arm.hand[1]
    reach = max(1, hypot(b[0] - a[0], b[1] - a[1]))
    stretch = max(1, reach / (UPPER + FORE - 1))
    upper, fore = UPPER * stretch, FORE * stretch
    along = (upper**2 - fore**2 + reach**2) / (2 * reach)
    out = max(0, upper**2 - along**2) ** 0.5
    ux, uy = (b[0] - a[0]) / reach, (b[1] - a[1]) / reach
    # Of the two elbow solutions, take the one away from the body.
    bend = max((1, -1), key=lambda s: side * -uy * s * out + 0.3 * ux * s * out)
    elbow = round(a[0] + ux * along - uy * out * bend), round(a[1] + uy * along + ux * out * bend)

    _weapon(g, genome.weapons[i // 2], b, arm.angle, side)
    _limb(g, [a, elbow], 7, "hide")
    _limb(g, [elbow, b], 6, "plate")
    # Gilded cuff, elbow spur and glowing knuckles
    dx, dy = b[0] - elbow[0], b[1] - elbow[1]
    size = max(1, hypot(dx, dy))
    nx, ny = dx / size, dy / size
    for d, color in ((9, "gold.shadow"), (8, "gold"), (7, "gold.highlight")):
        x, y = b[0] - nx * d, b[1] - ny * d
        g.stroke([(round(x - ny * 5), round(y + nx * 5)), (round(x + ny * 5), round(y - nx * 5))],
                 color, width=2)
    spur = round(elbow[0] - nx * 11), round(elbow[1] - ny * 11)
    _inked(g, [(elbow[0] - 3, elbow[1] - 2), spur, (elbow[0] + 3, elbow[1] + 2)], "bone")
    g.circle(elbow, 5, "ink")
    g.circle(elbow, 4, "plate.shadow")
    g.circle((elbow[0] - 1, elbow[1] - 1), 3, "plate")
    g.pixel((elbow[0] - 2, elbow[1] - 2), "plate.highlight")
    g.circle(b, 5, "ink")
    g.circle(b, 4, "hide")
    g.span(b[1] - 3, b[0] - 2, b[0] + 1, "hide.highlight")
    g.rect((b[0] - 1, b[1]), (b[0], b[1] + 1), "glow")


def _weapon(g, kind, hand, angle, side):
    c, s = cos(angle), sin(angle)

    def at(along, across):
        """Measure across toward the outer side of the arm."""
        across *= side
        return round(hand[0] + along * c - across * s), round(hand[1] + along * s + across * c)

    match kind:
        case "claw":
            for across in (-6, 0, 6):
                talon = [at(2, across - 3), at(11, across * 1.7 - 2), at(17, across * 0.9),
                         at(10, across * 1.7 + 2), at(2, across + 3)]
                _inked(g, talon, "bone")
                g.stroke([at(4, across - 1), at(11, across * 1.7 - 1), at(16, across * 0.9)],
                         "bone.highlight")
        case "blade":
            g.stroke([at(-9, 0), at(6, 0)], "ink", width=5)
            g.stroke([at(-9, 0), at(6, 0)], "gold.shadow", width=3)
            edge = [at(6, -4), at(16, -6), at(30, -5), at(42, 1), at(31, 4), at(18, 2), at(6, 4)]
            _inked(g, edge, "plate")
            g.polygon([at(6, 0), at(18, -1), at(42, 1), at(31, 4), at(18, 2), at(6, 4)],
                      "plate.shadow")
            g.stroke([at(8, -4), at(16, -6), at(30, -5), at(41, 0)], "glow.highlight")
            g.stroke([at(9, 0), at(18, -1), at(34, 0)], "glow", width=2)
            g.stroke([at(6, -7), at(6, 7)], "ink", width=5)
            g.stroke([at(6, -6), at(6, 6)], "gold", width=3)
            g.stroke([at(6, -5), at(6, 1)], "gold.highlight")
        case "hammer":
            g.stroke([at(-12, 0), at(22, 0)], "ink", width=6)
            g.stroke([at(-12, 0), at(22, 0)], "gold.shadow", width=4)
            g.stroke([at(-11, -1), at(20, -1)], "gold")
            _inked(g, [at(17, -14), at(31, -14), at(31, 14), at(17, 14)], "hide")
            g.polygon([at(17, 4), at(31, 4), at(31, 14), at(17, 14)], "hide.shadow")
            g.stroke([at(18, -13), at(30, -13)], "hide.highlight", width=2)
            for across in (-10, 9):
                g.stroke([at(17, across), at(31, across)], "gold", width=2)
            _inked(g, [at(20, 0), at(24, -5), at(28, 0), at(24, 5)], "glow.shadow")
            g.polygon([at(22, 0), at(24, -3), at(26, 0), at(24, 3)], "glow.highlight")
        case "orb":
            g.stroke([at(-14, 0), at(20, 0)], "ink", width=5)
            g.stroke([at(-14, 0), at(20, 0)], "gold.shadow", width=3)
            g.stroke([at(-13, 0), at(18, 0)], "gold")
            for across in (-1, 1):
                prong = [at(17, 0), at(21, 9 * across), at(31, 8 * across)]
                g.stroke(prong, "ink", width=5)
                g.stroke(prong, "gold", width=2)
            ball = at(29, 0)
            for radius, color in ((7, "ink"), (6, "glow.shadow"), (4, "glow")):
                g.circle(ball, radius, color)
            g.circle((ball[0] - 1, ball[1] - 1), 2, "glow.highlight")


@lru_cache(maxsize=128)
def _body(genome, tick, stare):
    bob = _bob(genome, tick)
    return _legs(genome, tick, bob), _torso(genome, tick, bob), _head(genome, tick, bob, stare)


def _canvas(genome):
    g = Grid(*BODY, genome.palette)
    ox, oy = BODY_FEET

    def at(*points):
        return [(ox + x, oy + y) for x, y in points]

    return g, at


def _legs(genome, tick, bob):
    g, at = _canvas(genome)
    wide = genome.girth
    phase = tau * tick / FRAMES
    match genome.lower:
        case "robe":
            # A torn hem that never touches the ground
            hem = [(x, round(-5 + (4 if k % 2 else -5) + 2 * sin(phase + k * 1.3)))
                   for k, x in enumerate(range(-32 - wide, 33 + wide, 8))]
            waist = -40 + bob
            g.polygon(at((-15, waist), (15, waist), (25 + wide, -20), *reversed(hem),
                         (-25 - wide, -20)), "hide.shadow")
            for k, (x, y) in enumerate(hem[1:-1:2]):
                g.polygon(at((x // 3 - 3, waist), (x // 3 + 2, waist), (x + 3, y - 5), (x, y - 1),
                             (x - 3, y - 5)), "hide")
                g.stroke(at((x // 3 - 2, waist + 4), (x - 2, y - 7)), "hide.highlight")
            with g.mirror():
                g.polygon(at((0, waist), (7, waist), (9, -22), (0, -12)), "plate.shadow")
                g.polygon(at((0, waist), (5, waist), (6, -23), (0, -16)), "plate")
                g.stroke(at((7, waist), (9, -22), (0, -12)), "gold")
        case "spider":
            for k in (2, 0, 1):
                for side in (-1, 1):
                    step = max(0, round(4 * sin(phase + (k + (side > 0)) * pi)))
                    knee = side * (36 + wide - 3 * k), -52 + 13 * k - step
                    toe = side * (56 + wide // 2 - 8 * k), -14 + 7 * k - step
                    hip = side * 10, -32
                    _limb(g, at(hip, knee), 5, "hide")
                    x, y = knee
                    shin = at((x - 5, y - 1), (x, y - 6), (x + 5, y - 1), toe)
                    _inked(g, shin, "plate.shadow")
                    g.polygon(at((x - 4, y - 1), (x, y - 5), (x + 1, y), toe), "plate")
                    g.stroke(at((x - 3, y - 2), (x, y - 5), (x + 3, y - 2)), "plate.highlight")
            g.ellipse(*at((0, -27)), (24 + wide, 15), "ink")
            g.ellipse(*at((0, -28)), (22 + wide, 13), "hide.shadow")
            g.ellipse(*at((0, -31)), (19 + wide, 9), "hide")
            with g.mirror():
                for k in range(3):
                    x = 4 + 6 * k
                    g.stroke(at((x, -24 - k), (x + 3, -20 - 2 * k)), "glow.shadow", width=2)
                g.stroke(at((6, -39), (15, -36)), "hide.highlight")
        case "trunk":
            with g.mirror():
                hip, knee, foot = (12, -38), (21 + wide // 2, -21), (18 + wide // 2, -6)
                _limb(g, at(hip, knee), 14, "hide")
                _limb(g, at(knee, foot), 12, "hide")
                x, _ = foot
                g.rounded_rect(*at((x - 12, -10), (x + 12, 0)), 4, "ink")
                g.rounded_rect(*at((x - 11, -9), (x + 11, -1)), 3, "hide.shadow")
                for dx in (-8, 0, 8):
                    g.polygon(at((x + dx - 3, -2), (x + dx, -8), (x + dx + 3, -2)), "bone")
                    g.pixel(*at((x + dx, -7)), "bone.highlight")
                _inked(g, at((x - 7, -25), (x + 3, -31), (x + 10, -24), (x + 6, -11), (x - 5, -11)),
                       "plate")
                g.stroke(at((x - 6, -25), (x + 3, -30), (x + 8, -25)), "plate.highlight")
                g.polygon(at((x + 5, -26), (x + 9, -23), (x + 5, -12), (x, -12)), "plate.shadow")
                _inked(g, at((0, -42), (13, -42), (9, -26), (0, -18)), "plate.shadow")
                g.polygon(at((0, -40), (10, -40), (7, -28), (0, -22)), "plate")
    g.outline("ink")
    return g


def _torso(genome, tick, bob):
    g, place = _canvas(genome)
    w = genome.girth

    def at(*points):
        return place(*((x, y + bob) for x, y in points))

    pulse = tick % FRAMES in (2, 3, 4)
    with g.mirror():
        g.polygon(at((0, -84), (17 + w, -82), (27 + w, -72), (24 + w, -56), (14 + w // 2, -36),
                     (0, -32)), "hide.shadow")
        g.polygon(at((0, -82), (16 + w, -80), (24 + w, -71), (20 + w, -58), (10 + w // 2, -42),
                     (0, -38)), "hide")
        match genome.chest:
            case "ribs":
                g.polygon(at((0, -73), (15 + w, -72), (17 + w, -58), (8, -42), (0, -40)), "ink")
                g.ellipse(*at((0, -59)), (8, 9), "glow.shadow")
                g.ellipse(*at((0, -59)), (5, 6), "glow")
                for k in range(4):
                    y = -71 + 8 * k
                    rib = at((0, y + 3), (8, y), (15 + w - 3 * k, y + 4))
                    g.stroke(rib, "bone.shadow", width=3)
                    g.stroke(rib, "bone", width=2)
                    g.stroke(rib[:2], "bone.highlight")
                g.rect(*at((0, -72), (1, -43)), "bone")
            case "plate":
                g.polygon(at((0, -78), (18 + w, -76), (18 + w, -62), (0, -54)), "ink")
                g.polygon(at((0, -77), (17 + w, -75), (17 + w, -63), (0, -56)), "plate.shadow")
                g.polygon(at((0, -77), (16 + w, -75), (12 + w, -66), (0, -60)), "plate")
                g.stroke(at((2, -77), (15 + w, -75)), "plate.highlight")
                g.stroke(at((0, -55), (17 + w, -62)), "gold", width=2)
                for y in (-49, -42):
                    g.stroke(at((0, y + 2), (13 + w // 2, y - 3)), "plate.shadow", width=4)
                    g.stroke(at((0, y), (12 + w // 2, y - 5)), "plate")
                g.polygon(at((0, -73), (5, -67), (0, -60)), "glow.shadow")
                g.polygon(at((0, -70), (2, -67), (0, -63)), "glow.highlight")
            case "core":
                for radius, color in ((14, "gold.shadow"), (13, "gold"), (11, "ink"),
                                      (9, "glow.shadow"), (7 if pulse else 6, "glow"),
                                      (4 if pulse else 3, "glow.highlight")):
                    g.circle(*at((0, -58)), radius, color)
                g.stroke(at((13, -66), (20 + w, -72)), "glow.shadow", width=2)
                g.stroke(at((10, -47), (12 + w // 2, -42)), "glow.shadow", width=2)
        g.stroke(at((12 + w, -80), (22 + w, -72), (20 + w, -62)), "hide.highlight")
        g.rect(*at((0, -40), (12 + w // 2, -36)), "gold.shadow")
        g.span(at((0, -39))[0][1], *(at((0, 0))[0][0], at((11 + w // 2, 0))[0][0]), "gold")
        g.rect(*at((0, -42), (4, -34)), "gold")
        g.rect(*at((0, -40), (2, -36)), "glow")
    g.outline("ink")
    return g


def _head(genome, tick, bob, stare):
    g, place = _canvas(genome)

    def at(*points):
        return place(*((x, y + bob) for x, y in points))

    with g.mirror():
        # Pauldrons cap the sockets where the arms attach, so they share the top layer.
        x = 23 + genome.girth
        g.ellipse(*at((x, -76)), (12, 9), "ink")
        g.ellipse(*at((x, -77)), (11, 8), "plate.shadow")
        g.ellipse(*at((x - 1, -79)), (9, 5), "plate")
        g.stroke(at((x - 6, -83), (x + 2, -84), (x + 6, -81)), "plate.highlight")
        g.stroke(at((x - 9, -72), (x, -70), (x + 9, -73)), "gold", width=2)
        _inked(g, at((x, -84), (x + 8, -96), (x + 8, -81)), "bone")
        g.stroke(at((x + 2, -85), (x + 7, -94)), "bone.highlight")
    _horns(g, at, genome.horns, tick)
    with g.mirror():
        match genome.head:
            case "skull":
                _inked(g, at((0, -109), (11, -108), (17, -100), (17, -90), (11, -84), (9, -75),
                             (0, -73)), "bone")
                g.polygon(at((0, -107), (10, -106), (15, -99), (13, -93), (0, -92)),
                          "bone.highlight")
                g.polygon(at((16, -92), (11, -85), (9, -76), (6, -76), (9, -87)), "bone.shadow")
                g.polygon(at((0, -87), (3, -83), (0, -82)), "ink")
                g.rect(*at((0, -79), (7, -79)), "ink")
                for x in (2, 5):
                    g.stroke(at((x, -79), (x, -75)), "ink")
            case "visor":
                _inked(g, at((0, -111), (9, -108), (16, -100), (16, -84), (8, -75), (0, -70)),
                       "plate.shadow")
                g.polygon(at((0, -109), (8, -106), (14, -99), (14, -87), (0, -79)), "plate")
                g.stroke(at((2, -109), (8, -106), (13, -100)), "plate.highlight")
                g.polygon(at((0, -97), (15, -101), (15, -90), (0, -86)), "ink")
                g.rect(*at((0, -111), (1, -99)), "gold")
                g.stroke(at((0, -85), (15, -89)), "gold")
                for y in (-81, -78):
                    g.stroke(at((4, y), (9, y - 2)), "ink")
            case "maw":
                _inked(g, at((0, -106), (12, -108), (19, -98), (19, -84), (11, -72), (0, -69)),
                       "hide.shadow")
                g.polygon(at((0, -104), (11, -106), (17, -98), (15, -91), (0, -90)), "hide")
                g.stroke(at((4, -105), (11, -106), (16, -99)), "hide.highlight")
                g.polygon(at((0, -87), (16, -90), (14, -81), (8, -74), (0, -72)), "ink")
                g.polygon(at((0, -81), (9, -82), (6, -76), (0, -74)), "glow.shadow")
                for x in (2, 7, 12):
                    g.polygon(at((x - 2, -88), (x + 2, -88), (x, -82)), "bone.highlight")
                    if x < 12:
                        g.polygon(at((x - 1, -73), (x + 3, -74), (x + 1, -79)), "bone")
        _eyes(g, at, genome.eyes, stare)
    g.outline("ink")
    return g


def _eyes(g, at, count, stare):
    hot = "glow.highlight" if stare else "glow"

    def slanted(x, y):
        g.polygon(at((x - 5, y + 2), (x + 4, y - 3), (x + 5, y + 1), (x, y + 4)), "ink")
        g.polygon(at((x - 3, y + 2), (x + 3, y - 1), (x + 3, y + 1), (x, y + 3)),
                  "glow" if stare else "glow.shadow")
        g.stroke(at((x - 1, y + 1), (x + 2, y)), hot)

    if count in (1, 3):
        x, y = at((0, -95 if count == 1 else -102))[0]
        size = 6 if count == 1 else 4
        g.circle((x, y), size, "ink")
        g.circle((x, y), size - 1, "glow.shadow")
        g.circle((x, y), size - 3, hot)
        if count == 1:
            g.rect((x, y - 2), (x, y + 2), "glow.highlight" if stare else "ink")
    if count > 1:
        slanted(8, -95)
    if count == 4:
        slanted(6, -102)


def _horns(g, at, kind, tick):
    def tapered(points, widths):
        for grow, ramp, shift in ((3, "ink", 0), (0, "bone.shadow", 0), (-2, "bone", -1),
                                  (-4, "bone.highlight", -1)):
            for (a, b), width in zip(zip(points, points[1:]), widths):
                if width + grow > 0:
                    g.stroke(at(*((x + shift, y + shift) for x, y in (a, b))), ramp,
                             width=width + grow)

    with g.mirror():
        match kind:
            case "ram":
                tapered([(12, -103), (22, -112), (32, -108), (35, -97), (30, -88), (25, -89)],
                        [8, 8, 7, 5, 3])
            case "antler":
                tapered([(9, -105), (15, -116), (26, -122), (30, -134)], [6, 5, 3])
                tapered([(17, -117), (15, -127), (18, -135)], [4, 2])
                tapered([(25, -122), (36, -124), (41, -131)], [3, 2])
            case "spike":
                for x, top, lean in ((13, -119, 10), (7, -127, 5), (0, -134, 0)):
                    points = at((x - 4, -103), (x + lean, top), (x + 4, -101))
                    _inked(g, points, "bone")
                    g.polygon(at((x - 3, -103), (x + lean, top), (x, -102)), "bone.highlight")
            case "halo":
                x, y = at((0, -104))[0]
                g.circle((x, y), 27, "ink")
                g.circle((x, y), 26, "gold")
                g.arc((x, y), 26, 180, 360, "gold.highlight")
                g.circle((x, y), 23, "ink")
                g.circle((x, y), 22, "glow.shadow")
                g.circle((x, y), 20, "hide.shadow")
    if kind == "halo":
        x, y = at((0, -104))[0]
        for k in range(8):
            a = tau * (k + tick / FRAMES) / 8
            p = round(x + 25 * cos(a)), round(y + 25 * sin(a))
            g.circle(p, 3, "ink")
            g.circle(p, 2, "glow")
            g.pixel(p, "glow.highlight")


def render(out=Path("out/lanternfall")):
    out.mkdir(parents=True, exist_ok=True)
    frames = [draw(Genome.roll(seed)).render().crop((60, 25, 261, 190)) for seed in range(20, 32)]
    sheet = pack(frames, 4)
    ground = Grid(*sheet.size, {"ground": "#59664f"})
    ground.rect((0, 0), sheet.size, "ground")
    ground.image.alpha_composite(sheet)
    preview(ground.image, 2).save(out / "bosses.png")


if __name__ == "__main__":
    render()
