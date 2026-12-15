"""Weapon selection, controls and rendering for Zombie Hex."""
from math import sin

import pygame

from appearance import Appearance
from zombie_art import (COLORS, INK, LIME, WHITE, blit_center, halo, logo,
                        make_sky, pickup_icon, weapon_icon)
from zombie_graveyard import make_graveyard
from zombie_sprites import make_sprites
from zombies import (BUFF_MS, COOLDOWN, HEALTH, MAX_HEALTH, STEP_MS, WAVES,
                     WEAPONS, Arena)


NAMES = {"ember": "Ember Wand", "frost": "Frost Fan", "void": "Void Bow"}
DESCRIPTIONS = ("Fast single shots", "Wide burst that slows", "Shoots through enemies")
CARDS = [pygame.Rect(x - 123, 164, 246, 202) for x in (210, 480, 750)]
FIELD = pygame.Rect(0, 60, 960, 436)
PICKUPS = (*BUFF_MS, "heart")
STRIDE = 43
LIGHT_LABELS = {"ember": "#984700", "frost": "#00676d", "void": "#703da5",
                "haste": "#875000", "freeze": "#005c80", "shield": "#116648", "heart": "#a52049"}


def label(surface, font, text, x, y, color=WHITE):
    blit_center(surface, font.render(text, True, color), x, y)


def controls(surface, font, hints, palette):
    pygame.draw.rect(surface, palette.panel, (0, 496, 960, 44))
    pygame.draw.line(surface, palette.border, (0, 496), (960, 496), 2)
    for i, (keys, action) in enumerate(hints):
        x = int((i + 0.5) * 960 / len(hints))
        w = font.size(keys)[0] + 16
        x -= (w + 8 + font.size(action)[0]) // 2
        pygame.draw.rect(surface, palette.card, (x, 505, w, 27), border_radius=2)
        label(surface, font, keys, x + w // 2, 519, palette.ink)
        label(surface, font, action, x + w + 8 + font.size(action)[0] // 2, 519, palette.muted)


def bar(surface, x, y, width, fraction, color, track="#293554"):
    pygame.draw.rect(surface, track, (x, y, width, 5))
    pygame.draw.rect(surface, color, (x, y, int(width * max(0, min(1, fraction))), 5))


def canvas_point(point, viewport):
    return pygame.Vector2((point[0] - viewport.x) * 960 / viewport.w,
                          (point[1] - viewport.y) * 540 / viewport.h)


class ZombieHex:
    game = "Zombie Hex"

    def __init__(self, difficulty, inputs, *, appearance=None, audio=None):
        self.difficulty = difficulty
        self.inputs = inputs
        self.appearance = appearance if appearance is not None else Appearance()
        self.audio = audio
        self.sprites = make_sprites()
        self.left = {key: [pygame.transform.flip(s, True, False) for s in frames]
                     for key, frames in self.sprites.items()}
        self.icons = {key: weapon_icon(key) for key in WEAPONS}
        self.icons.update({key: pickup_icon(key) for key in PICKUPS})
        self.left_weapons = {key: pygame.transform.flip(self.icons[key], True, False) for key in WEAPONS}
        self.glow = {key: halo(54, color) for key, color in COLORS.items()}
        self.card_icon = {key: pygame.transform.scale_by(self.icons[key], 4) for key in WEAPONS}
        self.sky, self.logo = make_sky(), logo()
        self.choice_actors = tuple(tuple(pygame.transform.scale_by(frame, 2) for frame in frames)
                                   for frames in (self.sprites["hero"], self.left["walker"]))
        self.fields = {self.appearance.light: make_graveyard(self.appearance.light)}
        self.shade = pygame.Surface(FIELD.size, pygame.SRCALPHA)
        self.shade.fill((3, 5, 23, 155))
        self.light_shade = pygame.Surface(FIELD.size, pygame.SRCALPHA)
        self.light_shade.fill((228, 238, 238, 125))
        self.small = pygame.font.Font(None, 22)
        self.selection = 0
        self.time_ms = 0
        self.step_distance = 0.0
        self.arena = None
        self.paused = self.restart_selected = False
        self.firing = set()
        self.pointer = None
        self.tap = None
        self.effects = []

    @property
    def playing(self):
        return self.arena is not None and not self.arena.result and not self.paused

    def play(self, cue, volume=1.0):
        if self.audio is not None:
            self.audio.play(f"zombie_{cue}", volume=volume)

    @property
    def mute_label(self):
        return "Unmute" if self.audio is not None and self.audio.muted else "Mute"

    def choose(self, index):
        selection = index % len(WEAPONS)
        changed = selection != self.selection
        self.selection = selection
        if self.arena:
            self.arena.weapon = WEAPONS[self.selection]
        if changed:
            self.play("weapon")

    def start(self):
        self.stop_firing()
        self.arena = Arena(self.difficulty, WEAPONS[self.selection])
        self.effects.clear()
        self.step_distance = 0.0
        self.play("start")

    def stop_firing(self):
        self.firing.clear()
        self.tap = None

    def handle_event(self, event, viewport):
        """Consume shooter-specific input. Leave navigation and movement to the arcade."""
        if event.type == pygame.WINDOWFOCUSLOST:
            self.stop_firing()
            self.pointer = None
            if self.playing:
                self.paused = True
        elif event.type == pygame.WINDOWLEAVE:
            self.firing.discard("mouse")
            self.pointer = None
        elif event.type == pygame.JOYDEVICEREMOVED:
            self.firing.discard(event.instance_id)
        elif event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
            point = canvas_point(event.pos, viewport)
            if self.playing:
                self.pointer = point if FIELD.collidepoint(point) else None
                if self.pointer is None:
                    self.firing.discard("mouse")
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.arena is None:
                    for i, rect in enumerate(CARDS):
                        if rect.collidepoint(point):
                            self.selection = i
                            self.start()
                            break
                elif self.playing and self.pointer is not None:
                    self.firing.add("mouse")
                    self.tap = "mouse"
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.firing.discard("mouse")
        elif event.type == pygame.KEYUP and event.key == pygame.K_SPACE:
            self.firing.discard("space")
        elif event.type == pygame.JOYBUTTONUP and event.button == 0:
            self.firing.discard(event.instance_id)
        elif event.type in (pygame.KEYDOWN, pygame.JOYBUTTONDOWN) and not getattr(event, "repeat", False):
            key = getattr(event, "key", None)
            button = getattr(event, "button", None)
            if self.playing and (key == pygame.K_SPACE or button == 0):
                self.firing.add("space" if key else event.instance_id)
                self.tap = "auto"
                return True
            elif button == 3 and self.arena is not None and not self.arena.result:
                self.handle("select", None)
            elif key == pygame.K_F11:
                self.firing.discard("mouse")
                self.pointer = None
            elif self.playing or self.arena is None:
                if key == pygame.K_TAB or button == 2:
                    self.choose(self.selection + 1)
                elif key in (pygame.K_1, pygame.K_2, pygame.K_3):
                    self.choose(key - pygame.K_1)
        return False

    def handle(self, action, app):
        if action == "back":
            app.scene = app.menu
        elif self.arena is None:
            if action in ("left", "right"):
                self.choose(self.selection + (1 if action == "right" else -1))
            elif action == "select":
                self.start()
        elif self.arena.result:
            if action == "select":
                self.arena = None
        elif self.paused:
            if action in ("up", "down"):
                self.restart_selected = not self.restart_selected
            elif action == "select":
                if self.restart_selected:
                    self.arena = None
                else:
                    self.play("resume")
                self.paused = self.restart_selected = False
        elif action == "select":
            self.stop_firing()
            self.paused = True
            self.play("pause")

    def update(self, elapsed_ms):
        if self.arena is None:
            self.time_ms += elapsed_ms
        if not self.playing:
            return
        arena = self.arena
        up, right = self.inputs.drive()
        firing = bool(self.firing or self.tap)
        manual = "mouse" in self.firing or self.tap == "mouse"
        target = self.pointer if manual or not firing else None
        # A quick press and release between two frames should still fire a shot.
        has_tick = arena.remainder_ms + elapsed_ms >= STEP_MS
        before, wave = arena.player.copy(), arena.wave
        arena.update(elapsed_ms, (right, -up), firing, target)
        if has_tick:
            self.tap = None
        self.step_distance += before.distance_to(arena.player)
        if self.step_distance >= STRIDE:
            self.step_distance %= STRIDE
            self.play("step", volume=0.65 if firing else 1.0)
        self.effects = [(kind, pos, age + elapsed_ms) for kind, pos, age in self.effects
                        if age + elapsed_ms < (750 if kind in PICKUPS else 270)]
        # A burst can drop several zombies in one frame. Keep the impact readable.
        heard = set()
        for kind, pos in arena.events:
            if kind not in heard:
                self.play("wave_clear" if kind == "wave" else kind)
                heard.add(kind)
            if kind != "wave":
                self.effects.append((kind, pos, 0))
        if arena.wave != wave:
            self.play("wave_start")
        if arena.result:
            self.stop_firing()
            self.play(arena.result)

    def draw(self, surface, fonts):
        if self.arena is None:
            self.draw_choice(surface, fonts)
            return
        light = self.appearance.light
        if light not in self.fields:
            self.fields[light] = make_graveyard(light)
        surface.blit(self.fields[light], (0, 0))
        surface.set_clip(FIELD)
        self.draw_arena(surface)
        surface.set_clip(None)
        self.draw_hud(surface, fonts)
        if self.paused or self.arena.result:
            self.draw_overlay(surface, fonts)
        elif self.arena.break_ms:
            palette = self.appearance.colors
            pygame.draw.rect(surface, palette.panel, (354, 96, 252, 43))
            pygame.draw.line(surface, palette.green, (354, 96), (605, 96), width=2)
            remaining = (self.arena.break_ms + 999) // 1000
            label(surface, fonts[2], f"Wave {self.arena.wave} clear  ·  Next in {remaining}s",
                  480, 119, palette.ink)

    def draw_choice(self, surface, fonts):
        _, body, small = fonts
        light = self.appearance.light
        palette = self.appearance.colors
        names = LIGHT_LABELS if light else COLORS
        if light:
            surface.fill(palette.background)
        else:
            surface.blit(self.sky, (0, 0))
        blit_center(surface, self.logo, 480, 72)
        frame = self.time_ms // 320 % 2
        for x, actor in zip((180, 780), self.choice_actors):
            blit_center(surface, actor[frame], x, 67 + frame * 2)
        label(surface, small, "Pick a weapon", 480, 133, palette.ink)
        for i, (key, rect) in enumerate(zip(WEAPONS, CARDS)):
            color, x = names[key], rect.centerx
            active = self.selection == i
            pygame.draw.rect(surface, palette.card if active else palette.panel, rect)
            pygame.draw.rect(surface, color if active else palette.border, rect, 1)
            if active:
                pygame.draw.rect(surface, color, (rect.x, rect.y, rect.width, 4))
            label(surface, small, str(i + 1), rect.x + 23, rect.y + 25,
                  color if active else palette.muted)
            blit_center(surface, self.card_icon[key], x, 241)
            label(surface, body, NAMES[key], x, 309, color)
            label(surface, small, DESCRIPTIONS[i], x, 340, palette.ink if active else palette.muted)
        for x, key, text in ((149, "haste", "Faster shots"), (332, "freeze", "Freeze the horde"),
                             (551, "shield", "Block hits"), (736, "heart", "Heal")):
            blit_center(surface, self.icons[key], x, 401)
            surface.blit(small.render(text, True, palette.ink), (x + 19, 392))
        label(surface, small, f"{self.difficulty}  ·  Survive {WAVES} waves", 480, 439, palette.ink)
        label(surface, small, "Hold Space or B1 to auto-aim. Hold the left mouse button to aim and fire.",
              480, 467, palette.muted)
        controls(surface, self.small, (("LEFT / RIGHT", "Choose"), ("ENTER / B1", "Start"),
                                       ("M", self.mute_label), ("ESC / B2", "Menu")), palette)

    def draw_arena(self, surface):
        a = self.arena
        t = a.elapsed_ms
        for item in a.pickups:
            if item.ms < 1800 and item.ms % 300 < 100:
                continue
            x, y = item.pos
            y += round(3 * sin(t / 180 + x))
            surface.blit(self.glow[item.kind], (x - 27, y - 27), special_flags=pygame.BLEND_RGB_ADD)
            pygame.draw.circle(surface, INK, (x, y), 16)
            pygame.draw.circle(surface, COLORS[item.kind], (x, y), 16, 2)
            blit_center(surface, self.icons[item.kind], x, y)
        for z in a.zombies:
            x, y = z.pos
            frozen = a.buffs["freeze"] or z.slow_ms
            frame = 0 if a.buffs["freeze"] else (t // (110 if z.kind == "runner" else 190) + int(x // 64)) % 2
            image = (self.left if x > a.player.x else self.sprites)[z.kind][frame]
            self.actor(surface, image, x, y, frame, z.hit_ms or frozen, WHITE if z.hit_ms else COLORS["freeze"])
            if z.hp < HEALTH[z.kind]:
                bar(surface, x - 14, y - image.get_height() // 2 - 7, 28, z.hp / HEALTH[z.kind], "#ff667a")

        x, y = a.player
        frame = t // 135 % 2 if any(self.inputs.drive()) else 0
        hero = (self.left if a.aim.x < 0 else self.sprites)["hero"][frame]
        self.actor(surface, hero, x, y, frame, a.hurt_ms and t // 85 % 2, "#ff8c90")
        hand = a.player + a.aim * 19 + (0, 6)
        weapon = (self.left_weapons if a.aim.x < 0 else self.icons)[a.weapon]
        blit_center(surface, weapon, *hand)
        if a.buffs["shield"]:
            pygame.draw.circle(surface, COLORS["shield"], (x, y), 29, 2)
            pygame.draw.circle(surface, WHITE, (x - 17, y - 22), 3)
        if a.buffs["haste"]:
            for angle in range(0, 360, 120):
                point = a.player + pygame.Vector2(27, 0).rotate(angle + t / 3)
                pygame.draw.circle(surface, COLORS["haste"], point, 3)
        for b in a.bolts:
            color = COLORS[b.weapon]
            glow = self.glow[b.weapon]
            surface.blit(glow, glow.get_rect(center=b.pos), special_flags=pygame.BLEND_RGB_ADD)
            if b.weapon == "ember":
                pygame.draw.line(surface, color, b.pos - b.velocity * 0.028, b.pos, 5)
                pygame.draw.circle(surface, color, b.pos, 6)
                pygame.draw.circle(surface, WHITE, b.pos, 3)
            else:
                front = b.velocity.normalize()
                side = pygame.Vector2(-front.y, front.x)
                tail = b.pos - front * (23 if b.weapon == "void" else 10)
                pygame.draw.polygon(surface, color, (b.pos + front * 5, b.pos + side * 4,
                                                      tail, b.pos - side * 4))
                pygame.draw.line(surface, WHITE, b.pos - front * 6, b.pos + front * 3, 2)
        self.draw_effects(surface)
        if self.pointer is not None and self.playing and (not self.firing or "mouse" in self.firing):
            pygame.draw.circle(surface, INK, self.pointer, 10, 4)
            pygame.draw.circle(surface, COLORS[a.weapon], self.pointer, 9, 2)
            pygame.draw.circle(surface, WHITE, self.pointer, 2)

    @staticmethod
    def actor(surface, image, x, y, frame, flash, color):
        pygame.draw.ellipse(surface, "#080f21", (x - 15, y + image.get_height() // 2 - 6, 30, 9))
        if flash:
            image = image.copy()
            image.fill(color, special_flags=pygame.BLEND_RGB_ADD)
        blit_center(surface, image, x, y - frame * 2)

    def draw_effects(self, surface):
        for kind, pos, age in self.effects:
            if kind in PICKUPS:
                text = "HEAL" if kind == "heart" else kind.upper()
                x, y = max(50, min(910, pos.x)), max(74, pos.y - 28 - age / 22)
                label(surface, self.small, text, x, y + 2, INK)
                label(surface, self.small, text, x, y, COLORS[kind])
                continue
            color = COLORS.get(kind, LIME if kind == "kill" else COLORS["heart"])
            size = 5 - age // 60
            for angle in range(0, 360, 45):
                radius = (4 + age / 10) * (0.45 if kind in WEAPONS else 1)
                point = pos + pygame.Vector2(radius, 0).rotate(angle + age / 6)
                pygame.draw.rect(surface, color, (*point, size, size))

    def draw_hud(self, surface, fonts):
        a = self.arena
        small = fonts[2]
        palette = self.appearance.colors
        colors = LIGHT_LABELS if self.appearance.light else COLORS
        pygame.draw.rect(surface, palette.panel, (0, 0, 960, 60))
        blit_center(surface, self.sprites["hero"][0], 33, 30)
        for i in range(MAX_HEALTH):
            x = 70 + 29 * i
            if i < a.health:
                blit_center(surface, self.icons["heart"], x, 29)
            else:
                pygame.draw.circle(surface, palette.border, (x, 30), 6)
        for x in (216, 410, 560, 693):
            pygame.draw.line(surface, palette.border, (x, 12), (x, 47), 2)
        color = colors[a.weapon]
        blit_center(surface, pygame.transform.scale_by(self.icons[a.weapon], 1.5), 247, 30)
        label(surface, small, NAMES[a.weapon], 330, 23, color)
        bar(surface, 272, 41, 116, 1 - a.cooldown_ms / COOLDOWN[a.weapon], color, palette.card)
        label(surface, small, f"Wave {a.wave} / {WAVES}", 485, 23, palette.ink)
        bar(surface, 432, 41, 106, 1 - (a.remaining + len(a.zombies)) / a.wave_size, palette.green, palette.card)
        label(surface, small, f"{a.kills} down", 626, 31, palette.green)
        for i, (key, ms) in enumerate(a.buffs.items()):
            x = 716 + 82 * i
            blit_center(surface, self.icons[key], x, 29)
            label(surface, self.small, f"{(ms + 999) // 1000}s" if ms else "--",
                  x + 33, 31, colors[key] if ms else palette.muted)
            if ms:
                bar(surface, x - 9, 47, 55, ms / BUFF_MS[key], colors[key], palette.card)
        controls(surface, self.small, (("WASD / STICK", "Move"), ("SPACE / B1", "Fire"), ("1-3 / B3", "Weapon"),
                                       ("ENTER / B4", "Pause"), ("ESC / B2", "Menu")), palette)

    def draw_overlay(self, surface, fonts):
        title, body, small = fonts
        a = self.arena
        palette = self.appearance.colors
        colors = LIGHT_LABELS if self.appearance.light else COLORS
        surface.blit(self.light_shade if self.appearance.light else self.shade, FIELD)
        color = colors["heart"] if a.result == "lose" else palette.green
        pygame.draw.rect(surface, palette.panel, (239, 155, 482, 240))
        pygame.draw.rect(surface, palette.border, (239, 155, 482, 240), 1)
        pygame.draw.line(surface, color if a.result else palette.border, (239, 155), (720, 155), width=3)
        if self.paused:
            label(surface, title, "Paused", 480, 206, palette.ink)
            for i, caption in enumerate(("Resume", "Start over")):
                y = 267 + i * 54
                selected = i == self.restart_selected
                if selected:
                    pygame.draw.rect(surface, palette.selection, (359, y - 21, 242, 42))
                label(surface, body, caption, 480, y, palette.selected_ink if selected else palette.ink)
            hints = (("UP / DOWN", "Choose"), ("ENTER / B1", "Select"), ("M", self.mute_label))
        else:
            label(surface, title, "You made it to dawn" if a.result == "win" else "The dead got you",
                  480, 218, color)
            label(surface, body, f"Wave {a.wave}  ·  {a.kills} down", 480, 286, palette.ink)
            seconds = a.elapsed_ms // 1000
            label(surface, small, f"{self.difficulty}  ·  {seconds // 60}:{seconds % 60:02}",
                  480, 328, palette.muted)
            hints = (("ENTER / B1", "Play again"),)
        controls(surface, self.small, hints + (("ESC / B2", "Menu"),), palette)
