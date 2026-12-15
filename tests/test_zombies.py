import unittest
from random import Random

from zombies import (BUFF_MS, COOLDOWN, DAMAGE, HEALTH, MAX_HEALTH, STEP_MS,
                     WAVES, Arena, Pickup, Zombie)


class ZombieTests(unittest.TestCase):
    def setUp(self):
        self.arena = Arena("Medium", "ember", Random(7))
        self.arena.remaining = 0
        self.arena.pickups.clear()

    def test_auto_aim_picks_nearest_and_manual_aim_overrides_it(self):
        arena = self.arena
        for manual in (False, True):
            far = Zombie("runner", arena.player + (100, 0))
            near = Zombie("runner", arena.player - (60, 0))
            arena.zombies = [far, near]
            arena.update(STEP_MS, fire=True, target=far.pos.copy() if manual else None)
            arena.update(300)
            self.assertEqual(arena.zombies, [near if manual else far])
        self.assertEqual(arena.kills, 2)
        self.assertTrue(arena.pickups)

    def test_void_pierces_without_hitting_the_same_zombie_twice(self):
        arena = self.arena
        arena.weapon = "void"
        arena.zombies = [Zombie("brute", arena.player + (x, 0)) for x in (80, 160)]
        arena.update(STEP_MS, fire=True)
        arena.update(300)
        self.assertEqual([z.hp for z in arena.zombies], [HEALTH["brute"] - DAMAGE["void"]] * 2)

    def test_frost_spreads_and_slows_multiple_targets(self):
        arena = self.arena
        arena.weapon = "frost"
        arena.zombies = [Zombie("brute", arena.player + (140, y)) for y in (-45, 45)]
        arena.update(STEP_MS, fire=True, target=arena.player + (200, 0))
        arena.update(300)
        self.assertEqual(len(arena.zombies), 2)
        for zombie in arena.zombies:
            self.assertGreater(zombie.slow_ms, 0)
            self.assertLess(zombie.hp, HEALTH["brute"])

    def test_contact_damage_has_a_grace_period_even_in_a_crowd(self):
        arena = self.arena
        arena.zombies = [Zombie("walker", arena.player.copy()) for _ in range(2)]
        arena.health = 2
        arena.update(STEP_MS)
        self.assertEqual(arena.health, 1)
        self.assertGreater(arena.hurt_ms, STEP_MS)
        arena.update(arena.hurt_ms - STEP_MS)
        self.assertIsNone(arena.result)
        arena.update(STEP_MS)
        self.assertEqual((arena.health, arena.result), (0, "lose"))

    def test_freeze_halts_pursuit_and_shield_blocks_contact_until_expiry(self):
        arena = self.arena
        zombie = Zombie("walker", arena.player + (10, 0))
        arena.zombies = [zombie]
        arena.pickups = [Pickup(kind, arena.player.copy()) for kind in ("freeze", "shield")]
        start = zombie.pos.copy()
        arena.update(BUFF_MS["freeze"])
        self.assertEqual(zombie.pos, start)
        arena.update(BUFF_MS["shield"] - BUFF_MS["freeze"])
        self.assertNotEqual(zombie.pos, start)
        self.assertEqual(arena.health, MAX_HEALTH)
        arena.update(STEP_MS)
        self.assertEqual(arena.health, MAX_HEALTH - 1)

    def test_hearts_stop_at_max_health_and_haste_is_temporary(self):
        arena = self.arena
        arena.health -= 1
        arena.pickups = [Pickup(kind, arena.player.copy()) for kind in ("heart", "heart", "haste")]
        arena.update(STEP_MS, fire=True)
        self.assertFalse(arena.pickups)
        self.assertEqual(arena.health, MAX_HEALTH)
        self.assertLess(arena.cooldown_ms, COOLDOWN[arena.weapon])
        arena.update(BUFF_MS["haste"])
        arena.update(STEP_MS, fire=True)
        self.assertEqual(arena.cooldown_ms, COOLDOWN[arena.weapon])

    def test_last_kill_advances_wave_then_ends_the_final_wave(self):
        arena = self.arena
        for wave in range(1, WAVES + 1):
            self.assertEqual(arena.wave, wave)
            self.assertTrue(arena.zombies)
            arena.remaining = 0
            arena.zombies = [Zombie("runner", arena.player + (30, 0))]
            arena.update(100, fire=True)
            if wave < WAVES:
                self.assertGreater(arena.break_ms, 0)
                self.assertIsNone(arena.result)
                arena.update(arena.break_ms)
        self.assertEqual((arena.result, arena.kills), ("win", WAVES))

    def test_render_intervals_do_not_change_movement_or_combat(self):
        def play(frames):
            arena = Arena("Hard", "ember", Random(9))
            for ms in frames:
                arena.update(ms, movement=(1, -1), fire=True)
            enemies = [(z.kind, z.pos, z.hp) for z in arena.zombies]
            return arena.player, arena.health, arena.kills, enemies, arena.remainder_ms

        self.assertEqual(play([17] * 123), play([17 * 123]))


if __name__ == "__main__":
    unittest.main()
