"""Retro Racers scene and procedurally drawn circuit."""
from random import Random

import pygame

from racers import FORWARD, GATES, GRID, LAPS, N, PATH, ROAD_HALF, SIDE, Race


INK = (9, 17, 33)
WHITE = (240, 246, 255)
MUTED = (155, 176, 202)
CYAN = (41, 237, 255)
COLORS = (CYAN, (255, 75, 76), (255, 206, 47), (184, 112, 255))
NAMES = ("YOU", "RED", "GOLD", "VIOLET")


def label(surface, font, text, x, y, color=WHITE):
    image = font.render(text, True, color)
    surface.blit(image, image.get_rect(center=(x, y)))


def clock_text(ms):
    # Show elapsed time as minutes:seconds.hundredths.
    return f"{ms // 60000}:{ms // 1000 % 60:02}.{ms // 10 % 100:02}"


def make_car(color):
    # Draw a right-facing car on a transparent surface so it can rotate during play.
    car = pygame.Surface((30, 18), pygame.SRCALPHA)
    shade = tuple(c // 2 for c in color)
    light = tuple((255 + c) // 2 for c in color)
    for y in (0, 13):
        for x in (4, 20):
            pygame.draw.rect(car, INK, (x, y, 7, 5), border_radius=1)
    pygame.draw.rect(car, INK, (0, 1, 30, 16), border_radius=5)
    pygame.draw.rect(car, color, (1, 2, 28, 14), border_radius=4)
    pygame.draw.rect(car, shade, (3, 14, 23, 2))
    pygame.draw.rect(car, light, (3, 2, 23, 2))
    pygame.draw.rect(car, INK, (7, 4, 14, 10), border_radius=3)
    pygame.draw.polygon(car, (63, 117, 153), [(16, 5), (19, 6), (19, 11), (16, 12)])
    pygame.draw.rect(car, color, (10, 5, 6, 8))
    pygame.draw.rect(car, light, (10, 5, 6, 2))
    pygame.draw.rect(car, INK, (1, 2, 3, 14))
    pygame.draw.rect(car, shade, (1, 3, 2, 12))
    for y in (4, 11):
        pygame.draw.rect(car, WHITE, (26, y, 2, 3))
        pygame.draw.rect(car, (255, 53, 67), (4, y, 2, 3))
    return car


def make_circuit():
    """Draw the stationary scenery once per scene, using a local random source."""
    # A fixed seed gives every race the same scenery and keeps it separate from gameplay RNG.
    rng = Random(21)
    field = pygame.Surface((960, 540))
    field.fill((32, 113, 84))
    for x in range(-540, 960, 54):
        pygame.draw.line(field, (36, 121, 88), (x, 0), (x + 540, 540), 26)
    for _ in range(2200):
        x, y = rng.randrange(960), rng.randrange(540)
        pygame.draw.rect(field, rng.choice(((31, 98, 79), (52, 141, 91))), (x, y, 3, 2))

    # Clusters of trees and a grandstand in the infield.
    for cx, cy, width, height in ((246, 269, 88, 52), (722, 262, 82, 50),
                                   (477, 454, 82, 44), (15, 98, 50, 42),
                                   (940, 100, 54, 35), (20, 473, 52, 36), (942, 477, 53, 43)):
        trees = [(cx + rng.randint(-width, width), cy + rng.randint(-height, height))
                 for _ in range(30)]
        for x, y in sorted(trees, key=lambda p: p[1]):
            r = rng.randint(8, 15)
            pygame.draw.circle(field, (16, 73, 62), (x + 3, y + 5), r + 2)
            pygame.draw.circle(field, (15, 84, 61), (x, y), r)
            pygame.draw.circle(field, (46, 149, 78), (x - 2, y - 2), r - 2)
            pygame.draw.circle(field, (93, 179, 84), (x - 4, y - 5), r // 2)
    pygame.draw.rect(field, (20, 60, 59), (368, 201, 230, 46))
    pygame.draw.rect(field, (68, 87, 105), (365, 196, 230, 46))
    for y in range(208, 238, 8):
        for x in range(371, 594, 7):
            pygame.draw.rect(field, rng.choice((*COLORS, WHITE, INK)), (x, y, 4, 5))
    pygame.draw.rect(field, (199, 222, 222), (363, 195, 234, 8))

    # Use the same centerline as the road physics. Move sideways from it to draw each edge.
    normals = [(PATH[(i + 1) % len(PATH)] - PATH[i - 1]).normalize().rotate(90)
               for i in range(len(PATH))]

    def edge(width):
        points = [p + n * width for p, n in zip(PATH, normals)]
        return points + [points[0]]

    def band(width, color):
        pygame.draw.polygon(field, color, edge(-width) + edge(width)[::-1])

    band(55, (17, 76, 62))
    band(53, (27, 38, 51))
    band(51, WHITE)
    for sign in (-1, 1):
        outer, inner = edge(51 * sign), edge(45 * sign)
        for i in range(0, len(PATH), 8):
            pygame.draw.polygon(field, (235, 65, 68), outer[i:i+5] + inner[i:i+5][::-1])
    band(ROAD_HALF, (37, 46, 60))
    band(44, (75, 83, 95))
    band(39, (67, 75, 88))
    for i in range(0, len(PATH), 6):
        pygame.draw.lines(field, (139, 149, 157), False, PATH[i:i+3], 2)
    for x, y in GRID:
        pygame.draw.lines(field, (199, 210, 216), False,
                          [(x + 15, y - 11), (x - 17, y - 11), (x - 17, y + 11), (x + 15, y + 11)], 2)
    for row in range(14):
        for col in range(3):
            color = WHITE if (row + col) % 2 else INK
            pygame.draw.rect(field, color, (441 + col * 6, 91 + row * 6, 6, 6))
    return field


class RetroRacers:
    game = "Retro Racers"

    def __init__(self, difficulty, mode, controls):
        self.difficulty, self.mode = difficulty, mode
        self.controls = controls
        self.circuit = make_circuit()
        self.sprites = [make_car(color) for color in COLORS]
        self.restart()

    def restart(self):
        # Reset the race state and keep the track image and car sprites.
        self.race = Race(self.difficulty)
        self.paused = False
        self.restart_selected = False

    def handle(self, action, app):
        # This handles one-off actions. Driving is read separately in update().
        if action == "back":
            app.scene = app.menu
        elif action == "select":
            if self.race.finished or self.restart_selected:
                self.restart()
            else:
                self.paused = not self.paused
        elif self.paused and action in ("up", "down"):
            self.restart_selected = not self.restart_selected

    def update(self, elapsed_ms):
        if not self.paused and not self.race.finished:
            # drive() gives (throttle, steering). Unpack them into the simulation.
            self.race.update(elapsed_ms, *self.controls.drive())

    def draw(self, surface, fonts):
        surface.blit(self.circuit, (0, 0))
        player = self.race.player
        if player.finish_ms is None:
            self.draw_gate(surface, player.passed % N)
        for car in reversed(self.race.cars):
            if car.finish_ms is not None:
                continue
            # Pygame rotates images counterclockwise. Race angles increase clockwise.
            image = pygame.transform.rotate(self.sprites[car.number], -car.angle)
            rect = image.get_rect(center=car.pos)
            pygame.draw.ellipse(surface, (28, 38, 48), rect.move(2, 3).inflate(-2, -2))
            surface.blit(image, rect)
        if player.finish_ms is None:
            x, y = player.pos
            # Move the player's arrow below the car if the top edge or a rival is in the way.
            below = y < 90 or (y < 470 and any(
                car.finish_ms is None and car.pos.distance_to((x, y - 20)) < 20
                for car in self.race.cars[1:]))
            side = 1 if below else -1
            for width, color in ((9, INK), (6, CYAN)):
                base = y + side * (17 + width)
                tip = y + side * (23 - width)
                pygame.draw.polygon(surface, color, [(x - width, base), (x + width, base), (x, tip)])
        self.draw_hud(surface, fonts)
        if self.paused:
            self.draw_pause(surface, fonts)
        elif player.finish_ms is not None:
            self.draw_results(surface, fonts)
        elif self.race.countdown_ms:
            pygame.draw.rect(surface, INK, (375, 195, 210, 48), border_radius=5)
            seconds = (self.race.countdown_ms + 999) // 1000
            for i in range(3):
                color = (255, 64, 65) if i < seconds else (49, 59, 79)
                pygame.draw.circle(surface, color, (404 + 35 * i, 219), 12)
            label(surface, fonts[1], str(seconds), 543, 220)

    def draw_gate(self, surface, i):
        # Cyan markers show the next required crossing and its direction.
        center, forward, side = GATES[i], FORWARD[i], SIDE[i]
        for sign in (-1, 1):
            p = center + side * (sign * (ROAD_HALF - 7))
            for width, color in ((7, INK), (3, CYAN)):
                for offset in (-5, 5):
                    base = p + forward * (offset - 4)
                    points = [base - side * 7, base + forward * 7, base + side * 7]
                    pygame.draw.lines(surface, color, False, points, width)

    def draw_hud(self, surface, fonts):
        _, body, small = fonts
        race = self.race
        player = race.player
        pygame.draw.rect(surface, INK, (0, 0, 960, 63))
        for row in range(4):
            for col in range(5):
                if (row + col) % 2 == 0:
                    pygame.draw.rect(surface, CYAN, (22 + col * 7 - row * 2, 17 + row * 7, 7, 7))
        label(surface, body, "RETRO RACERS", 173, 22)
        label(surface, small, self.difficulty.upper(), 173, 47, MUTED)
        # laps counts completed laps. The display shows the lap the player is driving.
        stats = ((342, "POSITION", f"{race.standings().index(player) + 1} / 4"),
                 (488, "LAP", f"{min(player.laps + 1, LAPS)} / {LAPS}"),
                 (648, "SPEED", f"{round(player.speed)} KM/H"),
                 (846, "TIME", clock_text(player.finish_ms or race.elapsed_ms)))
        for x, caption, value in stats:
            label(surface, small, caption, x, 17, MUTED)
            label(surface, body, value, x, 44, CYAN if caption == "POSITION" else WHITE)

        pygame.draw.rect(surface, INK, (0, 497, 960, 43))
        if self.paused:
            hints = ("Up / Down   Choose", "Enter / B1   Select")
        elif race.finished:
            hints = ("Enter / B1   Restart race",)
        elif player.finish_ms is not None:
            hints = ("Waiting for finishers",)
        elif player.missed_gate:
            hints = ("Missed gate! Follow the cyan arrows", "Enter / B1   Pause")
        else:
            hints = ("Up / W   Accelerate", "Down / S   Brake", "Left / Right   Steer", "Enter / B1   Pause")
        hints += ("Esc / B2   Menu",)
        for i, text in enumerate(hints):
            label(surface, small, text, int((i + 0.5) * 960 / len(hints)), 519, WHITE)

    def draw_pause(self, surface, fonts):
        pygame.draw.rect(surface, INK, (315, 195, 330, 170), border_radius=7)
        label(surface, fonts[1], "PAUSED", 480, 228)
        for i, text in enumerate(("RESUME", "RESTART RACE")):
            selected = self.restart_selected == i
            y = 279 + i * 44
            if selected:
                pygame.draw.rect(surface, CYAN, (350, y - 19, 260, 38), border_radius=4)
            label(surface, fonts[2], text, 480, y, INK if selected else WHITE)

    def draw_results(self, surface, fonts):
        pygame.draw.rect(surface, INK, (260, 128, 440, 290), border_radius=7)
        # The panel opens when the player finishes and becomes final when all cars finish.
        title = "FINAL STANDINGS" if self.race.finished else "FINISHED"
        label(surface, fonts[1], title, 480, 167)
        for rank, car in enumerate(self.race.standings(), 1):
            y = 174 + rank * 50
            if car is self.race.player:
                pygame.draw.rect(surface, (21, 61, 77), (279, y - 22, 402, 44), border_radius=4)
            label(surface, fonts[1], str(rank), 308, y)
            surface.blit(self.sprites[car.number], (342, y - 9))
            label(surface, fonts[2], NAMES[car.number], 447, y, COLORS[car.number])
            time = clock_text(car.finish_ms) if car.finish_ms is not None else f"LAP {car.laps + 1}"
            label(surface, fonts[1], time, 597, y)
