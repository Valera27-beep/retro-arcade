"""Retro Racers scene and procedurally drawn circuit."""
from random import Random

import pygame

from appearance import Appearance
from racers import FORWARD, GATES, GRID, LAPS, MAX_SPEED, N, PATH, ROAD_HALF, SIDE, Race, on_track


INK = (9, 17, 33)
WHITE = (240, 246, 255)
CYAN = (41, 237, 255)
COLORS = (CYAN, (255, 75, 76), (255, 206, 47), (184, 112, 255))
LIGHT_LABELS = ("#00676d", "#a5202b", "#825100", "#703da5")
NAMES = ("YOU", "RED", "GOLD", "VIOLET")
GO_MS = 650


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


def make_circuit(light=False):
    """Draw the stationary scenery once per scene, using a local random source."""
    # A fixed seed gives every race the same scenery and keeps it separate from gameplay RNG.
    rng = Random(21)
    field = pygame.Surface((960, 540))
    grass, stripe, flecks = (("#ccd8ac", "#c0d0a2", ("#abba8d", "#d8dfb7")) if light
                           else ("#557349", "#5a7b4e", ("#4d6745", "#658457")))
    field.fill(grass)
    for x in range(-540, 960, 54):
        pygame.draw.line(field, stripe, (x, 0), (x + 540, 540), 26)
    for _ in range(2200):
        x, y = rng.randrange(960), rng.randrange(540)
        pygame.draw.rect(field, rng.choice(flecks), (x, y, 3, 2))

    # Trees, the grandstand and the service vehicles sit inside the circuit.
    for cx, cy, width, height in ((246, 269, 88, 52), (722, 262, 82, 50),
                                   (477, 454, 82, 44), (15, 98, 50, 42),
                                   (940, 100, 54, 35), (20, 473, 52, 36), (942, 477, 53, 43)):
        trees = [(cx + rng.randint(-width, width), cy + rng.randint(-height, height))
                 for _ in range(30)]
        for x, y in sorted(trees, key=lambda p: p[1]):
            r = rng.randint(8, 15)
            pygame.draw.circle(field, "#385343", (x + 3, y + 5), r + 2)
            pygame.draw.circle(field, "#3e5e3c", (x, y), r)
            pygame.draw.circle(field, "#578044", (x - 2, y - 2), r - 2)
            pygame.draw.circle(field, "#729752", (x - 4, y - 5), r // 2)
    pygame.draw.rect(field, "#465644", (369, 208, 233, 43))
    pygame.draw.rect(field, "#4e5151", (365, 196, 230, 46))
    for y in range(208, 238, 8):
        for x in range(371, 594, 7):
            pygame.draw.rect(field, rng.choice(("#b9ae88", "#9d5450", "#6e959d", "#424644")), (x, y, 4, 5))
    pygame.draw.rect(field, "#ebdbc0", (363, 195, 234, 8))
    for x in (375, 586):
        pygame.draw.rect(field, "#252f2c", (x, 201, 4, 42))
    pygame.draw.rect(field, "#7b7963", (275, 193, 85, 24), border_radius=3)
    for x, y, color in ((285, 198, "#dfd6b7"), (325, 201, "#c27755")):
        pygame.draw.rect(field, "#3e4239", (x + 2, y + 2, 28, 12), border_radius=2)
        pygame.draw.rect(field, color, (x, y, 27, 11), border_radius=2)
        pygame.draw.rect(field, "#4a5759", (x + 18, y + 1, 4, 9))

    # Use the same centerline as the road physics. Move sideways from it to draw each edge.
    normals = [(PATH[(i + 1) % len(PATH)] - PATH[i - 1]).normalize().rotate(90)
               for i in range(len(PATH))]

    def edge(width):
        points = [p + n * width for p, n in zip(PATH, normals)]
        return points + [points[0]]

    def band(width, color):
        pygame.draw.polygon(field, color, edge(-width) + edge(width)[::-1])

    band(55, "#3b5140")
    band(53, "#3c403e")
    band(51, "#e5ddc8")
    for sign in (-1, 1):
        outer, inner = edge(51 * sign), edge(45 * sign)
        for i in range(0, len(PATH), 8):
            pygame.draw.polygon(field, "#b75048", outer[i:i+5] + inner[i:i+5][::-1])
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

    def __init__(self, difficulty, mode, controls, *, appearance=None, audio=None):
        self.difficulty, self.mode = difficulty, mode
        self.controls = controls
        self.appearance = appearance if appearance is not None else Appearance()
        self.audio = audio
        self.circuits = {self.appearance.light: make_circuit(self.appearance.light)}
        self.sprites = [make_car(color) for color in COLORS]
        self.restart()

    def restart(self):
        if self.audio is not None:
            self.audio.set_engine()
        self.race = Race(self.difficulty)
        self.paused = False
        self.restart_selected = False
        self.lights = None
        self.go_ms = 0
        self.off_road = False
        self.braking = False
        self.last_bump_ms = -300

    def handle(self, action, app):
        # This handles one-off actions. Driving is read separately in update().
        if action == "back":
            if self.audio is not None:
                self.audio.set_engine()
            app.scene = app.menu
        elif action == "select":
            if self.race.finished or self.restart_selected:
                self.restart()
            else:
                self.paused = not self.paused
                if self.paused and self.audio is not None:
                    self.audio.set_engine()
        elif self.paused and action in ("up", "down"):
            self.restart_selected = not self.restart_selected

    def update(self, elapsed_ms):
        race = self.race
        if self.paused or race.finished:
            return
        player = race.player
        countdown = race.countdown_ms
        previous = (player.speed, player.laps, player.missed_gate, player.finish_ms,
                    race.last_player_impact_ms)
        throttle, steering = self.controls.drive()
        race.update(elapsed_ms, throttle, steering)
        lights = (race.countdown_ms + 999) // 1000
        if lights == 0 and countdown:
            self.go_ms = max(0, GO_MS - (elapsed_ms - countdown))
        else:
            self.go_ms = max(0, self.go_ms - elapsed_ms)
        if self.audio is not None:
            self.update_audio(lights, throttle, previous)
        self.lights = lights

    def update_audio(self, lights, throttle, previous):
        race = self.race
        player = race.player
        if lights:
            if lights != self.lights:
                self.audio.play("race_count")
            return
        if self.lights != 0:
            self.audio.play("race_start")

        old_speed, old_laps, old_missed_gate, old_finish, old_impact = previous
        if player.finish_ms is not None:
            if old_finish is None:
                self.audio.set_engine()
                self.audio.play("race_finish")
            return
        if player.laps > old_laps:
            self.audio.play("race_lap")
        elif player.missed_gate and not old_missed_gate:
            self.audio.play("race_missed")

        impact = race.last_player_impact_ms
        if impact != old_impact and impact - self.last_bump_ms >= 300:
            self.audio.play("race_bump")
            self.last_bump_ms = impact

        off_road = player.speed >= 35 and not on_track(player.pos)
        if off_road and not self.off_road:
            self.audio.play("race_gravel")
        braking = throttle < -0.5
        if braking and not self.braking and old_speed >= 90 and not off_road:
            self.audio.play("race_skid")
        self.off_road = off_road
        self.braking = braking
        speed = player.speed / MAX_SPEED
        revs = min(1.0, speed * 0.88 + max(throttle, 0) * 0.12)
        self.audio.set_engine(volume=0.16 + 0.26 * speed, intensity=revs)

    def draw(self, surface, fonts):
        light = self.appearance.light
        if light not in self.circuits:
            self.circuits[light] = make_circuit(light)
        surface.blit(self.circuits[light], (0, 0))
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
        elif self.race.countdown_ms or self.go_ms:
            self.draw_lights(surface, fonts[1])

    def draw_lights(self, surface, font):
        seconds = (self.race.countdown_ms + 999) // 1000
        pygame.draw.rect(surface, "#222521", (384, 202, 192, 45), border_radius=3)
        pygame.draw.rect(surface, "#c2ad86", (384, 202, 192, 45), 2, border_radius=3)
        for i in range(3):
            x = 405 + 29 * i
            pygame.draw.circle(surface, "#101311", (x, 224), 11)
            if i < seconds:
                pygame.draw.circle(surface, "#e75b4b", (x, 224), 7)
            elif not seconds:
                pygame.draw.circle(surface, "#b7d776", (x, 224), 7)
        label(surface, font, str(seconds) if seconds else "Go!", 531, 225, "#eee3cb")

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
        palette = self.appearance.colors
        race = self.race
        player = race.player
        pygame.draw.rect(surface, palette.panel, (0, 0, 960, 63))
        for row in range(4):
            for col in range(5):
                if (row + col) % 2 == 0:
                    pygame.draw.rect(surface, palette.accent, (22 + col * 7 - row * 2, 17 + row * 7, 7, 7))
        label(surface, body, "Retro Racers", 173, 22, palette.ink)
        label(surface, small, self.difficulty, 173, 47, palette.muted)
        # laps counts completed laps. The display shows the lap the player is driving.
        stats = ((342, "Position", f"{race.standings().index(player) + 1} / 4"),
                 (488, "Lap", f"{min(player.laps + 1, LAPS)} / {LAPS}"),
                 (648, "Speed", f"{round(player.speed)} km/h"),
                 (846, "Time", clock_text(player.finish_ms or race.elapsed_ms)))
        for x, caption, value in stats:
            label(surface, small, caption, x, 17, palette.muted)
            label(surface, body, value, x, 44, palette.accent if caption == "Position" else palette.ink)

        pygame.draw.rect(surface, palette.panel, (0, 497, 960, 43))
        if self.paused:
            hints = ("Up / Down   Choose", "Enter / B1   Select")
        elif race.finished:
            hints = ("Enter / B1   Restart race",)
        elif player.finish_ms is not None:
            hints = ("The other drivers are still on track",)
        elif player.missed_gate:
            hints = ("Missed gate. Follow the arrows.", "Enter / B1   Pause")
        else:
            hints = ("Up / W   Gas", "Down / S   Brake", "Left / Right or A / D   Steer", "Enter / B1   Pause")
        hints += ("Esc / B2   Menu",)
        widths = [small.size(text)[0] for text in hints]
        gap = (surface.get_width() - sum(widths)) // (len(hints) + 1)
        x = gap
        for text, width in zip(hints, widths):
            label(surface, small, text, x + width // 2, 519, palette.ink)
            x += width + gap

    def draw_pause(self, surface, fonts):
        palette = self.appearance.colors
        pygame.draw.rect(surface, palette.panel, (315, 195, 330, 170), border_radius=7)
        label(surface, fonts[1], "Race paused", 480, 228, palette.ink)
        for i, text in enumerate(("Resume", "Restart race")):
            selected = self.restart_selected == i
            y = 279 + i * 44
            if selected:
                pygame.draw.rect(surface, palette.selection, (350, y - 19, 260, 38), border_radius=4)
            label(surface, fonts[2], text, 480, y, palette.selected_ink if selected else palette.ink)

    def draw_results(self, surface, fonts):
        palette = self.appearance.colors
        name_colors = LIGHT_LABELS if self.appearance.light else COLORS
        pygame.draw.rect(surface, palette.panel, (260, 128, 440, 290), border_radius=7)
        # The panel opens when the player finishes and becomes final when all cars finish.
        title = "Race results" if self.race.finished else "Across the line"
        label(surface, fonts[1], title, 480, 167, palette.ink)
        for rank, car in enumerate(self.race.standings(), 1):
            y = 174 + rank * 50
            if car is self.race.player:
                pygame.draw.rect(surface, palette.card, (279, y - 22, 402, 44), border_radius=4)
            label(surface, fonts[1], str(rank), 308, y, palette.ink)
            surface.blit(self.sprites[car.number], (342, y - 9))
            label(surface, fonts[2], NAMES[car.number], 447, y, name_colors[car.number])
            time = clock_text(car.finish_ms) if car.finish_ms is not None else f"Lap {car.laps + 1}"
            label(surface, fonts[1], time, 597, y, palette.ink)
