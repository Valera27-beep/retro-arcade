"""Local chess rules, with a8 at the top-left of the board."""
from dataclasses import dataclass


Square = tuple[int, int]
KNIGHT_STEPS = ((1, 2), (2, 1), (2, -1), (1, -2), (-1, -2), (-2, -1), (-2, 1), (-1, 2))
ORTHOGONAL = ((1, 0), (0, 1), (-1, 0), (0, -1))
DIAGONAL = ((1, 1), (1, -1), (-1, 1), (-1, -1))
KING_STEPS = ORTHOGONAL + DIAGONAL
SLIDING_STEPS = {"r": ORTHOGONAL, "b": DIAGONAL, "q": KING_STEPS}


@dataclass(frozen=True)
class Move:
    start: Square
    end: Square
    promotion: str | None = None


def piece_color(piece):
    return "white" if piece.isupper() else "black"


def opponent(side):
    return "black" if side == "white" else "white"


def pawn_direction(side):
    return -1 if side == "white" else 1


def on_board(square):
    return all(0 <= coordinate < 8 for coordinate in square)


def ray(square, direction):
    x, y = square
    dx, dy = direction
    x, y = x + dx, y + dy
    while 0 <= x < 8 and 0 <= y < 8:
        yield x, y
        x, y = x + dx, y + dy


def attacked(board, square, by):
    """Find attackers without testing whether moving them would expose their king."""
    x, y = square
    pawn, knight, king = ("P", "N", "K") if by == "white" else ("p", "n", "k")
    if any(board.get((x + dx, y - pawn_direction(by))) == pawn for dx in (-1, 1)):
        return True
    if any(board.get((x + dx, y + dy)) == knight for dx, dy in KNIGHT_STEPS):
        return True
    if any(board.get((x + dx, y + dy)) == king for dx, dy in KING_STEPS):
        return True
    for direction in KING_STEPS:
        slider = "r" if direction in ORTHOGONAL else "b"
        for target in ray(square, direction):
            piece = board.get(target)
            if piece:
                if piece_color(piece) == by and piece.lower() in (slider, "q"):
                    return True
                break
    return False


def king_in_check(board, side):
    king = "K" if side == "white" else "k"
    square = next(square for square, piece in board.items() if piece == king)
    return attacked(board, square, opponent(side))


def can_capture(target, side):
    return target is not None and piece_color(target) != side and target.lower() != "k"


def board_after(board, move):
    """Apply a candidate move to a copy for king-safety checks."""
    after = board.copy()
    piece = after.pop(move.start)
    x, y = move.start
    end_x, end_y = move.end
    if piece.lower() == "p" and x != end_x and move.end not in after:
        # A diagonal pawn move to an empty square is en passant.
        del after[end_x, y]
    if piece.lower() == "k" and abs(end_x - x) == 2:
        rook_x, rook_end = (7, 5) if end_x > x else (0, 3)
        after[rook_end, y] = after.pop((rook_x, y))
    if move.promotion:
        piece = move.promotion.upper() if piece.isupper() else move.promotion
    after[end_x, end_y] = piece
    return after


class ChessGame:
    def __init__(self):
        self.board = {(x, y): piece for y, row in enumerate((
            "rnbqkbnr", "pppppppp", "", "", "", "", "PPPPPPPP", "RNBQKBNR",
        )) for x, piece in enumerate(row)}
        self.turn = "white"
        # Each retained rook home square represents one castling right.
        self.castling = {(0, 0), (7, 0), (0, 7), (7, 7)}
        self.en_passant = None
        self.halfmoves = 0
        self.last_move = None
        self.result = None
        self.positions = {self.position_key(): 1}

    def in_check(self):
        return king_in_check(self.board, self.turn)

    def legal_moves(self, start=None):
        return [] if self.result else list(self._legal_moves(start))

    def _legal_moves(self, start=None):
        squares = self.board if start is None else (start,)
        for square in squares:
            piece = self.board.get(square)
            if piece and piece_color(piece) == self.turn:
                for move in self._candidate_moves(square, piece.lower()):
                    if not king_in_check(board_after(self.board, move), self.turn):
                        yield move

    def _candidate_moves(self, start, kind):
        if kind == "p":
            yield from self._pawn_moves(start)
        elif kind in SLIDING_STEPS:
            for direction in SLIDING_STEPS[kind]:
                for end in ray(start, direction):
                    target = self.board.get(end)
                    if target is None or can_capture(target, self.turn):
                        yield Move(start, end)
                    if target:
                        break
        else:
            x, y = start
            for dx, dy in KING_STEPS if kind == "k" else KNIGHT_STEPS:
                end = x + dx, y + dy
                if on_board(end) and (end not in self.board or can_capture(self.board[end], self.turn)):
                    yield Move(start, end)
            if kind == "k":
                yield from self._castle_moves(start)

    def _pawn_moves(self, start):
        x, y = start
        step = pawn_direction(self.turn)
        forward = x, y + step
        enemy_pawn = "p" if self.turn == "white" else "P"
        targets = []
        if on_board(forward) and forward not in self.board:
            targets.append(forward)
            double = x, y + 2 * step
            if y == (6 if self.turn == "white" else 1) and double not in self.board:
                targets.append(double)
        for dx in (-1, 1):
            end = x + dx, y + step
            if can_capture(self.board.get(end), self.turn):
                targets.append(end)
            elif end == self.en_passant and end not in self.board and self.board.get((x + dx, y)) == enemy_pawn:
                targets.append(end)
        for end in targets:
            if end[1] in (0, 7):
                yield from (Move(start, end, kind) for kind in "qrbn")
            else:
                yield Move(start, end)

    def _castle_moves(self, start):
        y = 7 if self.turn == "white" else 0
        rook = "R" if self.turn == "white" else "r"
        if start != (4, y) or self.in_check():
            return
        for corner, path, through, end in ((0, (1, 2, 3), 3, 2), (7, (5, 6), 5, 6)):
            if (corner, y) not in self.castling or self.board.get((corner, y)) != rook:
                continue
            if any((x, y) in self.board for x in path):
                continue
            # The normal legality check covers the destination after the rook also moves.
            crossing = board_after(self.board, Move(start, (through, y)))
            if not king_in_check(crossing, self.turn):
                yield Move(start, (end, y))

    def play(self, move):
        if self.result or move not in self._legal_moves(move.start):
            return False
        piece = self.board[move.start].lower()
        capture = move.end in self.board or (piece == "p" and move.start[0] != move.end[0])
        self.board = board_after(self.board, move)
        if piece == "k":
            y = 7 if self.turn == "white" else 0
            self.castling.difference_update(((0, y), (7, y)))
        # Moving a home rook or capturing it removes the right permanently.
        self.castling.difference_update((move.start, move.end))
        self.en_passant = None
        if piece == "p" and abs(move.start[1] - move.end[1]) == 2:
            self.en_passant = move.start[0], (move.start[1] + move.end[1]) // 2
        self.halfmoves = 0 if piece == "p" or capture else self.halfmoves + 1
        self.last_move = move
        self.turn = opponent(self.turn)
        self._update_result()
        return True

    def position_key(self):
        # An en passant target matters only when a pawn can legally capture there.
        en_passant = None
        if self.en_passant:
            x, y = self.en_passant
            pawn = "P" if self.turn == "white" else "p"
            for dx in (-1, 1):
                start = x + dx, y - pawn_direction(self.turn)
                if self.board.get(start) == pawn and any(
                    move.end == self.en_passant for move in self._legal_moves(start)
                ):
                    en_passant = self.en_passant
                    break
        return tuple(sorted(self.board.items())), self.turn, frozenset(self.castling), en_passant

    def _update_result(self):
        key = self.position_key()
        self.positions[key] = self.positions.get(key, 0) + 1
        if next(self._legal_moves(), None) is None:
            self.result = "checkmate" if self.in_check() else "stalemate"
        elif self._insufficient_material():
            self.result = "insufficient_material"
        elif self.positions[key] >= 3:
            self.result = "repetition"
        elif self.halfmoves >= 100:
            self.result = "move_limit"

    def _insufficient_material(self):
        pieces = [(square, piece.lower()) for square, piece in self.board.items() if piece.lower() != "k"]
        if not pieces:
            return True
        if len(pieces) == 1 and pieces[0][1] in ("b", "n"):
            return True
        # Any number of bishops confined to one square color still cannot mate.
        return all(piece == "b" for _, piece in pieces) and len({(x + y) % 2 for (x, y), _ in pieces}) == 1
