"""The Retro Arcade menu, controls and game loop."""
import pygame

from arcade_audio import ArcadeAudio
from appearance import Appearance
from chess_scene import CHESS_MODES, ChessScene
from keyboard_overlay import KeyboardOverlay
from menu_art import make_cards
from racers_scene import RetroRacers
from tron_scene import TWO_PLAYERS, TronArena
from zombie_scene import ZombieHex

# The menu and all games draw on a 960×540 canvas at any window size.
WIDTH, HEIGHT = 960, 540
GAMES = (RetroRacers.game, TronArena.game, ChessScene.game, ZombieHex.game)
DIFFICULTIES = ("Easy", "Medium", "Hard")
MODES = ("Single Player", TWO_PLAYERS)
GAME_NOTES = ("Three laps against the field. Hit every checkpoint.",
              "Cut off the other rider. First to three wins.",
              "Play as White against the computer or share the board.",
              "Pick a spell and last five waves in the graveyard.")


class Input:
    """Provide one-shot scene actions and continuous directions for driving."""

    # Map keyboard keys to the same actions that the controller sends.
    WASD = {pygame.K_w: "up", pygame.K_s: "down", pygame.K_a: "left", pygame.K_d: "right"}
    KEY_POSITIONS = {
        pygame.KSCAN_W: pygame.K_w,
        pygame.KSCAN_A: pygame.K_a,
        pygame.KSCAN_S: pygame.K_s,
        pygame.KSCAN_D: pygame.K_d,
        pygame.KSCAN_M: pygame.K_m,
    }
    KEYS = {**WASD, pygame.K_UP: "up", pygame.K_DOWN: "down",
            pygame.K_LEFT: "left", pygame.K_RIGHT: "right", pygame.K_RETURN: "select",
            pygame.K_SPACE: "select", pygame.K_ESCAPE: "back", pygame.K_F2: "chess_pieces",
            pygame.K_F4: "theme", pygame.K_m: "sound", pygame.K_F10: "keyboard",
            pygame.K_F11: "fullscreen"}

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
        # Letter shortcuts also work on keyboard layouts with a different alphabet.
        return self.KEY_POSITIONS.get(getattr(event, "scancode", 0), event.key)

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
    THEME_BUTTON = pygame.Rect(744, 38, 184, 40)
    SOUND_BUTTON = pygame.Rect(573, 38, 152, 40)
    GAME_BUTTONS = tuple(pygame.Rect(40, 125 + 77 * i, 325, 61) for i in range(len(GAMES)))
    CARD = pygame.Rect(408, 125, 520, 180)
    SETTINGS = {1: pygame.Rect(408, 356, 319, 43), 2: pygame.Rect(408, 410, 319, 43)}
    START = pygame.Rect(753, 410, 175, 43)

    def __init__(self, *, appearance=None, audio=None):
        self.appearance = appearance if appearance is not None else Appearance()
        self.audio = audio
        self.cards = None
        self.row = 0
        # Game, difficulty and Tron mode. Chess keeps its own mode selection.
        self.values = [0, 1, 0]
        self.chess_mode = 0

    def choices(self):
        game = GAMES[self.values[0]]
        tron_selected = game == TronArena.game
        two_player = tron_selected and MODES[self.values[2]] == TWO_PLAYERS
        if game == ChessScene.game:
            return GAMES, (), CHESS_MODES
        difficulty = () if two_player else DIFFICULTIES
        return GAMES, difficulty, MODES if tron_selected else ()

    def handle_event(self, event, viewport, app):
        if event.type == pygame.JOYBUTTONDOWN and event.button == 3:
            app.toggle_theme()
            return True
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and viewport.collidepoint(event.pos):
            x = (event.pos[0] - viewport.x) * WIDTH / viewport.width
            y = (event.pos[1] - viewport.y) * HEIGHT / viewport.height
            if self.THEME_BUTTON.collidepoint(x, y):
                app.toggle_theme()
                return True
            if self.SOUND_BUTTON.collidepoint(x, y):
                app.toggle_sound()
                return True
            if self.START.collidepoint(x, y):
                self.row = 3
                self.handle("select", app)
                return True
            for index, rect in enumerate(self.GAME_BUTTONS):
                if rect.collidepoint(x, y):
                    if self.row != 0 or self.values[0] != index:
                        self.row, self.values[0] = 0, index
                        self.play("menu_step")
                    return True
            options = self.choices()
            for row, rect in self.SETTINGS.items():
                if options[row] and rect.collidepoint(x, y):
                    if x < rect.left + 105:
                        if self.row != row:
                            self.row = row
                            self.play("menu_step")
                    else:
                        self.row = row
                        self.handle("left" if x < rect.left + 145 else "right", app)
                    return True
        return False

    def play(self, cue):
        if self.audio is not None:
            self.audio.play(cue)

    def handle(self, action, app):
        options = self.choices()
        if action in ("up", "down"):
            rows = [i for i, choices in enumerate(options) if choices] + [3]
            offset = -1 if action == "up" else 1
            self.row = rows[(rows.index(self.row) + offset) % len(rows)]
            self.play("menu_step")
        elif action in ("left", "right") and self.row < 3:
            choices = options[self.row]
            if choices:
                offset = -1 if action == "left" else 1
                if choices is CHESS_MODES:
                    self.chess_mode = (self.chess_mode + offset) % len(choices)
                else:
                    self.values[self.row] = (self.values[self.row] + offset) % len(choices)
                self.play("menu_step")
        elif action == "select" and self.row == 3:
            game, difficulty = GAMES[self.values[0]], DIFFICULTIES[self.values[1]]
            options = {"appearance": self.appearance, "audio": self.audio}
            self.play("menu_select")
            if game == TronArena.game:
                app.scene = TronArena(difficulty, MODES[self.values[2]], **options)
            elif game == ChessScene.game:
                app.scene = ChessScene(CHESS_MODES[self.chess_mode], **options)
            elif game == ZombieHex.game:
                app.scene = ZombieHex(difficulty, app.input, **options)
            else:
                app.scene = RetroRacers(difficulty, MODES[0], app.input, **options)
        elif action == "back":
            app.running = False

    def draw(self, surface, fonts):
        title, body, small = fonts
        palette = self.appearance.colors
        surface.fill(palette.background)
        pygame.draw.rect(surface, palette.warm, (40, 38, 6, 40))
        blit_text(surface, title, "Retro Arcade", (60, 59), palette.ink)
        pygame.draw.line(surface, palette.border, (40, 101), (928, 101))
        theme = "Light" if self.appearance.light else "Dark"
        sound = "off" if self.appearance.sound_muted else "on"
        sound_label = "No audio device" if self.audio is not None and not self.audio.available else f"M   Sound {sound}"
        self.draw_button(surface, small, self.THEME_BUTTON, f"F4   {theme} theme", palette)
        self.draw_button(surface, small, self.SOUND_BUTTON, sound_label, palette)

        game_index = self.values[0]
        for i, (game, rect) in enumerate(zip(GAMES, self.GAME_BUTTONS)):
            selected = game_index == i
            focus = selected and self.row == 0
            pygame.draw.rect(surface, palette.card if selected else palette.panel, rect, border_radius=4)
            if selected:
                pygame.draw.rect(surface, palette.accent if focus else palette.border, rect, 2, border_radius=4)
                pygame.draw.rect(surface, palette.accent, (rect.x + 12, rect.y + 13, 4, rect.h - 26))
            blit_text(surface, body, game, (rect.x + 29, rect.centery + 1), palette.ink)
            if focus:
                blit_text(surface, small, "<  >", (rect.right - 40, rect.centery), palette.accent)

        if self.cards is None:
            self.cards = make_cards(self.CARD.size)
        surface.blit(self.cards[game_index], self.CARD)
        pygame.draw.rect(surface, palette.border, self.CARD, 1)
        blit_text(surface, small, GAME_NOTES[game_index], (self.CARD.x, 327), palette.muted)

        options = self.choices()
        for row, rect in self.SETTINGS.items():
            choices = options[row]
            if not choices:
                continue
            label = "Difficulty" if row == 1 else "Mode"
            index = self.chess_mode if choices is CHESS_MODES else self.values[row]
            focus = self.row == row
            pygame.draw.rect(surface, palette.card if focus else palette.panel, rect, border_radius=4)
            pygame.draw.rect(surface, palette.accent if focus else palette.border, rect, 1, border_radius=4)
            blit_text(surface, small, label, (rect.x + 13, rect.centery), palette.muted)
            blit_text(surface, small, "<", (rect.x + 118, rect.centery), palette.accent)
            blit_text(surface, small, choices[index], (rect.x + 215, rect.centery), palette.ink, centered=True)
            blit_text(surface, small, ">", (rect.right - 22, rect.centery), palette.accent)
        self.draw_button(surface, body, self.START, "Play", palette, active=self.row == 3)

        pygame.draw.line(surface, palette.border, (40, 475), (928, 475))
        blit_text(surface, small, "Up/Down  Row    Left/Right  Change    Enter/B1  Play    Esc/B2  Quit",
                  (40, 500), palette.muted)
        blit_text(surface, small, "F10 Keyboard    F11 Fullscreen", (666, 500), palette.muted)

    @staticmethod
    def draw_button(surface, font, rect, text, palette, *, active=False):
        pygame.draw.rect(surface, palette.selection if active else palette.panel, rect, border_radius=4)
        pygame.draw.rect(surface, palette.accent if active else palette.border, rect, 1, border_radius=4)
        blit_text(surface, font, text, rect.center, palette.selected_ink if active else palette.ink, centered=True)


def blit_text(surface, font, value, point, color, *, centered=False):
    image = font.render(value, True, color)
    rect = image.get_rect(center=point) if centered else image.get_rect(midleft=point)
    surface.blit(image, rect)


class App:
    def __init__(self, fullscreen=False):
        pygame.mixer.pre_init(22050, -16, 2, 512)
        pygame.init()
        self.appearance = Appearance.load()
        self.audio = ArcadeAudio(muted=self.appearance.sound_muted)
        self.sound_notice_until = 0
        self.fullscreen = fullscreen
        self.frame = pygame.Surface((WIDTH, HEIGHT + KeyboardOverlay.HEIGHT))
        self.canvas = self.frame.subsurface((0, 0, WIDTH, HEIGHT))
        self.keyboard_canvas = self.frame.subsurface((0, HEIGHT, WIDTH, KeyboardOverlay.HEIGHT))
        self.keyboard_visible = True
        self.keyboard = KeyboardOverlay(WIDTH, appearance=self.appearance)
        self.set_display()
        pygame.display.set_caption("Retro Arcade")
        self.fonts = (pygame.font.Font(None, 64), pygame.font.Font(None, 38), pygame.font.Font(None, 26))
        self.input = Input()
        # Keep the same menu object so its settings survive a return from any game.
        self.menu = Menu(appearance=self.appearance, audio=self.audio)
        self.scene = self.menu
        self.clock = pygame.time.Clock()
        self.running = True

    def set_display(self):
        self.screen = pygame.display.set_mode((0, 0) if self.fullscreen else (WIDTH, HEIGHT),
                                              pygame.FULLSCREEN if self.fullscreen else 0)
        self.update_layout()

    def update_layout(self):
        self.display_source = self.frame if self.keyboard_visible else self.canvas
        self.display_area = self.display_source.get_rect().fit(self.screen.get_rect())
        scale_y = self.display_area.height / self.display_source.get_height()
        # Mouse aiming maps to the scene above the keyboard.
        self.viewport = self.display_area.copy()
        self.viewport.height = round(HEIGHT * scale_y)
        if self.keyboard_visible:
            button = self.keyboard.hide_button
            scale_x = self.display_area.width / WIDTH
            self.hide_keyboard_button = pygame.Rect(
                self.display_area.x + round(button.x * scale_x),
                self.display_area.y + round((HEIGHT + button.y) * scale_y),
                round(button.width * scale_x), round(button.height * scale_y),
            )

    def toggle_keyboard(self):
        self.keyboard_visible = not self.keyboard_visible
        self.update_layout()
        if isinstance(self.scene, ZombieHex) and self.scene.pointer is not None:
            motion = pygame.event.Event(pygame.MOUSEMOTION, pos=pygame.mouse.get_pos())
            self.scene.handle_event(motion, self.viewport)

    def toggle_theme(self):
        self.appearance.toggle()
        self.audio.play("menu_select")

    def toggle_sound(self):
        self.appearance.sound_muted = not self.appearance.sound_muted
        self.appearance.save()
        self.audio.set_muted(self.appearance.sound_muted)
        self.audio.play("menu_select")
        self.sound_notice_until = pygame.time.get_ticks() + 1400

    def draw_sound_notice(self):
        if self.scene is self.menu or pygame.time.get_ticks() >= self.sound_notice_until:
            return
        palette = self.appearance.colors
        sound = "off" if self.audio.muted else "on"
        label = f"Sound {sound}" if self.audio.available else "No audio device"
        Menu.draw_button(self.canvas, self.fonts[2], pygame.Rect(776, 459, 152, 34), label, palette)

    def run(self):
        while self.running:
            # Each frame reads input, updates the current scene and draws it.
            # tick caps the loop at 60 FPS and returns the milliseconds since the last frame.
            elapsed_ms = self.clock.tick(60)
            for event in pygame.event.get():
                self.keyboard.handle_event(event)
                if (self.keyboard_visible and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
                        and self.hide_keyboard_button.collidepoint(event.pos)):
                    self.toggle_keyboard()
                    continue
                if isinstance(self.scene, Menu) and self.scene.handle_event(event, self.viewport, self):
                    continue
                if (isinstance(self.scene, (ChessScene, ZombieHex))
                        and self.scene.handle_event(event, self.viewport)):
                    continue
                if isinstance(self.scene, ChessScene) and event.type == pygame.JOYBUTTONDOWN:
                    if event.button == 2:
                        self.scene.handle("chess_pieces", self)
                        continue
                    if event.button == 3:
                        self.toggle_theme()
                        continue
                two_player = isinstance(self.scene, TronArena) and self.scene.two_player and not self.scene.paused
                for action in self.input.actions((event,), two_player=two_player):
                    if action == "quit":
                        self.running = False
                    elif action == "fullscreen":
                        self.fullscreen = not self.fullscreen
                        self.set_display()
                    elif action == "keyboard":
                        self.toggle_keyboard()
                    elif action == "theme":
                        self.toggle_theme()
                    elif action == "sound":
                        self.toggle_sound()
                    else:
                        previous = self.scene
                        previous.handle(action, self)
                        if previous is not self.menu and self.scene is self.menu:
                            self.audio.stop()
                            self.audio.play("menu_back")
            if hasattr(self.scene, "update"):
                self.scene.update(elapsed_ms)
            self.scene.draw(self.canvas, self.fonts)
            self.draw_sound_notice()
            if self.keyboard_visible:
                self.keyboard.draw(self.keyboard_canvas)
            # Scale the scene and keyboard together and fill any extra space.
            self.screen.fill(self.appearance.colors.background if self.appearance.light else (0, 0, 0))
            image = pygame.transform.scale(self.display_source, self.display_area.size)
            self.screen.blit(image, self.display_area)
            pygame.display.flip()
        self.audio.stop()
        pygame.quit()


# Start the app when this file runs directly. Tests can import the classes separately.
if __name__ == "__main__":
    import sys
    App(fullscreen="--fullscreen" in sys.argv).run()
