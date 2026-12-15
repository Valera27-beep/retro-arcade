"""Tron Arena match, controls and Pygame presentation."""
import pygame

from appearance import Appearance
from tron import COLS, ROWS, DIRECTIONS, Round, neighbor


# The scene times the countdown, the interval between moves and the result screen.
COUNTDOWN_MS = 3000
STEP_MS = 100
RESULT_MS = 1500
WINS = 3
TWO_PLAYERS = "Two Players"

CELL = 14
FIELD = pygame.Rect(25, 79, COLS * CELL, ROWS * CELL)
WHITE = (237, 241, 229)
CYAN = (110, 228, 213)
ORANGE = (246, 165, 94)
LIGHT_RIDERS = ((0, 116, 113), (168, 76, 25))


def make_grid(light=False):
    grid = pygame.Surface(FIELD.size)
    background, major, minor = (("#e8e9df", "#c0c3b3", "#d7dace") if light
                                else ("#151e23", "#35444b", "#253238"))
    grid.fill(background)
    for axis, length in enumerate(FIELD.size):
        for i in range(0, length, CELL):
            color = major if i % (CELL * 5) == 0 else minor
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
    shadow = tuple(c // 3 for c in color)
    if len(cycle.trail) > 1:
        points = [center(cell) for cell in cycle.trail]
        pygame.draw.lines(surface, shadow, False, points, 8)
        pygame.draw.lines(surface, color, False, points, 3)

    x, y = center(cycle.head)
    dx, dy = DIRECTIONS[direction]
    body = [(x + dx * a - dy * b, y + dy * a + dx * b)
            for a, b in ((9, 0), (4, -5), (-6, -5), (-9, -3), (-9, 3), (-6, 5), (4, 5))]
    pygame.draw.polygon(surface, color, body)
    for offset in (-5, 4):
        pygame.draw.circle(surface, shadow, (x + dx * offset, y + dy * offset), 3)
    pygame.draw.line(surface, WHITE, (x, y), (x + dx * 6, y + dy * 6), 2)


def draw_impact(surface, cell, color):
    x, y = center(cell)
    x = max(FIELD.left + 2, min(FIELD.right - 3, x))
    y = max(FIELD.top + 2, min(FIELD.bottom - 3, y))
    pygame.draw.circle(surface, color, (x, y), 7, 2)
    for dx, dy in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
        pygame.draw.line(surface, color, (x + 7 * dx, y + 7 * dy), (x + 11 * dx, y + 11 * dy), 2)


def label(surface, font, text, x, y, color):
    image = font.render(text, True, color)
    surface.blit(image, image.get_rect(center=(x, y)))


class TronArena:
    game = "Tron Arena"

    def __init__(self, difficulty, mode, *, appearance=None, audio=None):
        self.difficulty, self.mode = difficulty, mode
        self.two_player = mode == TWO_PLAYERS
        self.appearance = appearance if appearance is not None else Appearance()
        self.audio = audio
        self.grids = (make_grid(), make_grid(light=True))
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
        self.countdown_number = None
        self.impacts = ()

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
                if self.audio is not None:
                    self.audio.play("tron_start")
            else:
                # Both modes share the same collision rules. Only the source of the second turn changes.
                player, opponent = self.round.player, self.round.ai
                player_head, opponent_head = player.head, opponent.head
                player_heading, opponent_heading = player.direction, opponent.direction
                opponent_turn = self.opponent_turn if self.two_player else self.round.ai_direction(self.difficulty)
                self.result = self.round.step(self.turn, opponent_turn)
                self.turn = None
                self.opponent_turn = None
                if self.result is None:
                    if self.audio is not None:
                        if player.direction != player_heading:
                            self.audio.play("tron_turn", variant=0)
                        if self.two_player and opponent.direction != opponent_heading:
                            self.audio.play("tron_turn", variant=1)
                    self.remaining_ms = STEP_MS
                    continue
                self.mark_impacts(player_head, opponent_head)
                if self.audio is not None:
                    self.audio.play("tron_crash")
                # Only a round winner scores. A draw still shows the result before the next round.
                if self.result != "draw":
                    self.scores[self.result] += 1
                    if self.scores[self.result] == WINS:
                        self.phase = "match_over"
                        self.remaining_ms = 0
                        if self.audio is not None:
                            self.audio.play("tron_match", variant=int(self.result == "ai"))
                        return
                self.phase = "round_over"
                self.remaining_ms = RESULT_MS
        self.remaining_ms -= elapsed_ms
        if self.phase == "countdown":
            number = (self.remaining_ms + 999) // 1000
            if self.audio is not None and number != self.countdown_number:
                self.audio.play("tron_count")
            self.countdown_number = number

    def mark_impacts(self, player_head, opponent_head):
        p1 = neighbor(player_head, self.round.player.direction)
        p2 = neighbor(opponent_head, self.round.ai.direction)
        if self.result == "player":
            self.impacts = ((p2, 1),)
        elif self.result == "ai":
            self.impacts = ((p1, 0),)
        elif p1 == p2:
            self.impacts = ((p1, None),)
        else:
            self.impacts = ((p1, 0), (p2, 1))

    def draw(self, surface, fonts):
        palette = self.appearance.colors
        rider_colors = LIGHT_RIDERS if self.appearance.light else (CYAN, ORANGE)
        surface.fill(palette.background)
        self.draw_score(surface, fonts, rider_colors)
        surface.blit(self.grids[self.appearance.light], FIELD)
        # Keep the riders and the trail glow inside the board.
        surface.set_clip(FIELD)
        player, opponent = self.round.player, self.round.ai
        draw_cycle(surface, player, self.turn or player.direction, rider_colors[0])
        draw_cycle(surface, opponent, self.opponent_turn or opponent.direction, rider_colors[1])
        for cell, rider in self.impacts:
            draw_impact(surface, cell, palette.ink if rider is None else rider_colors[rider])
        surface.set_clip(None)
        pygame.draw.rect(surface, palette.border, FIELD.inflate(4, 4), 2)
        for x, sign, color in ((FIELD.left - 2, 1, rider_colors[0]), (FIELD.right + 1, -1, rider_colors[1])):
            for y, dy in ((FIELD.top - 2, 1), (FIELD.bottom + 1, -1)):
                pygame.draw.lines(surface, color, False, [(x, y + dy * 15), (x, y), (x + sign * 24, y)], 3)
        self.draw_overlay(surface, fonts, rider_colors)
        self.draw_controls(surface, fonts[2])

    def draw_score(self, surface, fonts, rider_colors):
        title, body, small = fonts
        palette = self.appearance.colors
        cyan, orange = rider_colors
        name = body.render(self.game, True, palette.ink)
        surface.blit(name, name.get_rect(midleft=(25, 39)))
        names = ("P1", "P2") if self.two_player else ("You", "CPU")
        for key, name, sign, color in (("player", names[0], -1, cyan), ("ai", names[1], 1, orange)):
            x = 480 + sign * 105
            label(surface, small, name, x, 30, color)
            for i in range(WINS):
                tint = color if i < self.scores[key] else palette.card
                pygame.draw.rect(surface, tint, (x - 26 + i * 19, 47, 15, 5))
            label(surface, title, str(self.scores[key]), 480 + sign * 40, 40, color)
        for y in (33, 47):
            pygame.draw.circle(surface, palette.muted, (480, y), 3)
        mode = "2 players" if self.two_player else f"Solo  /  {self.difficulty}"
        mode_image = small.render(mode, True, palette.muted)
        surface.blit(mode_image, mode_image.get_rect(midright=(FIELD.right, 39)))

    def draw_overlay(self, surface, fonts, rider_colors):
        if not self.paused and self.phase == "playing":
            return
        title, body, small = fonts
        palette = self.appearance.colors
        cyan, orange = rider_colors
        x, y = FIELD.center
        panel = pygame.Rect(0, 0, 320, 166) if self.paused else pygame.Rect(0, 0, 300, 112)
        panel.center = x, y
        if self.result and not self.paused:
            # Keep the final positions visible, especially after head-on collisions.
            heads = [center(self.round.player.head), center(self.round.ai.head)]
            heads.extend(center(cell) for cell, _ in self.impacts)
            for y in (FIELD.centery, FIELD.top + 68, FIELD.bottom - 68):
                panel.centery = y
                if not any(panel.inflate(20, 20).collidepoint(head) for head in heads):
                    break
        pygame.draw.rect(surface, palette.panel, panel, border_radius=6)
        pygame.draw.rect(surface, palette.border, panel, 2, border_radius=6)
        if self.paused:
            label(surface, body, "Match paused", x, y - 51, palette.ink)
            for restart, text in enumerate(("Resume", "Restart match")):
                top = y - 18 + restart * 44
                selected = self.restart_selected == restart
                if selected:
                    pygame.draw.rect(surface, palette.selection, (x - 129, top, 258, 37), border_radius=4)
                label(surface, small, text, x, top + 19, palette.selected_ink if selected else palette.ink)
        elif self.phase == "countdown":
            label(surface, small, f"First to {WINS}", x, y - 26, palette.muted)
            label(surface, title, str((self.remaining_ms + 999) // 1000), x, y + 15, palette.ink)
        elif self.phase == "match_over":
            label(surface, small, "Match over", x, y - 25, palette.muted)
            won = self.result == "player"
            if self.two_player:
                text = "P1 wins" if won else "P2 wins"
            else:
                text = "You win" if won else "CPU wins"
            label(surface, title, text, x, y + 15, cyan if won else orange)
        else:
            text, color = {"player": ("P1 takes the round" if self.two_player else "Round won", cyan),
                           "ai": ("P2 takes the round" if self.two_player else "Round lost", orange),
                           "draw": ("Double crash", palette.ink)}[self.result]
            label(surface, body, text, x, y - 13, color)
            label(surface, small, "Next round", x, y + 23, palette.muted)

    def draw_controls(self, surface, font):
        palette = self.appearance.colors

        def hint(x, keys, action):
            width = font.size(keys)[0] + 20
            pygame.draw.rect(surface, palette.card, (x, 498, width, 30), border_radius=4)
            label(surface, font, keys, x + width // 2, 514, palette.ink)
            label(surface, font, action, x + width + 10 + font.size(action)[0] // 2, 514, palette.muted)

        if self.phase == "match_over":
            hint(25, "Enter / B1", "Restart match")
        elif self.two_player and not self.paused:
            hint(25, "Arrows / pad 1", "P1")
            hint(250, "WASD / pad 2", "P2")
            hint(460, "Enter / B1", "Pause")
        else:
            hint(25, "Arrows / stick", "Choose" if self.paused else "Steer")
            hint(363, "Enter / B1", "Select" if self.paused else "Pause")
        hint(710, "Esc / B2", "Menu")
