"""A small computer opponent built on the local chess rules."""

from copy import copy

from chess_rules import ChessGame, Move, board_after


PIECE_VALUES = {"p": 100, "n": 320, "b": 330, "r": 500, "q": 900, "k": 0}
MATE_SCORE = 100_000


def choose_move(game: ChessGame) -> Move | None:
    """Pick a move after considering the opponent's next reply."""
    return max(game.legal_moves(), key=lambda move: score_move(game, move), default=None)


def score_move(game: ChessGame, move: Move) -> int:
    trial = copy(game)
    trial.castling = game.castling.copy()
    trial.positions = game.positions.copy()
    trial.play(move)
    if trial.result == "checkmate":
        return MATE_SCORE
    if trial.result:
        return 0

    return min(
        score_board(board_after(trial.board, reply), game.turn)
        for reply in trial.legal_moves()
    )


def score_board(board, side: str) -> int:
    score = 0
    for (x, y), piece in board.items():
        kind = piece.lower()
        value = PIECE_VALUES[kind]
        if kind in ("p", "n", "b"):
            # A small centralization bonus breaks ties between quiet moves.
            value += 14 - abs(2 * x - 7) - abs(2 * y - 7)
        score += value if piece.isupper() else -value
    return score if side == "white" else -score
