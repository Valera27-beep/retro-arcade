"""Retro Arcade: a small, offline Pygame scene-based arcade shell."""
import pygame

from racers_scene import RetroRacers
from tron_scene import TWO_PLAYERS, TronArena

# The menu and both games draw on a 960×540 canvas at any window size.
WIDTH, HEIGHT = 960, 540
GAMES = (RetroRacers.game, TronArena.game)
DIFFICULTIES = ("Easy", "Medium", "Hard")
MODES = ("Single Player", TWO_PLAYERS)


class Input:
    """Provide one-shot scene actions and continuous directions for driving."""

    # Map keyboard keys to the same actions that the controller sends.
    WASD = {pygame.K_w: "up", pygame.K_s: "down", pygame.K_a: "left", pygame.K_d: "right"}
    WASD_POSITIONS = {
        pygame.KSCAN_W: pygame.K_w,
        pygame.KSCAN_A: pygame.K_a,
        pygame.KSCAN_S: pygame.K_s,
        pygame.KSCAN_D: pygame.K_d,
    }
    KEYS = {**WASD, pygame.K_UP: "up", pygame.K_DOWN: "down",
            pygame.K_LEFT: "left", pygame.K_RIGHT: "right", pygame.K_RETURN: "select",
            pygame.K_SPACE: "select", pygame.K_ESCAPE: "back", pygame.K_F11: "fullscreen"}

    def __init__(self):
        pygame.joystick.init()
        self.joysticks = {}
        self.joystick_slots = [None, None]
        self.held = set()
        self.axes = {}
        self.hats = {}
        for index in range(pygame.joystick.get_count()):
            self.add(index)

    def add(self, index):
        joystick = pygame.joystick.Joystick(index)
        joystick.init()
        self.joysticks[joystick.get_instance_id()] = joystick
        self.fill_joystick_slots()

    def fill_joystick_slots(self):
        # Keep each connected controller in its existing slot when its neighbor unplugs.
        unassigned = iter(device for device in self.joysticks if device not in self.joystick_slots)
        for slot, device in enumerate(self.joystick_slots):
            if device not in self.joysticks:
                self.joystick_slots[slot] = next(unassigned, None)

    def drive(self):
        """Return signed throttle (up positive) and steering (right positive)."""
        # Held keys let the player accelerate and steer at the same time.
        held = {self.KEYS[key] for key in self.held}
        steer = ("right" in held) - ("left" in held)
        throttle = ("up" in held) - ("down" in held)
        for x, y in self.hats.values():
            steer = steer or x
            throttle = throttle or y
        # Ignore small stick movements so the car does not steer on its own.
        for (_, axis), value in self.axes.items():
            if abs(value) < 0.15:
                continue
            if axis == 0 and abs(value) > abs(steer):
                steer = value
            if axis == 1 and abs(value) > abs(throttle):
                throttle = -value
        return throttle, steer

    @staticmethod
    def axis_direction(value):
        return 1 if value > 0.6 else -1 if value < -0.6 else 0

    def joystick_actions(self, directions, instance_id, two_player):
        if not two_player or instance_id == self.joystick_slots[0]:
            return directions
        if instance_id == self.joystick_slots[1]:
            return [f"p2_{direction}" for direction in directions]
        return []

    def key_for_event(self, event):
        if event.key in self.KEYS:
            return event.key
        # Some layouts report a different key code for the same physical WASD key.
        return self.WASD_POSITIONS.get(getattr(event, "scancode", 0), event.key)

    def actions(self, events, *, two_player=False):
        # The menu and Tron use actions that fire once per press or stick movement.
        actions = []
        for event in events:
            if event.type == pygame.QUIT:
                actions.append("quit")
            elif event.type == pygame.KEYDOWN and not getattr(event, "repeat", False):
                key = self.key_for_event(event)
                action = self.KEYS.get(key)
                if action:
                    if two_player and key in self.WASD:
                        action = f"p2_{action}"
                    actions.append(action)
                    self.held.add(key)
            elif event.type == pygame.KEYUP:
                self.held.discard(self.key_for_event(event))
            elif event.type == pygame.WINDOWFOCUSLOST:
                # Clear held input when the window loses focus to prevent stuck controls.
                self.held.clear()
                self.axes.clear()
                self.hats.clear()
            elif event.type == pygame.JOYDEVICEADDED:
                self.add(event.device_index)
            elif event.type == pygame.JOYDEVICEREMOVED:
                self.joysticks.pop(event.instance_id, None)
                self.fill_joystick_slots()
                self.axes = {key: value for key, value in self.axes.items() if key[0] != event.instance_id}
                self.hats = {key: value for key, value in self.hats.items() if key[0] != event.instance_id}
            elif event.type == pygame.JOYBUTTONDOWN:
                if event.button in (0, 1):
                    actions.append("select" if event.button == 0 else "back")
            elif event.type == pygame.JOYHATMOTION:
                key = (event.instance_id, event.hat)
                old = self.hats.get(key, (0, 0))
                x, y = event.value
                directions = []
                if x != old[0] and x:
                    directions.append("right" if x > 0 else "left")
                if y != old[1] and y:
                    directions.append("up" if y > 0 else "down")
                actions.extend(self.joystick_actions(directions, event.instance_id, two_player))
                self.hats[key] = event.value
            elif event.type == pygame.JOYAXISMOTION and event.axis in (0, 1):
                # Fire an action at the stick threshold. Save its exact position for driving.
                key = (event.instance_id, event.axis)
                direction = self.axis_direction(event.value)
                if direction and direction != self.axis_direction(self.axes.get(key, 0)):
                    action = (("right" if direction > 0 else "left") if event.axis == 0
                              else ("down" if direction > 0 else "up"))
                    actions.extend(self.joystick_actions([action], event.instance_id, two_player))
                self.axes[key] = event.value
        return actions


class Menu:
    def __init__(self):
        self.row = 0
        # Selected indexes for game, difficulty and mode. Medium is the default difficulty.
        self.values = [0, 1, 0]

    def choices(self):
        tron_selected = GAMES[self.values[0]] == TronArena.game
        two_player = tron_selected and MODES[self.values[2]] == TWO_PLAYERS
        return GAMES, () if two_player else DIFFICULTIES, MODES if tron_selected else ()

    def handle(self, action, app):
        options = self.choices()
        if action in ("up", "down"):
            rows = [i for i, choices in enumerate(options) if choices] + [3]
            offset = -1 if action == "up" else 1
            self.row = rows[(rows.index(self.row) + offset) % len(rows)]
        elif action in ("left", "right") and self.row < 3:
            choices = options[self.row]
            if choices:
                offset = -1 if action == "left" else 1
                self.values[self.row] = (self.values[self.row] + offset) % len(choices)
        elif action == "select" and self.row == 3:
            # START opens a new game scene with the selected settings.
            game, difficulty = GAMES[self.values[0]], DIFFICULTIES[self.values[1]]
            if game == TronArena.game:
                app.scene = TronArena(difficulty, MODES[self.values[2]])
            else:
                app.scene = RetroRacers(difficulty, MODES[0], app.input)
        elif action == "back":
            app.running = False

    def draw(self, surface, fonts):
        title, body, small = fonts
        surface.fill((12, 16, 34))
        center_text(surface, title, "RETRO ARCADE", (480, 70), (72, 229, 222))
        labels = ("GAME", "DIFFICULTY", "MODE")
        options = self.choices()
        y = 175 if all(options) else 205
        for i, (label, choices) in enumerate(zip(labels, options)):
            if not choices:
                continue
            text = f"{label}:  < {choices[self.values[i]]} >"
            color = (255, 218, 90) if self.row == i else (225, 230, 245)
            center_text(surface, body, ("> " if self.row == i else "") + text, (480, y), color)
            y += 65
        center_text(surface, body, "> START" if self.row == 3 else "START", (480, 390),
                    (255, 218, 90) if self.row == 3 else (225, 230, 245))
        center_text(surface, small, "Arrows / stick: navigate   Enter / button 1: select", (480, 469), (150, 164, 190))
        center_text(surface, small, "Esc / button 2: quit   F11: fullscreen", (480, 502), (150, 164, 190))


def center_text(surface, font, text, center, color):
    image = font.render(text, True, color)
    surface.blit(image, image.get_rect(center=center))


class App:
    def __init__(self, fullscreen=False):
        pygame.init()
        self.fullscreen = fullscreen
        self.set_display()
        pygame.display.set_caption("Retro Arcade")
        self.canvas = pygame.Surface((WIDTH, HEIGHT))
        self.fonts = (pygame.font.Font(None, 64), pygame.font.Font(None, 38), pygame.font.Font(None, 26))
        self.input = Input()
        # Keep the same menu object so its settings survive a return from either game.
        self.menu = Menu()
        self.scene = self.menu
        self.clock = pygame.time.Clock()
        self.running = True

    def set_display(self):
        self.screen = pygame.display.set_mode((0, 0) if self.fullscreen else (WIDTH, HEIGHT),
                                              pygame.FULLSCREEN if self.fullscreen else 0)

    def run(self):
        while self.running:
            # Each frame reads input, updates the current scene and draws it.
            # tick caps the loop at 60 FPS and returns the milliseconds since the last frame.
            elapsed_ms = self.clock.tick(60)
            for event in pygame.event.get():
                # A menu selection or pause can change how the next event should be routed.
                two_player = isinstance(self.scene, TronArena) and self.scene.two_player and not self.scene.paused
                for action in self.input.actions((event,), two_player=two_player):
                    if action == "quit":
                        self.running = False
                    elif action == "fullscreen":
                        self.fullscreen = not self.fullscreen
                        self.set_display()
                    else:
                        self.scene.handle(action, self)
            if hasattr(self.scene, "update"):
                self.scene.update(elapsed_ms)
            self.scene.draw(self.canvas, self.fonts)
            # Scale the canvas to fit the window and fill any extra space with black.
            size = self.screen.get_size()
            scale = min(size[0] / WIDTH, size[1] / HEIGHT)
            target = (max(1, int(WIDTH * scale)), max(1, int(HEIGHT * scale)))
            self.screen.fill((0, 0, 0))
            image = pygame.transform.scale(self.canvas, target)
            self.screen.blit(image, image.get_rect(center=(size[0] // 2, size[1] // 2)))
            pygame.display.flip()
        pygame.quit()


# Start the app when this file runs directly. Tests can import the classes separately.
if __name__ == "__main__":
    import sys
    App(fullscreen="--fullscreen" in sys.argv).run()
