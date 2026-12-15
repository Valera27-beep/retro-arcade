"""Chess controls and drawing for the shared arcade loop."""

from dataclasses import dataclass
from random import Random

import pygame

from appearance import Appearance, CHESS_PIECE_STYLES
from chess_ai import choose_move
from chess_rules import ChessGame


BOARD = pygame.Rect(60, 49, 432, 432)
CELL = BOARD.width // 8
BOARD_FRAME = pygame.Rect(27, 24, 489, 495)
PANEL = pygame.Rect(547, 161, 362, 151)
CHESS_MODES = ("Vs CPU", "Two Players")
VS_CPU, TWO_PLAYERS = CHESS_MODES
CPU_DELAY_MS = 320
STYLE_BUTTONS = tuple(pygame.Rect(PANEL.x + 123 + i * 80, 485, 76, 35)
                      for i in range(len(CHESS_PIECE_STYLES)))
THEME_BUTTON = pygame.Rect(786, 67, 123, 34)
DIRECTIONS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}
DRAW_RESULTS = {
    "stalemate": "Stalemate",
    "insufficient_material": "Insufficient material",
    "repetition": "Threefold repetition",
    "move_limit": "50-move limit",
}
PROMOTIONS = {"q": "Queen", "r": "Rook", "b": "Bishop", "n": "Knight"}
PROMOTION_BUTTONS = tuple(pygame.Rect(PANEL.x + 16 + i * 83, PANEL.y + 55, 75, 79)
                          for i in range(len(PROMOTIONS)))


@dataclass(frozen=True)
class BoardColors:
    tiles: tuple
    last_tiles: tuple
    check_tiles: tuple
    danger: str
    wood: str
    wood_edge: str
    wood_grain: str
    coordinates: str


DARK_BOARD = BoardColors(
    tiles=((231, 215, 173), (110, 142, 113)),
    last_tiles=((230, 205, 124), (168, 170, 99)), check_tiles=((226, 150, 143), (201, 114, 110)),
    danger="#ff8685", wood="#402e25", wood_edge="#86684d", wood_grain="#4d382b", coordinates="#eed4b3",
)
LIGHT_BOARD = BoardColors(
    tiles=((244, 230, 197), (148, 167, 130)),
    last_tiles=((238, 215, 138), (176, 176, 107)), check_tiles=((250, 182, 183), (219, 136, 143)),
    danger="#a92b30", wood="#d2ab81", wood_edge="#a07752", wood_grain="#c49d74", coordinates="#493521",
)


# Shapes use a small common grid so every silhouette fits the same board square.
PIECE_SHAPES = {
    "p": ((14, 36), (15, 30), (19, 26), (19, 21), (29, 21), (29, 26), (33, 30), (34, 36)),
    "n": ((10, 36), (12, 28), (21, 21), (15, 21), (11, 24), (7, 19), (15, 11),
          (16, 5), (21, 9), (28, 9), (34, 14), (39, 23), (38, 36)),
    "b": ((13, 36), (14, 31), (18, 27), (18, 23), (15, 18), (16, 14), (24, 6),
          (32, 14), (33, 18), (30, 23), (30, 27), (34, 31), (35, 36)),
    "r": ((13, 36), (14, 29), (16, 24), (16, 20), (12, 18), (12, 8), (18, 8),
          (18, 12), (21, 12), (21, 8), (27, 8), (27, 12), (30, 12), (30, 8),
          (36, 8), (36, 18), (32, 20), (32, 24), (34, 29), (35, 36)),
    "q": ((14, 37), (15, 30), (10, 15), (18, 20), (17, 10), (23, 18), (24, 6),
          (25, 18), (31, 10), (30, 20), (38, 15), (33, 30), (34, 37)),
    "k": ((14, 37), (14, 29), (11, 24), (12, 19), (16, 16), (21, 19), (21, 15),
          (17, 15), (17, 10), (21, 10), (21, 5), (27, 5), (27, 10), (31, 10),
          (31, 15), (27, 15), (27, 19), (32, 16), (36, 19), (37, 24), (34, 29),
          (34, 37)),
}


def make_piece(piece):
    """Draw the silhouette at double size and smooth its edges for the board."""
    sprite = pygame.Surface((96, 96), pygame.SRCALPHA)
    dark = piece.islower()
    fill = (62, 49, 42) if dark else (252, 234, 195)
    edge = (30, 21, 17) if dark else (48, 41, 39)
    detail = (173, 132, 97) if dark else (132, 101, 69)
    kind = piece.lower()
    points = [(2 * x, 2 * y) for x, y in PIECE_SHAPES[kind]]

    pygame.draw.ellipse(sprite, (8, 15, 28, 78), (15, 82, 66, 10))
    pygame.draw.polygon(sprite, fill, points)
    pygame.draw.polygon(sprite, edge, points, 4)
    if kind == "p":
        pygame.draw.circle(sprite, edge, (48, 30), 14)
        pygame.draw.circle(sprite, fill, (48, 30), 10)
    elif kind == "n":
        pygame.draw.circle(sprite, detail, (39, 29), 3)
        pygame.draw.line(sprite, detail, (56, 32), (65, 53), 3)
    elif kind == "b":
        pygame.draw.line(sprite, edge, (49, 24), (58, 34), 4)
    elif kind == "r":
        pygame.draw.line(sprite, detail, (32, 36), (64, 36), 3)
    elif kind == "q":
        for x, y in ((10, 15), (17, 10), (24, 6), (31, 10), (38, 15)):
            pygame.draw.circle(sprite, edge, (2 * x, 2 * y), 5)
            pygame.draw.circle(sprite, fill, (2 * x, 2 * y), 3)
    if kind != "n":
        pygame.draw.line(sprite, detail, (34, 62), (62, 62), 3)
    base = pygame.Rect(18, 68, 60, 17)
    pygame.draw.rect(sprite, fill, base, border_radius=6)
    pygame.draw.rect(sprite, edge, base, 4, border_radius=6)
    pygame.draw.line(sprite, detail, (28, 75), (68, 75), 2)
    return pygame.transform.smoothscale(sprite, (48, 48))


def make_token(piece, letter_font=None):
    """Draw a flat piece marker with a silhouette or a letter in its center."""
    sprite = pygame.Surface((96, 96), pygame.SRCALPHA)
    dark = piece.islower()
    fill = (29, 48, 82) if dark else (252, 251, 240)
    edge = (10, 23, 45) if dark else (59, 76, 97)
    symbol = (179, 226, 248) if dark else (28, 66, 104)
    pygame.draw.circle(sprite, (8, 15, 28, 86), (48, 52), 43)
    pygame.draw.circle(sprite, fill, (48, 47), 42)
    pygame.draw.circle(sprite, edge, (48, 47), 42, 4)
    if letter_font:
        letter = letter_font.render(piece.upper(), True, symbol)
        sprite.blit(letter, letter.get_rect(center=(48, 47)))
    else:
        kind = piece.lower()
        points = [(2 * x, 2 * y + 3) for x, y in PIECE_SHAPES[kind]]
        pygame.draw.polygon(sprite, symbol, points)
        if kind == "p":
            pygame.draw.circle(sprite, symbol, (48, 32), 12)
        elif kind == "n":
            pygame.draw.circle(sprite, fill, (38, 31), 3)
        elif kind == "b":
            pygame.draw.line(sprite, fill, (49, 26), (58, 36), 4)
    return pygame.transform.smoothscale(sprite, (48, 48))


def make_board_frame(colors):
    frame = pygame.Surface(BOARD_FRAME.size, pygame.SRCALPHA)
    bounds = frame.get_rect()
    opening = BOARD.move(-BOARD_FRAME.x, -BOARD_FRAME.y)
    pygame.draw.rect(frame, colors.wood, bounds, border_radius=8)

    grain = Random(87)
    rails = ((8, 8, bounds.width - 8, opening.top - 4),
             (8, opening.bottom + 5, bounds.width - 8, bounds.height - 8))
    for left, top, right, bottom in rails:
        for y in range(top, bottom, 4):
            start = left + grain.randrange(0, 130)
            end = right - grain.randrange(0, 165)
            pygame.draw.aalines(frame, colors.wood_grain, False,
                                 [(start, y), ((start + end) // 2, y + grain.choice((-1, 0, 1))), (end, y)])
    for x in (8, 12, 16, bounds.width - 17, bounds.width - 12):
        start = opening.top + grain.randrange(0, 65)
        end = opening.bottom - grain.randrange(0, 65)
        pygame.draw.aalines(frame, colors.wood_grain, False, [(x, start), (x + 1, (start + end) // 2), (x, end)])

    pygame.draw.rect(frame, colors.wood_edge, bounds, 1, border_radius=8)
    pygame.draw.rect(frame, colors.wood_edge, opening.inflate(8, 8), 1)
    return frame


def square_rect(square):
    x, y = square
    return pygame.Rect(BOARD.x + x * CELL, BOARD.y + y * CELL, CELL, CELL)


def square_name(square):
    x, y = square
    return f"{'abcdefgh'[x]}{8 - y}"


def text(surface, font, value, position, color, *, centered=False):
    image = font.render(value, True, color)
    rect = image.get_rect(center=position) if centered else image.get_rect(topleft=position)
    surface.blit(image, rect)


class ChessScene:
    game = "Chess"

    def __init__(self, mode=TWO_PLAYERS, *, appearance=None, audio=None):
        self.mode = mode
        self.appearance = appearance if appearance is not None else Appearance()
        self.audio = audio
        self.sprite_cache = {}
        self.frame_cache = {}
        self.restart()

    def restart(self):
        self.match = ChessGame()
        self.cursor = (4, 6)
        self.cpu_wait_ms = CPU_DELAY_MS
        self.clear_selection()

    @property
    def cpu_turn(self):
        return self.mode == VS_CPU and self.match.turn == "black" and not self.match.result

    @property
    def sprites(self):
        style = self.appearance.chess_pieces
        if style not in self.sprite_cache:
            letter_font = pygame.font.Font(None, 58) if style == "Letters" else None
            self.sprite_cache[style] = {
                piece: make_piece(piece) if style == "Classic" else make_token(piece, letter_font)
                for piece in "PNBRQKpnbrqk"
            }
        return self.sprite_cache[style]

    def set_style(self, style):
        if self.appearance.chess_pieces != style:
            self.appearance.chess_pieces = style
            self.appearance.save()
            self.sound("menu_select", 0.6)

    def sound(self, cue, volume=1.0):
        if self.audio is not None:
            self.audio.play(cue, volume=volume)

    def clear_selection(self):
        self.selected = None
        self.targets = {}
        self.promotions = ()
        self.promotion_index = 0

    def handle(self, action, app):
        if action == "chess_pieces":
            index = CHESS_PIECE_STYLES.index(self.appearance.chess_pieces)
            self.set_style(CHESS_PIECE_STYLES[(index + 1) % len(CHESS_PIECE_STYLES)])
            return
        if self.promotions:
            if action == "back":
                self.promotions = ()
                self.promotion_index = 0
                self.sound("menu_back", 0.6)
            elif action == "select":
                self.play_move(self.promotions[self.promotion_index])
            elif action in DIRECTIONS:
                # All directions work when using a stick or a keyboard to choose a piece.
                dx, dy = DIRECTIONS[action]
                self.promotion_index = (self.promotion_index + dx + dy) % len(self.promotions)
                self.sound("menu_step", 0.55)
            return
        if action == "back":
            app.scene = app.menu
        elif self.cpu_turn:
            return
        elif self.match.result:
            if action == "select":
                self.restart()
                self.sound("chess_reset")
        elif action in DIRECTIONS:
            x, y = self.cursor
            dx, dy = DIRECTIONS[action]
            self.cursor = (min(7, max(0, x + dx)), min(7, max(0, y + dy)))
        elif action == "select":
            self.select_square()

    def handle_event(self, event, viewport):
        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1 or not viewport.collidepoint(event.pos):
            return False
        x, y = event.pos
        point = ((x - viewport.x) * 960 // viewport.width, (y - viewport.y) * 540 // viewport.height)
        if THEME_BUTTON.collidepoint(point):
            self.appearance.toggle()
            self.sound("menu_select", 0.6)
            return True
        for style, button in zip(CHESS_PIECE_STYLES, STYLE_BUTTONS):
            if button.collidepoint(point):
                self.set_style(style)
                return True
        if self.promotions:
            for move, button in zip(self.promotions, PROMOTION_BUTTONS):
                if button.collidepoint(point):
                    self.play_move(move)
                    return True
        elif BOARD.collidepoint(point) and not self.match.result and not self.cpu_turn:
            self.cursor = ((point[0] - BOARD.x) // CELL, (point[1] - BOARD.y) // CELL)
            self.select_square()
            return True
        return False

    def update(self, elapsed_ms):
        if self.cpu_turn:
            self.cpu_wait_ms -= elapsed_ms
            if self.cpu_wait_ms <= 0:
                move = choose_move(self.match)
                if move is not None:
                    self.play_move(move)

    def select_square(self):
        if self.cursor == self.selected:
            self.clear_selection()
            self.sound("chess_lift", 0.5)
            return
        moves = self.targets.get(self.cursor, ())
        if len(moves) > 1:
            # Only promotion offers several moves with the same start and destination.
            order = tuple(PROMOTIONS)
            self.promotions = tuple(sorted(moves, key=lambda move: order.index(move.promotion)))
            self.promotion_index = 0
            self.sound("chess_lift", 0.7)
        elif moves:
            self.play_move(moves[0])
        elif self.cursor in self.match.board:
            piece = self.match.board[self.cursor]
            if piece.isupper() == (self.match.turn == "white"):
                self.selected = self.cursor
                self.targets = {}
                for move in self.match.legal_moves(self.selected):
                    self.targets.setdefault(move.end, []).append(move)
                self.sound("chess_lift")

    def play_move(self, move):
        piece = self.match.board.get(move.start, "").lower()
        pieces_before = len(self.match.board)
        if not self.match.play(move):
            return
        self.clear_selection()
        self.cpu_wait_ms = CPU_DELAY_MS

        if move.promotion:
            cue = "chess_promote"
        elif piece == "k" and abs(move.start[0] - move.end[0]) == 2:
            cue = "chess_castle"
        elif len(self.match.board) < pieces_before:
            cue = "chess_capture"
        else:
            cue = "chess_move"
        self.sound(cue)
        if self.match.result:
            self.sound("chess_end")
        elif self.match.in_check():
            self.sound("chess_check")

    def draw(self, surface, fonts):
        colors = self.appearance.colors
        board_colors = LIGHT_BOARD if self.appearance.light else DARK_BOARD
        sprites = self.sprites
        surface.fill(colors.background)
        self.draw_board(surface, fonts[2], board_colors, sprites)
        self.draw_panel(surface, fonts, colors, board_colors, sprites)

    def draw_board(self, surface, font, board_colors, sprites):
        if board_colors not in self.frame_cache:
            self.frame_cache[board_colors] = make_board_frame(board_colors)
        surface.blit(self.frame_cache[board_colors], BOARD_FRAME)
        last = self.match.last_move
        last_squares = (last.start, last.end) if last else ()
        check_king = "K" if self.match.turn == "white" else "k"
        in_check = self.match.in_check()
        cursor = None if self.cpu_turn else self.cursor
        for y in range(8):
            for x in range(8):
                square = (x, y)
                rect = square_rect(square)
                piece = self.match.board.get(square)
                tiles = board_colors.last_tiles if square in last_squares else board_colors.tiles
                if in_check and piece == check_king:
                    tiles = board_colors.check_tiles
                pygame.draw.rect(surface, tiles[(x + y) % 2], rect)
                if piece:
                    sprite = sprites[piece]
                    surface.blit(sprite, sprite.get_rect(center=rect.center))
                if square in self.targets:
                    # Rings on occupied destinations leave the piece visible.
                    radius, width = (24, 3) if piece else (7, 0)
                    pygame.draw.circle(surface, (28, 71, 66), rect.center, radius, width)
                if square == self.selected:
                    pygame.draw.rect(surface, (23, 106, 101), rect.inflate(-4, -4), 4, border_radius=3)
                if square == cursor:
                    pygame.draw.rect(surface, (28, 42, 59), rect.inflate(-2, -2), 3, border_radius=3)
                    pygame.draw.rect(surface, (255, 215, 107), rect.inflate(-6, -6), 2, border_radius=2)
        for i, file_name in enumerate("abcdefgh"):
            center = CELL // 2 + i * CELL
            text(surface, font, str(8 - i), (44, BOARD.y + center), board_colors.coordinates, centered=True)
            text(surface, font, file_name, (BOARD.x + center, 500), board_colors.coordinates, centered=True)

    def draw_panel(self, surface, fonts, colors, board_colors, sprites):
        title, body, small = fonts
        text(surface, title, "Chess", (PANEL.x, 61), colors.ink)
        mode = "Play the computer" if self.mode == VS_CPU else "Two players"
        text(surface, small, mode, (PANEL.x + 2, 118), colors.muted)
        target_theme = "Dark" if self.appearance.light else "Light"
        self.draw_button(surface, small, THEME_BUTTON, f"F4  {target_theme}", colors)
        pygame.draw.rect(surface, colors.panel, PANEL, border_radius=9)
        pygame.draw.rect(surface, colors.border, PANEL, 1, border_radius=9)
        if self.promotions:
            self.draw_promotion(surface, body, small, colors, sprites)
        else:
            self.draw_position(surface, body, small, colors, board_colors.danger)

        if self.promotions:
            controls = (("Arrows / stick", "Choose a piece"), ("Enter / button 1", "Confirm"),
                        ("Esc / button 2", "Cancel"))
        elif self.match.result:
            controls = (("Enter / button 1", "Play again"), ("Esc / button 2", "Back to menu"))
        else:
            controls = (("Arrows / stick", "Move cursor"), ("Enter / button 1", "Select square"),
                        ("Esc / button 2", "Back to menu"))
        pygame.draw.line(surface, colors.border, (PANEL.x, 352), (PANEL.right, 352))
        for i, (keys, label) in enumerate(controls):
            y = 366 + 34 * i
            text(surface, small, keys, (PANEL.x + 2, y), colors.muted)
            text(surface, small, label, (PANEL.x + 198, y), colors.ink)
        text(surface, small, "F2 / button 3", (PANEL.x + 2, 494), colors.muted)
        for style, rect in zip(CHESS_PIECE_STYLES, STYLE_BUTTONS):
            self.draw_button(surface, small, rect, style, colors, active=style == self.appearance.chess_pieces)

    @staticmethod
    def draw_button(surface, font, rect, label, colors, *, active=False):
        pygame.draw.rect(surface, colors.selection if active else colors.card, rect, border_radius=6)
        pygame.draw.rect(surface, colors.border, rect, 1, border_radius=6)
        text(surface, font, label, rect.center, colors.selected_ink if active else colors.ink, centered=True)

    def draw_position(self, surface, body, small, colors, danger):
        x, y = PANEL.x + 19, PANEL.y + 20
        if self.match.result == "checkmate":
            winner = "Black" if self.match.turn == "white" else "White"
            heading, status, color = f"{winner} wins", "Checkmate", colors.accent
        elif self.match.result:
            heading, status, color = "Draw", DRAW_RESULTS[self.match.result], colors.accent
        elif self.cpu_turn:
            heading = "Black to move"
            status, color = ("In check", danger) if self.match.in_check() else ("Thinking…", colors.accent)
        else:
            heading = f"{self.match.turn.capitalize()} to move"
            if self.match.in_check():
                status, color = "In check", danger
            elif self.selected and not self.targets:
                status, color = f"No moves from {square_name(self.selected)}", colors.muted
            else:
                status = f"Selected {square_name(self.selected)}" if self.selected else ""
                color = colors.accent
        text(surface, body, heading, (x, y), colors.ink)
        if status:
            text(surface, small, status, (x, y + 44), color)
        last = self.match.last_move
        if last:
            move = f"{square_name(last.start)} to {square_name(last.end)}"
            if last.promotion:
                move += f" ({PROMOTIONS[last.promotion]})"
            text(surface, small, f"Last move   {move}", (x, y + 80), colors.muted)

    def draw_promotion(self, surface, body, small, colors, sprites):
        text(surface, body, "Promote pawn", (PANEL.x + 19, PANEL.y + 17), colors.ink)
        for i, (move, option) in enumerate(zip(self.promotions, PROMOTION_BUTTONS)):
            active = i == self.promotion_index
            pygame.draw.rect(surface, colors.card, option, border_radius=6)
            pygame.draw.rect(surface, colors.warm if active else colors.border, option, 2, border_radius=6)
            piece = move.promotion.upper() if self.match.turn == "white" else move.promotion
            sprite = sprites[piece]
            surface.blit(sprite, sprite.get_rect(center=(option.centerx, option.y + 26)))
            text(surface, small, PROMOTIONS[move.promotion],
                 (option.centerx, option.bottom - 16), colors.warm if active else colors.ink, centered=True)
