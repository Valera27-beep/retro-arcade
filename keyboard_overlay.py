"""Draw a live keyboard below the game canvas."""
import pygame

from appearance import Appearance


MAIN_ROWS = (
    "ESCAPE _ F1 F2 F3 F4 _ F5 F6 F7 F8 _ F9 F10 F11 F12",
    "GRAVE 1 2 3 4 5 6 7 8 9 0 MINUS EQUALS BACKSPACE",
    "TAB Q W E R T Y U I O P LEFTBRACKET RIGHTBRACKET BACKSLASH",
    "CAPSLOCK A S D F G H J K L SEMICOLON APOSTROPHE RETURN",
    "LSHIFT Z X C V B N M COMMA PERIOD SLASH RSHIFT",
    "LCTRL LGUI LALT SPACE RALT RGUI MENU RCTRL",
)
NAVIGATION_ROWS = (
    "PRINTSCREEN SCROLLLOCK PAUSE", "INSERT HOME PAGEUP", "DELETE END PAGEDOWN",
    "", "UP", "LEFT DOWN RIGHT",
)
NUMBER_PAD_ROWS = (
    "", "NUMLOCKCLEAR KP_DIVIDE KP_MULTIPLY KP_MINUS", "KP_7 KP_8 KP_9 KP_PLUS",
    "KP_4 KP_5 KP_6", "KP_1 KP_2 KP_3 KP_ENTER", "KP_0 KP_PERIOD",
)
LABELS = {
    "ESCAPE": "Esc", "GRAVE": "`", "MINUS": "-", "EQUALS": "=", "BACKSPACE": "Backspace",
    "LEFTBRACKET": "[", "RIGHTBRACKET": "]", "BACKSLASH": "\\", "CAPSLOCK": "Caps",
    "SEMICOLON": ";", "APOSTROPHE": "'", "RETURN": "Enter", "LSHIFT": "Shift",
    "RSHIFT": "Shift", "COMMA": ",", "PERIOD": ".", "SLASH": "/", "LCTRL": "Ctrl",
    "RCTRL": "Ctrl", "LGUI": "Super", "RGUI": "Super", "LALT": "Alt", "RALT": "Alt",
    "PRINTSCREEN": "PrtSc", "SCROLLLOCK": "ScrLk", "INSERT": "Ins", "DELETE": "Del",
    "PAGEUP": "PgUp", "PAGEDOWN": "PgDn", "NUMLOCKCLEAR": "Num", "KP_DIVIDE": "/",
    "KP_MULTIPLY": "*", "KP_MINUS": "-", "KP_PLUS": "+", "KP_ENTER": "Enter", "KP_PERIOD": ".",
}
KEY_WIDTHS = {
    "_": 2 / 3, "BACKSPACE": 2, "TAB": 1.5, "BACKSLASH": 1.5, "CAPSLOCK": 1.75,
    "RETURN": 2.25, "LSHIFT": 2.25, "RSHIFT": 2.75, "LCTRL": 1.5, "LGUI": 1.25,
    "LALT": 1.25, "SPACE": 6, "RALT": 1.25, "RGUI": 1.25, "RCTRL": 1.5, "KP_0": 2,
}
ARROWS = {"UP": (0, -1), "LEFT": (-1, 0), "DOWN": (0, 1), "RIGHT": (1, 0)}


class KeyboardOverlay:
    HEIGHT = 104
    TAP_MS = 110

    def __init__(self, width, *, appearance=None):
        self.appearance = appearance if appearance is not None else Appearance()
        self.width = width
        self.held = set()
        self.flashes = {}
        self.keycaps = {}
        self.keycodes = {}
        self.idle = pygame.Surface((width, self.HEIGHT))
        self.hide_button = pygame.Rect(width - 124, (self.HEIGHT - 24) // 2, 94, 24)
        self.draw_keycaps()

    def draw_keycaps(self):
        palette = self.appearance.colors
        self.drawn_palette = palette
        self.idle.fill(palette.panel)
        pygame.draw.line(self.idle, palette.border, (0, 0), (self.width - 1, 0))
        font = pygame.font.Font(None, 14)
        unit, gap, row_step = 30, 3, 16
        left = (self.width - 22 * unit - 2 * gap) // 2
        groups = ((left, MAIN_ROWS), (left + 15 * unit + gap, NAVIGATION_ROWS),
                  (left + 18 * unit + 2 * gap, NUMBER_PAD_ROWS))
        for start, rows in groups:
            for row, keys in enumerate(rows):
                x = start + (unit if keys == "UP" else 0)
                y = 5 + row * row_step
                for name in keys.split():
                    next_x = x + unit * KEY_WIDTHS.get(name, 1)
                    if name != "_":
                        height = row_step - 2
                        if name in ("KP_PLUS", "KP_ENTER"):
                            height += row_step
                        rect = pygame.Rect(round(x), y, round(next_x) - round(x) - gap, height)
                        self.add_key(name, rect, font, palette)
                    x = next_x

        pygame.draw.rect(self.idle, palette.card, self.hide_button, border_radius=4)
        pygame.draw.rect(self.idle, palette.border, self.hide_button, width=1, border_radius=4)
        text = pygame.font.Font(None, 17).render("Hide (F10)", True, palette.ink)
        self.idle.blit(text, text.get_rect(center=self.hide_button.center))

    def add_key(self, name, rect, font, palette):
        scancode = getattr(pygame, f"KSCAN_{name}")
        label = LABELS.get(name, name.removeprefix("KP_").title())
        keycode = getattr(pygame, f"K_{name}", None)
        if keycode is None and len(label) == 1:
            keycode = ord(label.lower())
        if keycode is not None:
            self.keycodes[keycode] = scancode

        images = []
        for fill, border, ink in ((palette.card, palette.border, palette.ink),
                                  (palette.selection, palette.accent, palette.selected_ink)):
            image = pygame.Surface(rect.size, pygame.SRCALPHA)
            cap = image.get_rect()
            pygame.draw.rect(image, fill, cap, border_radius=3)
            pygame.draw.rect(image, border, cap, width=1, border_radius=3)
            if name in ARROWS:
                direction = pygame.Vector2(ARROWS[name])
                center = pygame.Vector2(cap.center)
                tip = center + direction * 4
                wing = center + direction
                across = pygame.Vector2(-direction.y, direction.x) * 3
                pygame.draw.lines(image, ink, False, (wing + across, tip, wing - across))
                pygame.draw.line(image, ink, center - direction * 4, tip)
            else:
                text = font.render(label, True, ink)
                if text.get_width() > cap.width - 4:
                    text = pygame.transform.smoothscale(text, (cap.width - 4, text.get_height()))
                image.blit(text, text.get_rect(center=cap.center))
            images.append(image)
        idle, active = images
        self.idle.blit(idle, rect)
        self.keycaps[scancode] = (rect, active)

    def handle_event(self, event):
        if event.type == pygame.WINDOWFOCUSLOST:
            self.held.clear()
            self.flashes.clear()
        elif event.type in (pygame.KEYDOWN, pygame.KEYUP):
            scancode = getattr(event, "scancode", 0) or self.keycodes.get(event.key)
            if scancode not in self.keycaps:
                return
            if event.type == pygame.KEYDOWN:
                if scancode not in self.held:
                    # A tap can begin and end between two rendered frames.
                    self.flashes[scancode] = pygame.time.get_ticks() + self.TAP_MS
                self.held.add(scancode)
            else:
                self.held.discard(scancode)

    def draw(self, surface):
        if self.drawn_palette is not self.appearance.colors:
            self.draw_keycaps()
        now = pygame.time.get_ticks()
        self.flashes = {key: end for key, end in self.flashes.items() if end > now}
        surface.blit(self.idle, (0, 0))
        for key in self.held | self.flashes.keys():
            rect, image = self.keycaps[key]
            surface.blit(image, rect)
