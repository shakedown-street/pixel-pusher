import os
import unittest
from math import cos, sin

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

from projects.lanternfall import art
from projects.lanternfall.__main__ import Arena, Game, HeroView, Village
from projects.lanternfall.boss import FEET, LENGTH, SIZE, Genome, draw, strike
from projects.lanternfall.duel import Controls, Duel, bot


def fight(seed, limit=240):
    duel = Duel(seed)
    while not duel.over and duel.time < limit:
        duel.step(bot(duel))
    return duel


class BossTests(unittest.TestCase):
    def test_seeds_vary_and_repeat(self):
        genomes = [Genome.roll(seed) for seed in range(40)]
        self.assertEqual(genomes, [Genome.roll(seed) for seed in range(40)])
        self.assertEqual({g.arms for g in genomes}, {2, 4, 6})
        self.assertEqual({g.weapons[0] for g in genomes}, set(LENGTH))
        images = {draw(g).render().tobytes() for g in genomes}
        self.assertEqual(len(images), len(genomes))

    def test_resting_boss_fits_its_canvas(self):
        for seed in range(40):
            for tick in (0, 2, 6):
                with self.subTest(seed=seed, tick=tick):
                    left, top, right, bottom = draw(Genome.roll(seed), tick).render().getbbox()
                    self.assertGreater(min(left, top, SIZE[0] - right, SIZE[1] - bottom), 0)
                    self.assertLessEqual(bottom - 1, FEET[1] + 14)

    def test_weapon_tip_lands_on_the_target(self):
        for seed in range(12):
            genome = Genome.roll(seed)
            for i in range(genome.arms):
                arm = strike(genome, i, (60, 25))
                length = LENGTH[genome.weapons[i // 2]]
                self.assertAlmostEqual(arm.hand[0] + length * cos(arm.angle), 60, delta=1)
                self.assertAlmostEqual(arm.hand[1] + length * sin(arm.angle), 25, delta=1)


class DuelTests(unittest.TestCase):
    def test_fights_replay_exactly(self):
        first, second = fight(23), fight(23)
        self.assertEqual((first.over, first.time, first.hero), (second.over, second.time,
                                                                second.hero))

    def test_most_seeds_are_fair(self):
        """A plain bot should win often, but not always. Standing still should lose."""
        wins = sum(fight(seed).over == "won" for seed in range(60))
        self.assertGreater(wins, 24)
        self.assertLess(wins, 54)
        for seed in range(12):
            duel = Duel(seed)
            while not duel.over and duel.time < 120:
                duel.step(Controls())
            self.assertEqual(duel.over, "lost", seed)

    def test_every_arm_swings(self):
        for seed in range(20):
            duel = Duel(seed)
            used = set()
            while duel.time < 40 and len(used) < duel.genome.arms:
                duel.hero.hp = 6
                duel.step(Controls())
                used.update(s.arm for s in duel.strikes if s.arm is not None)
            self.assertEqual(len(used), duel.genome.arms, seed)


class GameTests(unittest.TestCase):
    def test_hints_can_be_lettered(self):
        from projects.lanternfall import __main__ as game

        for hints in (game.WEAPON_HINT, game.ELEMENT_HINT, game.HORN_HINT):
            for line in hints.values():
                self.assertLess(art.text(line).width, art.SCREEN[0] - 20)

    def test_road_stays_open(self):
        view = HeroView()
        for seed in range(6):
            village = Village(seed, Genome.roll(seed), view)
            for _ in range(600):
                if village.step(Controls(x=1, y=(150 - village.hero.y) / 4)):
                    break
            self.assertGreater(village.hero.x, 377, seed)
            self.assertEqual(village.dark, 1)

    def test_walk_into_the_fight(self):
        pygame.init()
        self.addCleanup(pygame.quit)
        game = Game(23)
        canvas = pygame.Surface(art.SCREEN)
        for i in range(900):
            hero = getattr(game.scene, "hero", None)
            game.step(Controls(x=1, y=(150 - hero.y) / 4 if hero else 0))
            if i % 30 == 0:
                game.draw(canvas)
        self.assertIsInstance(game.scene, Arena)
        self.assertGreater(game.scene.duel.time, 0)


if __name__ == "__main__":
    unittest.main()
