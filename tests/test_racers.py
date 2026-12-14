import unittest
from math import remainder

from pygame.math import Vector2

from racers import (COUNTDOWN_MS, FORWARD, GATES, GRID, LAPS, MAX_SPEED, N,
                    ROAD_HALF, SIDE, STEP_MS, Car, Race, ai_controls, on_track)


class DrivingTests(unittest.TestCase):
    def test_acceleration_steering_coasting_and_braking(self):
        car = Car(0, Vector2(GRID[0]))
        for _ in range(50):
            car.drive(1, 0)
        self.assertGreater(car.pos.x, GRID[0][0])
        initial = car.speed
        car.drive(1, 1)
        self.assertGreater(car.speed, initial)
        self.assertGreater(car.pos.y, GRID[0][1])
        self.assertGreater(car.angle, 0)
        top = car.speed
        car.drive(0, -1)
        self.assertLess(car.speed, top)
        self.assertAlmostEqual(remainder(car.angle, 360), 0, delta=0.01)
        coasting = car.speed
        car.drive(-1, 0)
        self.assertGreater(coasting - car.speed, top - coasting)
        for _ in range(100):
            car.drive(-1, 0)
        self.assertEqual(car.speed, 0)

    def test_grass_slows_a_car_under_full_throttle(self):
        road = Car(0, Vector2(280, 133), speed=MAX_SPEED)
        grass = Car(0, Vector2(280, 228), speed=MAX_SPEED)
        self.assertTrue(on_track(road.pos))
        self.assertFalse(on_track(grass.pos))
        for _ in range(50):
            road.drive(1, 0)
            grass.drive(1, 0)
        self.assertEqual(road.speed, MAX_SPEED)
        self.assertGreater(grass.speed, 0)
        self.assertLess(grass.speed, road.speed / 2)

    def test_cars_separate_and_can_drive_away_after_contact(self):
        race = Race("Medium")
        a, b = race.cars[:2]
        a.pos = b.pos.copy()
        a.speed = b.speed = 100
        race.update(COUNTDOWN_MS + STEP_MS, 1)
        self.assertGreater(a.pos.distance_to(b.pos), 20)
        self.assertLess(a.speed, 100)
        race.update(1000, 1)
        self.assertGreater(a.passed, 0)
        self.assertGreater(b.passed, 0)


def cross(car, index, ms, offset=0, reverse=False):
    center = GATES[index] + SIDE[index] * offset
    step = FORWARD[index] * (-1 if reverse else 1)
    car.pos = center + step
    car.check_gate(center - step, ms)


class CheckpointTests(unittest.TestCase):
    def test_reverse_off_road_and_skipped_crossings_do_not_count(self):
        car = Car(0, Vector2(GRID[0]))
        cross(car, 0, 100)
        self.assertEqual((car.passed, car.laps), (1, 0))
        cross(car, 1, 200, reverse=True)
        cross(car, 1, 300, offset=ROAD_HALF + 5)
        self.assertTrue(car.missed_gate)
        cross(car, 2, 400)
        cross(car, 0, 500)
        self.assertEqual((car.passed, car.laps), (1, 0))
        cross(car, 1, 600, offset=ROAD_HALF - 1)
        self.assertFalse(car.missed_gate)
        self.assertEqual(car.passed, 2)

    def test_start_line_and_all_checkpoints_required_for_each_lap(self):
        car = Car(0, Vector2(GRID[0]))
        cross(car, 0, 100)
        for lap in range(3):
            for i in range(1, N):
                cross(car, i, 100 + 100 * (lap * N + i))
            self.assertEqual(car.laps, lap)
            self.assertIsNone(car.finish_ms)
            cross(car, 0, 100 + 100 * (lap + 1) * N)
            self.assertEqual(car.laps, lap + 1)
        self.assertIsNotNone(car.finish_ms)

    def test_standings_rank_finishers_then_progress_then_distance(self):
        race = Race("Easy")
        first, second, third, fourth = race.cars
        self.assertEqual(race.standings(), [second, third, first, fourth])
        cross(first, 0, 200)
        self.assertIs(race.standings()[0], first)
        third.finish_ms = 48000
        fourth.finish_ms = 47500
        self.assertEqual(race.standings(), [fourth, third, first, second])


class RaceTests(unittest.TestCase):
    def test_countdown_and_time_left_over_on_green(self):
        race = Race("Medium")
        race.update(2999, 1, 1)
        self.assertEqual(race.elapsed_ms, 0)
        self.assertEqual([car.pos for car in race.cars], list(GRID))
        race.update(1 + STEP_MS, 1)
        self.assertEqual(race.countdown_ms, 0)
        self.assertEqual(race.elapsed_ms, STEP_MS)
        self.assertTrue(all(car.speed > 0 for car in race.cars))

    def test_render_intervals_do_not_change_simulation(self):
        def drive(frame_ms):
            race = Race("Hard")
            for ms, gas, steer in [(5227, 1, 0), (641, 1, 0.8), (377, -1, 0), (1759, 1, -0.5)]:
                while ms:
                    dt = min(frame_ms, ms)
                    race.update(dt, gas, steer)
                    ms -= dt
            return race.cars, race.elapsed_ms, race.remainder_ms

        reference = drive(10000)
        for interval in (8, 17, 33, 125):
            self.assertEqual(drive(interval), reference)

    def test_ai_recovers_without_credit_for_a_missed_gate(self):
        race = Race("Easy")
        race.update(COUNTDOWN_MS + 2000)
        car = race.cars[1]
        passed = car.passed
        car.pos = Vector2(15, 79)
        car.angle = 180
        car.last_gate_ms = race.elapsed_ms - 4000
        race.update(STEP_MS)
        self.assertEqual(car.passed, passed)
        self.assertLess(car.pos.distance_to(GATES[passed - 1]), ROAD_HALF)
        race.update(3000)
        self.assertGreater(car.passed, passed)

    def test_all_difficulties_finish_three_laps_and_keep_final_results(self):
        times = []
        for difficulty in ("Easy", "Medium", "Hard"):
            with self.subTest(difficulty=difficulty):
                race = Race(difficulty)
                race.update(COUNTDOWN_MS)
                # Drive the player through the usual controls, including collisions.
                while not race.finished and race.elapsed_ms < 90000:
                    controls = ai_controls(race.player, "Medium", race.elapsed_ms)
                    race.update(STEP_MS, *controls)
                self.assertTrue(race.finished)
                self.assertTrue(all(c.laps == LAPS and c.finish_ms for c in race.cars))
                order = [c.finish_ms for c in race.standings()]
                self.assertEqual(order, sorted(order))
                times.append([c.finish_ms for c in race.cars[1:]])
                elapsed = race.elapsed_ms
                race.update(5000, 1)
                self.assertEqual(race.elapsed_ms, elapsed)
                self.assertEqual(order, [c.finish_ms for c in race.standings()])
        for easy, medium, hard in zip(*times):
            self.assertGreater(easy, medium)
            self.assertGreater(medium, hard)


if __name__ == "__main__":
    unittest.main()
