"""Tron Arena match, controls and Pygame presentation."""
import pygame

from tron import COLS, ROWS, DIRECTIONS, Round


# The scene times the countdown, the interval between moves and the result screen.
COUNTDOWN_MS = 3000
STEP_MS = 100
RESULT_MS = 1500
WINS = 3
TWO_PLAYERS = "Two Players"

CELL = 14
FIELD = pygame.Rect(25, 79, COLS * CELL, ROWS * CELL)
BACKGROUND = (7, 11, 24)
WHITE = (230, 241, 255)
MUTED = (148, 169, 199)
CYAN = (41, 242, 245)
ORANGE = (255, 139, 55)


def make_grid():
    grid = pygame.Surface(FIELD.size)
    grid.fill((10, 17, 33))
    for axis, length in enumerate(FIELD.size):
        for i in range(0, length, CELL):
            color = (30, 48, 73) if i % (CELL * 5) == 0 else (20, 33, 54)
            if axis == 0:
                pygame.draw.line(grid, color, (i, 0), (i, FIELD.height))
            else:
                pygame.draw.line(grid, color, (0, i), (FIELD.width, i))
    return grid


def center(cell):
    # Convert a board cell like (2, 3) to the center of that cell in screen pixels.
    x, y = cell
    return FIELD.x + x * CELL + CELL // 2, FIELD.y + y * CELL + CELL // 2


def draw_cycle(surface, cycle, direction, color):
    glow = tuple(c // 3 for c in color)
    if len(cycle.trail) > 1:
        # Draw the same trail at three widths to make a bright center with a glow.
        points = [center(cell) for cell in cycle.trail]
        pygame.draw.lines(surface, glow, False, points, 11)
        pygame.draw.lines(surface, color, False, points, 5)
        pygame.draw.lines(surface, WHITE, False, points, 1)

    x, y = center(cycle.head)
    dx, dy = DIRECTIONS[direction]
    pygame.draw.circle(surface, glow, (x, y), 10)
    for size, tint in ((7, color), (4, WHITE)):
        arrow = [(x + dx * a - dy * b, y + dy * a + dx * b)
                 for a, b in ((size, 0), (-size, -size), (-size // 2, 0), (-size, size))]
        pygame.draw.polygon(surface, tint, arrow)


def label(surface, font, text, x, y, color=WHITE):
    image = font.render(text, True, color)
    surface.blit(image, image.get_rect(center=(x, y)))


class TronArena:
    game = "Tron Arena"

    def __init__(self, difficulty, mode):
        self.difficulty, self.mode = difficulty, mode
        self.two_player = mode == TWO_PLAYERS
        self.grid = make_grid()
        self.restart()

    def restart(self):
        # Restarting the match clears the score. Starting the next round keeps it.
        self.scores = {"player": 0, "ai": 0}
        self.paused = False
        self.restart_selected = False
        self.start_round()

    def start_round(self):
        # A fresh Round starts with two riders on a clean board.
        self.round = Round()
        self.turn = None
        self.opponent_turn = None
        self.result = None
        self.phase = "countdown"
        self.remaining_ms = COUNTDOWN_MS

    def handle(self, action, app):
        if action == "back":
            app.scene = app.menu
        elif self.phase == "match_over":
            if action == "select":
                self.restart()
        elif self.paused:
            if action in ("up", "down", "p2_up", "p2_down"):
                self.restart_selected = not self.restart_selected
            elif action == "select":
                if self.restart_selected:
                    self.restart()
                else:
                    self.paused = False
        elif action == "select":
            self.paused = True
        elif self.phase in ("playing", "countdown"):
            # Compare input with the last actual heading so quick presses cannot reverse a rider.
            if self.round.player.can_turn(action):
                self.turn = action
            elif self.two_player and action.startswith("p2_"):
                direction = action.removeprefix("p2_")
                if self.round.ai.can_turn(direction):
                    self.opponent_turn = direction

    def update(self, elapsed_ms):
        if self.paused or self.phase == "match_over":
            return
        # remaining_ms counts down to the next change. A slow frame can cover
        # several moves or the end of one phase and the start of the next.
        while elapsed_ms >= self.remaining_ms:
            elapsed_ms -= self.remaining_ms
            if self.phase == "round_over":
                self.start_round()
            elif self.phase == "countdown":
                self.phase = "playing"
                self.remaining_ms = STEP_MS
            else:
                # Both modes share the same collision rules. Only the source of the second turn changes.
                opponent_turn = self.opponent_turn if self.two_player else self.round.ai_direction(self.difficulty)
                self.result = self.round.step(self.turn, opponent_turn)
                self.turn = None
                self.opponent_turn = None
                if self.result is None:
                    self.remaining_ms = STEP_MS
                    continue
                # Only a round winner scores. A draw still shows the result before the next round.
                if self.result != "draw":
                    self.scores[self.result] += 1
                    if self.scores[self.result] == WINS:
                        self.phase = "match_over"
                        self.remaining_ms = 0
                        return
                self.phase = "round_over"
                self.remaining_ms = RESULT_MS
        self.remaining_ms -= elapsed_ms

    def draw(self, surface, fonts):
        surface.fill(BACKGROUND)
        self.draw_score(surface, fonts)
        surface.blit(self.grid, FIELD)
        # Keep the riders and the trail glow inside the board.
        surface.set_clip(FIELD)
        player, opponent = self.round.player, self.round.ai
        draw_cycle(surface, player, self.turn or player.direction, CYAN)
        draw_cycle(surface, opponent, self.opponent_turn or opponent.direction, ORANGE)
        surface.set_clip(None)
        pygame.draw.rect(surface, (63, 89, 120), FIELD.inflate(4, 4), 2)
        for x, sign, color in ((FIELD.left - 2, 1, CYAN), (FIELD.right + 1, -1, ORANGE)):
            for y, dy in ((FIELD.top - 2, 1), (FIELD.bottom + 1, -1)):
                pygame.draw.lines(surface, color, False, [(x, y + dy * 15), (x, y), (x + sign * 24, y)], 3)
        self.draw_overlay(surface, fonts)
        self.draw_controls(surface, fonts[2])

    def draw_score(self, surface, fonts):
        title, body, small = fonts
        for x in (24, 35, 46):
            pygame.draw.polygon(surface, CYAN, [(x, 51), (x + 9, 26), (x + 16, 26), (x + 7, 51)])
        label(surface, body, self.game.upper(), 160, 39)
        names = ("P1", "P2") if self.two_player else ("YOU", "AI")
        for key, name, sign, color in (("player", names[0], -1, CYAN), ("ai", names[1], 1, ORANGE)):
            x = 480 + sign * 105
            label(surface, small, name, x, 30, color)
            for i in range(WINS):
                tint = color if i < self.scores[key] else (45, 59, 82)
                pygame.draw.rect(surface, tint, (x - 26 + i * 19, 47, 15, 5))
            label(surface, title, str(self.scores[key]), 480 + sign * 40, 40, color)
        for y in (33, 47):
            pygame.draw.circle(surface, MUTED, (480, y), 3)
        if self.two_player:
            label(surface, body, TWO_PLAYERS.upper(), 815, 39)
        else:
            label(surface, small, "DIFFICULTY", 755, 39, MUTED)
            label(surface, body, self.difficulty.upper(), 873, 39)

    def draw_overlay(self, surface, fonts):
        if not self.paused and self.phase == "playing":
            return
        title, body, small = fonts
        x, y = FIELD.center
        panel = pygame.Rect(0, 0, 320, 166) if self.paused else pygame.Rect(0, 0, 300, 112)
        panel.center = x, y
        if self.result and not self.paused:
            # Keep the final positions visible, especially after head-on collisions.
            heads = [center(self.round.player.head), center(self.round.ai.head)]
            for y in (FIELD.centery, FIELD.top + 68, FIELD.bottom - 68):
                panel.centery = y
                if not any(panel.inflate(20, 20).collidepoint(head) for head in heads):
                    break
        pygame.draw.rect(surface, BACKGROUND, panel, border_radius=6)
        pygame.draw.rect(surface, (65, 92, 123), panel, 2, border_radius=6)
        if self.paused:
            label(surface, body, "PAUSED", x, y - 51)
            for restart, text in enumerate(("RESUME", "RESTART MATCH")):
                top = y - 18 + restart * 44
                selected = self.restart_selected == restart
                if selected:
                    pygame.draw.rect(surface, CYAN, (x - 129, top, 258, 37), border_radius=4)
                label(surface, small, text, x, top + 19, BACKGROUND if selected else WHITE)
        elif self.phase == "countdown":
            label(surface, small, f"FIRST TO {WINS}", x, y - 26, MUTED)
            label(surface, title, str((self.remaining_ms + 999) // 1000), x, y + 15)
        elif self.phase == "match_over":
            label(surface, small, "MATCH OVER", x, y - 25, MUTED)
            won = self.result == "player"
            if self.two_player:
                text = "P1 WINS" if won else "P2 WINS"
            else:
                text = "YOU WIN" if won else "AI WINS"
            label(surface, title, text, x, y + 15, CYAN if won else ORANGE)
        else:
            text, color = {"player": ("P1 WINS ROUND" if self.two_player else "ROUND WON", CYAN),
                           "ai": ("P2 WINS ROUND" if self.two_player else "ROUND LOST", ORANGE),
                           "draw": ("DRAW", WHITE)}[self.result]
            label(surface, body, text, x, y - 13, color)
            label(surface, small, "NEXT ROUND", x, y + 23, MUTED)

    def draw_controls(self, surface, font):
        def hint(x, keys, action):
            width = font.size(keys)[0] + 20
            pygame.draw.rect(surface, (30, 43, 65), (x, 498, width, 30), border_radius=4)
            label(surface, font, keys, x + width // 2, 514)
            label(surface, font, action, x + width + 10 + font.size(action)[0] // 2, 514, MUTED)

        if self.phase == "match_over":
            hint(25, "ENTER / BUTTON 1", "Restart match")
        elif self.two_player and not self.paused:
            hint(25, "ARROWS / PAD 1", "P1")
            hint(250, "WASD / PAD 2", "P2")
            hint(460, "ENTER / BUTTON 1", "Pause")
        else:
            hint(25, "ARROWS / STICK", "Choose" if self.paused else "Steer")
            hint(363, "ENTER / BUTTON 1", "Select" if self.paused else "Pause")
        hint(710, "ESC / BUTTON 2", "Menu")
