import unittest
from copy import deepcopy

from chess_rules import ChessGame, Move


def square(name):
    return ord(name[0]) - ord("a"), 8 - int(name[1])


def move(start, end, promotion=None):
    return Move(square(start), square(end), promotion)


def position(pieces, turn="white", castling=(), en_passant=None):
    game = ChessGame()
    game.board = {square(name): piece for name, piece in pieces.items()}
    game.turn = turn
    game.castling = {square(name) for name in castling}
    game.en_passant = square(en_passant) if en_passant else None
    game.positions = {game.position_key(): 1}
    return game


class ChessRulesTests(unittest.TestCase):
    def play_all(self, game, *moves):
        for start, end in moves:
            self.assertTrue(game.play(move(start, end)), (start, end))

    def test_initial_position_legal_move_counts(self):
        def count_paths(game, depth):
            moves = game.legal_moves()
            if depth == 1:
                return len(moves)
            count = 0
            for candidate in moves:
                branch = deepcopy(game)
                self.assertTrue(branch.play(candidate))
                count += count_paths(branch, depth - 1)
            return count

        game = ChessGame()
        self.assertEqual(len(game.board), 32)
        self.assertEqual(count_paths(game, 1), 20)
        self.assertEqual(count_paths(game, 2), 400)
        self.assertEqual(count_paths(game, 3), 8902)

    def test_pinned_piece_cannot_expose_the_king(self):
        game = position({"e1": "K", "e2": "R", "e8": "r", "a8": "k"})
        self.assertFalse(game.play(move("e2", "d2")))
        self.assertEqual(game.turn, "white")
        self.assertIsNone(game.last_move)
        self.assertTrue(game.play(move("e2", "e8")))

    def test_castling_moves_the_king_and_rook_for_both_sides(self):
        game = position({"e1": "K", "h1": "R", "e8": "k", "a8": "r"}, castling=("h1", "a8"))
        self.play_all(game, ("e1", "g1"), ("e8", "c8"))
        self.assertEqual(game.board, {square("g1"): "K", square("f1"): "R",
                                      square("c8"): "k", square("d8"): "r"})
        self.assertFalse(game.castling)

    def test_castling_rejects_an_attacked_transit_square(self):
        game = position({"e1": "K", "a1": "R", "h1": "R", "a8": "k", "f8": "r", "b8": "r"},
                        castling=("a1", "h1"))
        self.assertNotIn(move("e1", "g1"), game.legal_moves(square("e1")))
        self.assertIn(move("e1", "c1"), game.legal_moves(square("e1")))

    def test_moving_a_rook_permanently_changes_castling_rights(self):
        game = position({"e1": "K", "h1": "R", "e8": "k"}, castling=("h1",))
        first_position = game.position_key()
        self.play_all(game, ("h1", "h2"), ("e8", "d8"), ("h2", "h1"), ("d8", "e8"))
        self.assertNotIn(move("e1", "g1"), game.legal_moves(square("e1")))
        self.assertNotEqual(first_position, game.position_key())

    def test_en_passant_takes_the_pawn_and_expires_after_one_turn(self):
        game = ChessGame()
        self.play_all(game, ("e2", "e4"), ("a7", "a6"), ("e4", "e5"), ("d7", "d5"))
        later = deepcopy(game)
        self.play_all(later, ("h2", "h3"), ("a6", "a5"))
        self.assertNotIn(move("e5", "d6"), later.legal_moves(square("e5")))
        self.assertIsNotNone(game.position_key()[-1])
        self.assertTrue(game.play(move("e5", "d6")))
        self.assertEqual(game.board.get(square("d6")), "P")
        self.assertNotIn(square("d5"), game.board)

    def test_pinned_en_passant_does_not_change_position_identity(self):
        pieces = {"h5": "K", "g5": "P", "f5": "p", "a5": "r", "g8": "k"}
        game = position(pieces, en_passant="f6")
        self.assertNotIn(move("g5", "f6"), game.legal_moves(square("g5")))
        self.assertEqual(game.position_key(), position(pieces).position_key())

    def test_promotions_offer_all_four_pieces(self):
        pieces = {"e1": "K", "h8": "k", "a7": "P"}
        games = [position(pieces) for _ in range(4)]
        for game, kind in zip(games, "qrbn"):
            self.assertFalse(game.play(move("a7", "a8")))
            self.assertTrue(game.play(move("a7", "a8", kind)))
            self.assertEqual(game.board[square("a8")], kind.upper())
        black = position({"a1": "K", "e8": "k", "h2": "p"}, "black")
        self.assertTrue(black.play(move("h2", "h1", "n")))
        self.assertEqual(black.board[square("h1")], "n")

    def test_checkmate_and_stalemate_stop_play(self):
        mate = ChessGame()
        self.play_all(mate, ("f2", "f3"), ("e7", "e5"), ("g2", "g4"), ("d8", "h4"))
        self.assertEqual(mate.result, "checkmate")
        self.assertTrue(mate.in_check())
        self.assertFalse(mate.play(move("a2", "a3")))
        self.assertEqual(mate.legal_moves(), [])
        stalemate = position({"c6": "K", "b6": "Q", "a8": "k"})
        self.assertTrue(stalemate.play(move("b6", "c7")))
        self.assertEqual(stalemate.result, "stalemate")
        self.assertFalse(stalemate.in_check())

    def test_insufficient_material_draw(self):
        game = position({"e1": "K", "b2": "B", "h6": "k", "g7": "n"})
        self.assertTrue(game.play(move("b2", "g7")))
        self.assertEqual(game.result, "insufficient_material")

    def test_repetition_draw(self):
        game = ChessGame()
        cycle = (("g1", "f3"), ("g8", "f6"), ("f3", "g1"), ("f6", "g8"))
        self.play_all(game, *cycle)
        self.assertIsNone(game.result)
        self.play_all(game, *cycle)
        self.assertEqual(game.result, "repetition")

    def test_fifty_move_draw_and_pawn_clock_reset(self):
        game = ChessGame()
        game.halfmoves = 99
        self.assertTrue(game.play(move("e2", "e3")))
        self.assertEqual(game.halfmoves, 0)
        self.assertIsNone(game.result)
        game.halfmoves = 99
        self.assertTrue(game.play(move("g8", "f6")))
        self.assertEqual(game.result, "move_limit")


if __name__ == "__main__":
    unittest.main()
