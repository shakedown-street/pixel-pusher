import unittest

from pixels.duel import Duel, HEALTH


class DuelTests(unittest.TestCase):
    def setUp(self):
        self.game = Duel()
        self.game.state = "fight"

    def test_strike_requires_range_and_lands_once(self):
        g = self.game
        for _ in range(30):
            g.step(1/60, attack=True)
        self.assertEqual(g.boss, HEALTH)
        for _ in range(30):
            g.step(1/60, (0,-1), attack=True)
        self.assertEqual(g.boss, HEALTH-1)

    def test_dash_and_flasks(self):
        g = self.game
        g.windup()
        g.cast.age = g.cast.duration-.01
        g.step(.016, dash=True, drink=True)
        self.assertEqual((g.hp,g.flasks), (100,2))
        g.hp = 40
        for _ in range(3):
            g.step(.016, drink=True)
        self.assertEqual((g.hp,g.flasks), (100,0))

    def test_idle_defeat(self):
        for _ in range(1200):
            self.game.step(1/60)
        self.assertEqual(self.game.state, "lost")

    def test_win_on_foot(self):
        # Walk out of every warning, then return to melee without dashing.
        g = self.game
        seen = set()
        for _ in range(60*90):
            c = g.cast
            x, y = 384, 319
            if c and c.age < c.duration:
                seen.add(c.kind)
                if c.kind == "shelter":
                    x,y = c.zones[0][:2]
                elif c.kind == "rifts":
                    y = 395
                else:
                    y = 410 if c.zones[0][1] < 340 else 265
            dx, dy = x-g.x, y-g.y
            g.step(1/60, (dx,dy) if abs(dx)+abs(dy)>3 else (0,0), attack=True)
            if g.state != "fight":
                break
        self.assertEqual(seen, {"slam","rifts","shelter"})
        self.assertEqual((g.state,g.hp), ("won",100))
