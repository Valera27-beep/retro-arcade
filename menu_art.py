"""Small title cards assembled from the games' own sprites."""
import pygame

from chess_scene import make_piece
from racers_scene import make_car
from zombie_sprites import make_sprites


def race_card(card):
    card.fill("#647951")
    road = [(0, 157), (169, 99), (342, 91), (516, 19)]
    pygame.draw.lines(card, "#d8c8a9", False, road, 100)
    pygame.draw.lines(card, "#434748", False, road, 88)
    for row in range(8):
        for col in range(3):
            color = "#e7d8b8" if (row + col) % 2 else "#262a29"
            pygame.draw.rect(card, color, (345 + col * 11, 45 + row * 11, 11, 11))
    for x, y, angle, color in ((125, 99, 16, (219, 108, 70)), (224, 110, 3, (239, 191, 89)),
                               (304, 70, 5, (102, 213, 189))):
        sprite = pygame.transform.rotate(pygame.transform.scale_by(make_car(color), 2), angle)
        card.blit(sprite, sprite.get_rect(center=(x, y)))


def tron_card(card):
    card.fill("#13212c")
    for x in range(8, card.get_width(), 22):
        pygame.draw.line(card, "#263944", (x, 0), (x, card.get_height()))
    for y in range(12, card.get_height(), 22):
        pygame.draw.line(card, "#263944", (0, y), (card.get_width(), y))
    for trail, color, edge, tip in (
        (((-6, 144), (130, 144), (130, 56), (308, 56)), "#68dcc9", "#2b716f", (324, 56)),
        (((522, 34), (416, 34), (416, 122), (237, 122)), "#f3a965", "#8f5838", (220, 122)),
    ):
        pygame.draw.lines(card, edge, False, trail, 15)
        pygame.draw.lines(card, color, False, trail, 5)
        x, y = trail[-1]
        pygame.draw.polygon(card, color, (tip, (x, y - 10), (x, y + 10)))


def chess_card(card):
    card.fill("#635345")
    size = 54
    for row in range(4):
        for col in range(11):
            color = "#d5c3a0" if (row + col) % 2 else "#72806b"
            pygame.draw.rect(card, color, (col * size - 15, row * size - 19, size, size))
    for piece, x, y, size in (("r", 354, 124, 132), ("N", 196, 75, 156)):
        sprite = pygame.transform.scale(make_piece(piece), (size, size))
        card.blit(sprite, sprite.get_rect(center=(x, y)))


def zombie_card(card):
    card.fill("#26334b")
    pygame.draw.circle(card, "#f6dcb1", (395, 55), 30)
    pygame.draw.polygon(card, "#1c2937", ((0, 123), (103, 87), (216, 112), (301, 100),
                                         (411, 129), (516, 100), (516, 180), (0, 180)))
    for x in (29, 61, 108, 283, 456, 491):
        y = 116 + x % 18
        pygame.draw.rect(card, "#626871", (x, y, 17, 26), border_top_left_radius=5,
                         border_top_right_radius=5)
        pygame.draw.rect(card, "#384651", (x - 3, y + 21, 23, 5))
    sprites = make_sprites()
    for kind, x, y, flip in (("hero", 182, 109, False), ("walker", 333, 119, True),
                             ("runner", 411, 116, True)):
        sprite = pygame.transform.scale_by(sprites[kind][0], 2)
        card.blit(pygame.transform.flip(sprite, flip, False), sprite.get_rect(center=(x, y)))


def make_cards(size):
    cards = []
    for draw in (race_card, tron_card, chess_card, zombie_card):
        card = pygame.Surface(size)
        draw(card)
        cards.append(card)
    return cards
