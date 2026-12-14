import unittest
from unittest.mock import patch

from main import DIFFICULTIES
from tron import COLS, ROWS, DIRECTIONS, SPACE_LIMIT, Cycle, Round, neighbor, reachable_space
from tron_scene import COUNTDOWN_MS, RESULT_MS, STEP_MS, TWO_PLAYERS, TronArena


def board(player, ai):
    arena = Round()
    arena.player, arena.ai = player, ai
    arena.occupied = {player.head, ai.head}
    return arena


class MovementTests(unittest.TestCase):
    def test_continuous_movement_turns_and_no_reversal_for_either_cycle(self):
        arena = board(Cycle((2, 5), "right"), Cycle((12, 5), "left"))
        for turns, positions in [
            (("left", "right"), ((3, 5), (11, 5))),
            (("up", "down"), ((3, 4), (11, 6))),
            ((None, None), ((3, 3), (11, 7))),
            (("down", "up"), ((3, 2), (11, 8))),
            (("left", "right"), ((2, 2), (12, 8))),
        ]:
            self.assertIsNone(arena.step(*turns))
            self.assertEqual((arena.player.head, arena.ai.head), positions)
        self.assertEqual(len(arena.occupied), 12)
        self.assertEqual(arena.occupied, set(arena.player.trail + arena.ai.trail))

    def test_all_four_boundaries(self):
        for start, direction in [((0, 3), "left"), ((COLS - 1, 3), "right"),
                                 ((3, 0), "up"), ((3, ROWS - 1), "down")]:
            with self.subTest(direction=direction):
                arena = board(Cycle(start, direction), Cycle((10, 10), "left"))
                self.assertEqual(arena.step(None, None), "ai")
                self.assertEqual(arena.player.head, start)
                self.assertEqual(arena.ai.head, (9, 10))

    def test_loop_onto_own_starting_cell(self):
        arena = Round()
        for turn in ("right", "up", "left"):
            self.assertIsNone(arena.step(turn, None))
        self.assertEqual(arena.step("down", None), "ai")

    def test_cross_opponents_trail(self):
        arena = board(Cycle((5, 5), "right"), Cycle((6, 8), "up"))
        for _ in range(2):
            self.assertIsNone(arena.step(None, None))
        self.assertEqual(arena.step(None, None), "player")

    def test_same_destination_head_swap_and_separate_crashes_are_draws(self):
        for left, right in [
            (Cycle((1, 2), "right"), Cycle((3, 2), "left")),
            (Cycle((1, 2), "right"), Cycle((2, 2), "left")),
            (Cycle((0, 2), "left"), Cycle((2, 0), "up")),
        ]:
            with self.subTest(heads=(left.head, right.head)):
                arena = board(left, right)
                self.assertEqual(arena.step(None, None), "draw")
                self.assertEqual(len(arena.occupied), 2)


class AITests(unittest.TestCase):
    def test_easy_can_take_a_legal_turn_into_a_dead_end(self):
        arena = board(Cycle((20, 10), "right"), Cycle((5, 5), "left"))
        arena.occupied.update({(5, 6), (4, 4), (5, 3), (6, 4)})
        with patch("tron.random.random", side_effect=[0.5, 0.99]):
            self.assertEqual(arena.ai_direction("Easy"), "left")
            self.assertEqual(arena.ai_direction("Easy"), "up")
        self.assertEqual(arena.ai_direction("Medium"), "left")

    def test_only_safe_exit_and_no_escape(self):
        for level in DIFFICULTIES:
            with self.subTest(level=level):
                arena = board(Cycle((20, 10), "right"), Cycle((0, 0), "left"))
                self.assertEqual(arena.ai_direction(level), "down")
                arena.occupied.add((0, 1))
                # The free cell behind the AI is never a legal escape.
                turn = arena.ai_direction(level)
                self.assertEqual(turn, "left")
                self.assertEqual(arena.step(None, turn), "player")

    def test_medium_anticipates_nearby_wall(self):
        arena = board(Cycle((20, 10), "right"), Cycle((3, 10), "left"))
        self.assertIn(arena.ai_direction("Medium"), ("up", "down"))

    def test_hard_avoids_enclosed_space_that_looks_clear_locally(self):
        arena = board(Cycle((20, 10), "right"), Cycle((10, 4), "left"))
        # Seal the top-left 10 x 5 cells with the AI at the corner of the wall.
        arena.occupied.update((10, y) for y in range(4))
        arena.occupied.update((x, 5) for x in range(10))
        self.assertEqual(reachable_space((9, 4), arena.occupied), 50)
        self.assertEqual(reachable_space((10, 5), arena.occupied), SPACE_LIMIT)
        self.assertEqual(arena.ai_direction("Medium"), "left")
        self.assertEqual(arena.ai_direction("Hard"), "down")


class MatchTests(unittest.TestCase):
    def setUp(self):
        self.game = TronArena("Medium", "Single Player")

    def test_countdown_and_ai_decisions_follow_ticks_not_frames(self):
        game = self.game
        arena = game.round
        with patch.object(arena, "ai_direction", wraps=arena.ai_direction) as decide:
            game.update(COUNTDOWN_MS - 1)
            self.assertEqual(game.phase, "countdown")
            game.update(1)
            self.assertEqual(game.phase, "playing")
            for _ in range(STEP_MS - 1):
                game.update(1)
            decide.assert_not_called()
            game.update(2 * STEP_MS + 1)
            self.assertEqual(decide.call_count, 3)
            self.assertEqual(len(arena.player.trail), 4)
            self.assertEqual(len(arena.ai.trail), 4)
            self.assertEqual(game.remaining_ms, STEP_MS)

    def test_multiple_inputs_before_one_move_cannot_reverse_direction(self):
        game = self.game
        original = game.round.player.head
        game.handle("up", None)
        game.handle("left", None)
        game.update(COUNTDOWN_MS + STEP_MS)
        self.assertEqual(game.round.player.head, neighbor(original, "up"))

    def finish_round(self, result):
        game = self.game
        game.update(COUNTDOWN_MS)
        arena = game.round
        if result != "ai":
            arena.occupied.update(neighbor(arena.ai.head, d) for d in DIRECTIONS)
        if result != "player":
            arena.occupied.add(neighbor(arena.player.head, "right"))
        game.update(STEP_MS)
        self.assertEqual(game.result, result)

    def test_draw_preserves_scores_then_starts_a_clean_round(self):
        self.finish_round("player")
        self.game.update(RESULT_MS)
        self.finish_round("draw")
        self.game.update(RESULT_MS - 1)
        self.assertEqual(self.game.phase, "round_over")
        self.assertEqual(self.game.scores, {"player": 1, "ai": 0})
        self.game.update(1)
        self.assertEqual(self.game.phase, "countdown")
        self.assertEqual(self.game.remaining_ms, COUNTDOWN_MS)
        self.assertEqual(len(self.game.round.occupied), 2)
        self.assertIsNone(self.game.result)

    def test_three_wins_end_match_for_either_side_then_select_restarts(self):
        game = self.game
        for winner in ("player", "ai"):
            for side in ("ai", "player", "ai", "player"):
                self.finish_round(side)
                self.assertEqual(game.phase, "round_over")
                game.update(RESULT_MS)
            self.assertEqual(game.scores, {"player": 2, "ai": 2})
            self.finish_round(winner)
            game.update(60_000)
            self.assertEqual(game.phase, "match_over")
            self.assertEqual(game.remaining_ms, 0)
            self.assertEqual(game.scores[winner], 3)
            self.assertEqual(game.result, winner)
            game.handle("select", None)
            self.assertEqual(game.scores, {"player": 0, "ai": 0})
            self.assertEqual(game.phase, "countdown")
            self.assertEqual(len(game.round.occupied), 2)

    def test_pause_freezes_countdown_and_play_then_restart_clears_match(self):
        game = self.game
        game.update(200)
        game.handle("select", None)
        game.update(10_000)
        self.assertEqual(game.remaining_ms, COUNTDOWN_MS - 200)
        game.handle("select", None)
        game.update(COUNTDOWN_MS - 200 + STEP_MS)
        game.handle("select", None)
        game.update(10_000)
        self.assertEqual(len(game.round.player.trail), 2)
        game.handle("select", None)
        game.update(STEP_MS)
        self.assertEqual(len(game.round.player.trail), 3)
        game.handle("select", None)
        game.handle("down", None)
        game.handle("select", None)
        self.assertFalse(game.paused)
        self.assertEqual(game.phase, "countdown")
        self.assertEqual(len(game.round.occupied), 2)


class TwoPlayerTests(unittest.TestCase):
    def test_both_riders_use_independent_turns_and_neither_can_reverse(self):
        game = TronArena("Hard", TWO_PLAYERS)
        p1_start = game.round.player.head
        p2_start = game.round.ai.head

        with patch.object(Round, "ai_direction") as decide:
            game.handle("up", None)
            game.handle("p2_down", None)
            game.handle("left", None)  # P1 is still facing right.
            game.handle("p2_right", None)  # P2 is still facing left.
            game.update(COUNTDOWN_MS + STEP_MS)
            self.assertEqual(game.round.player.head, neighbor(p1_start, "up"))
            self.assertEqual(game.round.ai.head, neighbor(p2_start, "down"))

            game.handle("p2_right", None)
            game.update(STEP_MS)
            self.assertEqual(game.round.player.head, (p1_start[0], p1_start[1] - 2))
            self.assertEqual(game.round.ai.head, (p2_start[0] + 1, p2_start[1] + 1))
            decide.assert_not_called()

    def test_player_two_can_win_three_rounds_and_restart_the_match(self):
        game = TronArena("Medium", TWO_PLAYERS)
        for wins in range(1, 4):
            game.round = board(Cycle((2, 0), "up"), Cycle((5, 6), "left"))
            game.handle("p2_down", None)
            game.update(COUNTDOWN_MS + STEP_MS)
            self.assertEqual(game.round.ai.head, (5, 7))
            self.assertEqual(game.scores, {"player": 0, "ai": wins})
            if wins < 3:
                self.assertEqual(game.phase, "round_over")
                game.update(RESULT_MS)
                self.assertEqual(game.phase, "countdown")
                self.assertIsNone(game.opponent_turn)

        self.assertEqual(game.phase, "match_over")
        self.assertEqual(game.result, "ai")
        game.handle("select", None)
        self.assertEqual(game.scores, {"player": 0, "ai": 0})
        self.assertEqual(game.phase, "countdown")


if __name__ == "__main__":
    unittest.main()
