"""Original pixel lettering, enchanted weapons and icons for Zombie Hex."""
from random import Random

import pygame


INK = "#090e24"
WHITE = "#f4f9ff"
MUTED = "#a9bad6"
LIME = "#b6f869"
COLORS = {"ember": "#ffac54", "frost": "#5ceafa", "void": "#ce93ff",
          "haste": "#ffe25d", "freeze": "#65dcff", "shield": "#5cfdbe", "heart": "#ff617d"}


def blit_center(surface, image, x, y):
    surface.blit(image, image.get_rect(center=(round(x), round(y))))


def halo(size, color):
    image = pygame.Surface((size, size))
    for r in range(size // 2, 0, -1):
        intensity = (1 - 2 * r / size) ** 2 * 0.6
        shade = tuple(round(v * intensity) for v in pygame.Color(color)[:3])
        pygame.draw.circle(image, shade, (size // 2, size // 2), r)
    return image


def weapon_icon(kind):
    icon = pygame.Surface((24, 24), pygame.SRCALPHA)
    color = COLORS[kind]

    def line(shade, points, width=1):
        pygame.draw.lines(icon, shade, False, points, width)

    def shape(shade, *points):
        pygame.draw.polygon(icon, shade, points)

    if kind == "ember":
        line("#813256", [(3, 21), (16, 8)], 4)
        line("#ed7551", [(3, 20), (15, 8)], 2)
        for x in (4, 9, 12):
            line("#ffdf77", [(x - 1, 21 - x), (x + 2, 24 - x)], 2)
        shape("#ff5739", (11, 6), (14, 7), (13, 3), (18, 1), (17, 5), (21, 3),
              (21, 8), (17, 12), (12, 10))
        shape("#ffae2e", (13, 8), (16, 4), (16, 7), (20, 6), (17, 10), (14, 10))
        shape("#fffdad", (14, 9), (17, 7), (16, 10))
        line("#ffcc50", [(10, 8), (11, 12), (16, 13)], 2)
    elif kind == "frost":
        for x, y, tip_x, tip_y in ((9, 17, 1, 7), (15, 17, 22, 7), (12, 17, 12, 0)):
            mid = (x + tip_x) // 2
            left, right = (mid - 3, 11), (mid + 3, 11)
            shape("#3766d7", (x, y), left, (tip_x, tip_y), right)
            shape(color, (x, y - 3), left, (tip_x, tip_y), right)
            shape("#e5ffff", (mid, 11), left, (tip_x, tip_y))
        line("#45b4f2", [(5, 16), (12, 20), (19, 16)], 3)
        line("#d7faff", [(5, 15), (12, 18), (19, 15)])
        pygame.draw.circle(icon, "#2c60b1", (12, 19), 4)
        shape(WHITE, (12, 16), (14, 19), (12, 22), (10, 19))
    else:
        line("#ac6be6", [(2, 2), (6, 12), (2, 22)])
        for sign in (-1, 1):
            curve = [(2, 12 + sign * 11), (5, 12 + sign * 8), (11, 12 + sign * 7),
                     (14, 12 + sign * 5), (15, 12)]
            line("#843fc7", curve, 4)
            line(color, curve, 2)
            line("#ffdc7f", curve[1:3], 2)
        line("#faf0ff", [(4, 12), (21, 12)], 2)
        shape(color, (17, 8), (23, 12), (17, 16), (18, 12))
        line(WHITE, [(17, 9), (22, 12), (18, 12)])
        line(color, [(3, 10), (6, 12), (3, 15)], 2)
    return icon


def pickup_icon(kind):
    image = pygame.Surface((11, 11), pygame.SRCALPHA)
    if kind == "heart":
        points = [(0, 2), (1, 1), (3, 1), (5, 3), (7, 1), (9, 1), (10, 2),
                  (10, 5), (5, 10), (0, 5)]
    elif kind == "shield":
        points = [(0, 2), (5, 0), (10, 2), (9, 7), (5, 10), (1, 7)]
    elif kind == "haste":
        points = [(5, 0), (9, 0), (6, 4), (9, 4), (2, 10), (4, 6), (1, 6)]
    else:
        for angle in range(0, 360, 60):
            for x, y in ((5, 0), (3, 1), (3, -1)):
                point = pygame.Vector2(x, y).rotate(angle) + (5, 5)
                pygame.draw.line(image, COLORS[kind], (5, 5), point)
        return pygame.transform.scale_by(image, 2)
    pygame.draw.polygon(image, COLORS[kind], points)
    if kind == "shield":
        pygame.draw.lines(image, "#168191", False, [(2, 3), (5, 2), (8, 3), (7, 6), (5, 8)], 2)
    if kind != "haste":
        pygame.draw.line(image, WHITE, (1, 4), (2, 3), 2)
    return pygame.transform.scale_by(image, 2)


def logo():
    # Each row of a five-pixel letter fits in five bits.
    letters = {"Z": [31, 31, 3, 14, 24, 31, 31], "O": [14, 31, 27, 27, 27, 31, 14],
               "M": [17, 27, 31, 31, 21, 17, 17], "B": [30, 31, 27, 30, 27, 31, 30],
               "I": [15, 15, 6, 6, 6, 15, 15], "E": [31, 31, 24, 30, 24, 31, 31],
               "H": [27, 27, 27, 31, 27, 27, 27], "X": [27, 27, 14, 4, 14, 27, 27]}
    title = pygame.Surface((59, 11), pygame.SRCALPHA)
    for shadow in (True, False):
        for i, letter in enumerate("ZOMBIEHEX"):
            shades = ("#e5ffa1", LIME, "#70db6d", "#238069") if i < 6 else (
                "#edd6ff", "#d598ff", "#ac6cf3", "#5a3f9e")
            for y, row in enumerate(letters[letter]):
                for bit in range(5):
                    if row & (16 >> bit):
                        x = 1 + i * 6 + (4 if i >= 6 else 0) + bit
                        if shadow:
                            pygame.draw.rect(title, INK, (x - 1, y, 3, 4))
                            title.set_at((x, y + 2), shades[3])
                        else:
                            title.set_at((x, y + 1), shades[0 if y == 0 else 1 if y < 5 else 2])
    return pygame.transform.scale_by(title, 8)


def make_sky():
    """A moonlit skyline behind the weapon selection."""
    rng = Random(53)
    sky = pygame.Surface((480, 270))
    for y in range(270):
        color = pygame.Color("#101530").lerp("#395478", min(1, y / 125))
        pygame.draw.line(sky, color, (0, y), (479, y))
    for _ in range(205):
        x, y = rng.randrange(480), rng.randrange(115)
        sky.set_at((x, y), rng.choice(("#7c94d1", "#606999", "#b0e0ff")))
    sky.blit(halo(126, "#72bdff"), (4, -28), special_flags=pygame.BLEND_RGB_ADD)
    pygame.draw.circle(sky, "#cdf8ff", (67, 35), 20)
    for x, y, r in ((54, 35, 3), (74, 24, 4), (78, 40, 6), (63, 45, 2)):
        pygame.draw.circle(sky, "#acdff2", (x, y), r)
    for x, y in ((47, 42), (73, 52), (384, 36), (425, 54)):
        for offset in range(3):
            pygame.draw.ellipse(sky, "#4a6393", (x - 18 + offset * 8, y - offset, 22, offset + 2))
    for x, y in ((58, 24), (83, 37), (398, 31), (419, 23), (429, 38)):
        pygame.draw.polygon(sky, INK, [(x - 7, y - 2), (x - 3, y - 2), (x, y), (x + 3, y - 2),
                                       (x + 7, y - 2), (x + 3, y), (x, y + 3), (x - 3, y)])
    for y, color in ((106, "#263760"), (136, "#182644"), (166, "#10182f")):
        for x in range(0, 510, 5):
            h = rng.randrange(20, 61)
            for i in range(3):
                top = y - h + i * (h // 5)
                w = 3 + i * 3
                pygame.draw.polygon(sky, color, [(x, top), (x - w, top + h // 2), (x + w, top + h // 2)])
        pygame.draw.rect(sky, color, (0, y - 10, 480, 270))
    return pygame.transform.scale_by(sky, 2)
