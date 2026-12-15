"""Static scenery for Zombie Hex, drawn at half resolution for chunky pixels."""
from math import cos, radians, sin
from random import Random

import pygame


INK = (6, 13, 29)


def courtyard(field, rng, light):
    # Stagger the paving stones, leaving gaps where grass has reclaimed the paths.
    if light:
        ground = "#d8e6e2"
        patches = ("#cdded9", "#e2ede9", "#d3e2dd")
        stones = ("#c6d6d5", "#d5e0df", "#cbdad7")
        mortar, edge = "#b0c5c6", "#e9f2ef"
        rune, moss = "#88acaa", "#acccc2"
    else:
        ground = (14, 33, 46)
        patches = ((15, 38, 48), (17, 41, 52), (13, 32, 45))
        stones = ((23, 42, 58), (24, 45, 59), (21, 40, 56))
        mortar, edge = (12, 28, 42), (32, 54, 68)
        rune, moss = (41, 82, 98), (24, 52, 60)
    field.fill(ground)
    for _ in range(800):
        x, y = rng.randrange(480), rng.randrange(270)
        color = rng.choice(patches)
        for _ in range(5):
            pygame.draw.ellipse(field, color, (x + rng.randint(-14, 4), y + rng.randint(-9, 3), 14, 7))
    for row in range(-13, 14):
        for col in range(-17, 18):
            x, y = col * 14 + (row % 2) * 7, row * 8
            density = 0.65 if min(abs(x), abs(y)) < 18 else 0.045
            if x*x + y*y > 56**2 and rng.random() > density:
                continue
            tile = pygame.Rect(233 + x, 135 + y, rng.randint(12, 14), 8)
            shade = rng.choice(stones)
            pygame.draw.rect(field, mortar, tile, border_radius=2)
            pygame.draw.rect(field, shade, tile.inflate(-1, -1), border_radius=2)
            pygame.draw.rect(field, edge, (tile.x + 2, tile.y, rng.randint(3, 9), 1))

    # The radial marks are in local coordinates so the same motif repeats around the seal.
    for radius in (55, 53, 43, 29):
        pygame.draw.circle(field, rune, (240, 139), radius, 1)
    for angle in range(0, 360, 15):
        c, s = cos(radians(angle)), sin(radians(angle))

        def motif(points):
            shape = [(round(240 + c*x - s*y), round(139 + s*x + c*y)) for x, y in points]
            pygame.draw.lines(field, rune, True, shape)

        motif(((45, 0), (48, -3), (51, 0), (48, 3)))
        if angle % 45 == 0:
            motif(((12, -5), (37, 0), (12, 5), (8, 0)))

    for _ in range(1300):
        x, y = rng.randrange(480), rng.randrange(270)
        if (x - 240)**2 + (y - 139)**2 < 56**2:
            continue
        pygame.draw.rect(field, moss, (x, y, rng.randint(1, 3), 1))
        if rng.random() < 0.2:
            grass(field, x, y, light)


def grass(field, x, y, light=False):
    stem, tip = ("#8eafa1", "#9abaad") if light else ((21, 57, 61), (32, 77, 74))
    for tilt in (-1, 0, 1):
        top = (x + 2 * tilt, y - (3 if tilt == 0 else 2))
        pygame.draw.line(field, stem, (x + tilt, y), top)
        field.set_at(top, tip)


def shrubs(field, rng, x, y):
    for _ in range(24):
        cx, cy = x + rng.randint(-11, 11), y + rng.randint(-5, 5)
        pygame.draw.circle(field, INK, (cx, cy + 2), 5)
        pygame.draw.circle(field, (12, 45, 54), (cx, cy), 4)
        pygame.draw.rect(field, (29, 68, 72), (cx - 2, cy - 3, 4, 1))
        field.set_at((cx + 2, cy - 2), (36, 91, 87))


def gravestone(field, x, y):
    pygame.draw.rect(field, INK, (x - 7, y - 16, 14, 17), border_radius=4)
    pygame.draw.rect(field, (62, 84, 105), (x - 6, y - 15, 11, 14), border_radius=4)
    pygame.draw.rect(field, (35, 51, 73), (x - 5, y - 14, 10, 14), border_radius=3)
    pygame.draw.rect(field, INK, (x - 1, y - 12, 2, 8))
    pygame.draw.rect(field, INK, (x - 3, y - 10, 6, 2))
    pygame.draw.rect(field, INK, (x - 8, y - 2, 16, 4))
    pygame.draw.rect(field, (49, 71, 89), (x - 7, y - 2, 14, 1))
    grass(field, x - 6, y + 1)
    grass(field, x + 7, y + 1)


def fence(field, y):
    for rail in (y - 8, y - 3):
        pygame.draw.rect(field, INK, (0, rail, 480, 3))
        pygame.draw.rect(field, (41, 58, 76), (0, rail, 480, 1))
    for x in range(0, 480, 8):
        pygame.draw.rect(field, INK, (x - 1, y - 10, 3, 12))
        pygame.draw.polygon(field, INK, ((x, y - 15), (x - 2, y - 10), (x + 2, y - 10)))
        pygame.draw.line(field, (44, 66, 88), (x, y - 13), (x, y - 10))


def lantern(field, x, y, light):
    pygame.draw.rect(field, INK, (x - 2, y, 5, 11))
    pygame.draw.rect(field, INK, (x - 5, y + 8, 11, 3))
    pygame.draw.polygon(field, INK, ((x, y - 9), (x - 7, y - 4), (x + 7, y - 4)))
    pygame.draw.rect(field, INK, (x - 5, y - 4, 11, 10))
    pygame.draw.rect(field, (29, 198, 180), (x - 3, y - 3, 7, 7))
    pygame.draw.rect(field, (174, 255, 222), (x - 1, y - 3, 3, 6))
    halo = pygame.Surface((48, 48))
    for radius in range(24, 0, -1):
        intensity = round((32 if light else 68) * (1 - radius / 24) ** 2)
        pygame.draw.circle(halo, (0, intensity, intensity), (24, 24), radius)
    field.blit(halo, (x - 24, y - 24), special_flags=pygame.BLEND_RGB_ADD)


def make_graveyard(light=False):
    rng = Random(87)
    field = pygame.Surface((480, 270))
    courtyard(field, rng, light)
    for x in (0, 470):
        for y in range(15, 255, 13):
            pygame.draw.rect(field, INK, (x, y, 10, 13))
            pygame.draw.rect(field, (36, 53, 76), (x + 1, y, 8, 11), border_radius=2)
            pygame.draw.rect(field, (53, 77, 93), (x + 2, y, 6, 1))
    fence(field, 44)
    for x in (4, 476):
        for y in (47, 105, 154, 230):
            shrubs(field, rng, x, y)
    for x in (75, 145, 277, 371, 405):
        shrubs(field, rng, x, 241)
    fence(field, 249)
    for x in (24, 98, 182, 298, 382, 456):
        gravestone(field, x, 46)
        gravestone(field, x, 248)
    for y in (90, 185):
        gravestone(field, 8, y)
        gravestone(field, 472, y)
    for x in (56, 240, 424):
        lantern(field, x, 37, light)
        lantern(field, x, 239, light)
    for x in (8, 472):
        lantern(field, x, 139, light)
    return pygame.transform.scale(field, (960, 540))
