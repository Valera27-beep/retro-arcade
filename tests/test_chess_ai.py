import unittest
from copy import deepcopy

from chess_ai import choose_move
from chess_rules import ChessGame, Move


class ChessAITests(unittest.TestCase):
    def test_selects_checkmate_without_changing_the_match(self):
        game = ChessGame()
        for move in (Move((5, 6), (5, 5)), Move((4, 1), (4, 3)), Move((6, 6), (6, 4))):
            self.assertTrue(game.play(move))
        previous_state = deepcopy(vars(game))

        chosen = choose_move(game)

        self.assertEqual(chosen, Move((3, 0), (7, 4)))
        self.assertEqual(vars(game), previous_state)
        self.assertTrue(game.play(chosen))
        self.assertEqual(game.result, "checkmate")
        self.assertIsNone(choose_move(game))

    def test_captures_an_undefended_queen(self):
        game = ChessGame()
        game.board = {(4, 7): "K", (4, 0): "k", (0, 6): "R", (0, 3): "q"}
        game.castling.clear()
        game.positions = {game.position_key(): 1}

        self.assertEqual(choose_move(game), Move((0, 6), (0, 3)))
