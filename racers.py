"""Fixed-step racing simulation. Coordinates are in logical screen pixels."""
from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations
from math import sin

from pygame.math import Vector2


LAPS = 3
COUNTDOWN_MS = 3000
STEP_MS = 10
DT = STEP_MS / 1000
MAX_SPEED = 218
ROAD_HALF = 46
CAR_RADIUS = 11

# Clockwise from the start line. Each waypoint is also a mandatory gate.
GATES = tuple(Vector2(p) for p in (
    (450, 133), (610, 133), (755, 130), (845, 163), (885, 242),
    (874, 340), (810, 410), (715, 426), (626, 389), (550, 329),
    (464, 308), (381, 336), (308, 393), (227, 426), (139, 406),
    (78, 333), (77, 241), (131, 163), (217, 133), (325, 133),
))
N = len(GATES)
FORWARD = tuple((GATES[(i + 1) % N] - GATES[i - 1]).normalize() for i in range(N))
SIDE = tuple(v.rotate(90) for v in FORWARD)


def circuit():
    """Sample a closed Catmull-Rom curve through the gates for road and scenery."""
    for i, b in enumerate(GATES):
        a, c, d = GATES[i - 1], GATES[(i + 1) % N], GATES[(i + 2) % N]
        for j in range(20):
            t = j / 20
            yield b + 0.5 * t * (c - a + t * (2*a - 5*b + 4*c - d + t * (3*(b-c) + d-a)))


PATH = tuple(circuit())


def on_track(pos):
    radius_squared = ROAD_HALF ** 2
    return any(pos.distance_squared_to(p) <= radius_squared for p in PATH)


@dataclass
class Car:
    number: int
    pos: Vector2
    angle: float = 0
    speed: float = 0
    passed: int = 0
    missed_gate: bool = False
    last_gate_ms: int = 0
    finish_ms: int | None = None

    @property
    def laps(self):
        # Crossing the start line from the grid starts lap one.
        return max(0, (self.passed - 1) // N)

    def drive(self, throttle, steering):
        if throttle > 0:
            self.speed += 132 * throttle * DT
        elif throttle < 0:
            self.speed += 270 * throttle * DT
        else:
            self.speed -= 55 * DT
        self.speed = max(0, min(self.speed, MAX_SPEED))
        if self.speed > 68 and not on_track(self.pos):
            self.speed = max(68, self.speed - 480 * DT)
        # Allow turning at rest so even a car facing the screen edge can recover.
        self.angle = (self.angle + steering * (208 - 58 * self.speed / MAX_SPEED) * DT) % 360
        self.pos += Vector2(self.speed * DT, 0).rotate(self.angle)

    def check_gate(self, previous, elapsed_ms):
        """Only a forward crossing of the next finite gate counts."""
        i = self.passed % N
        before = (previous - GATES[i]).dot(FORWARD[i])
        after = (self.pos - GATES[i]).dot(FORWARD[i])
        if before < 0 <= after:
            fraction = -before / (after - before)
            crossing = previous.lerp(self.pos, fraction)
            self.missed_gate = abs((crossing - GATES[i]).dot(SIDE[i])) > ROAD_HALF
            if self.missed_gate:
                return
            self.passed += 1
            self.last_gate_ms = elapsed_ms
            if self.laps == LAPS:
                self.finish_ms = elapsed_ms - round(STEP_MS * (1 - fraction))
                self.speed = 0

    def order(self):
        if self.finish_ms is not None:
            return (0, self.finish_ms, 0)
        i = self.passed % N
        # Compare distance to the finite gate, even for cars outside the road.
        delta = GATES[i] - self.pos
        lateral = max(0, abs(delta.dot(SIDE[i])) - ROAD_HALF)
        return (1, -self.passed, delta.dot(FORWARD[i]) ** 2 + lateral ** 2)


# Target speed, angular error for full steering, lateral steering error.
AI = {"Easy": (116, 35, 10), "Medium": (152, 23, 4), "Hard": (185, 13, 1)}
LANES = (0, -18, 18, 0)
GRID = ((376, 114), (424, 114), (409, 152), (361, 152))


def ai_controls(car, difficulty, elapsed_ms):
    speed, response, error = AI[difficulty]
    i = car.passed % N
    j = (i + 1) % N
    lane = LANES[car.number] + error * sin(elapsed_ms * 0.002 + car.number)
    target = GATES[i] + SIDE[i] * lane
    # Look into the next bend as the car approaches its current waypoint.
    ahead = max(0, 40 - car.pos.distance_to(target))
    target += (GATES[j] + SIDE[j] * lane - target).normalize() * ahead
    angle = Vector2(1, 0).angle_to(target - car.pos)
    turn = (angle - car.angle + 180) % 360 - 180
    steering = max(-1, min(1, turn / response))
    limit = (speed + (car.number - 2) * 7) * max(0.35, 1 - abs(turn) / 140)
    throttle = 1 if car.speed < limit else -1 if car.speed > limit + 8 else 0
    return throttle, steering


def separate(a, b):
    delta = b.pos - a.pos
    distance = delta.length()
    overlap = 2 * CAR_RADIUS - distance
    if overlap > 0:
        normal = delta / distance if distance else Vector2(0, 1)
        a.pos -= normal * (overlap / 2)
        b.pos += normal * (overlap / 2)
        if overlap > 0.5:
            a.speed *= 0.94
            b.speed *= 0.94


class Race:
    def __init__(self, difficulty):
        self.difficulty = difficulty
        self.cars = [Car(i, Vector2(p)) for i, p in enumerate(GRID)]
        self.player = self.cars[0]
        self.countdown_ms = COUNTDOWN_MS
        self.elapsed_ms = 0
        self.remainder_ms = 0

    @property
    def finished(self):
        return all(car.finish_ms is not None for car in self.cars)

    def standings(self):
        return sorted(self.cars, key=Car.order)

    def recover(self, car):
        # Return to the last validated gate, never beyond the next one.
        if car.passed:
            i = (car.passed - 1) % N
            car.pos = GATES[i] + SIDE[i] * LANES[car.number]
            car.angle = Vector2(1, 0).angle_to(FORWARD[i])
        else:
            car.pos = Vector2(GRID[car.number])
            car.angle = 0
        car.speed = 0
        car.missed_gate = False
        car.last_gate_ms = self.elapsed_ms

    def step(self, throttle, steering):
        self.elapsed_ms += STEP_MS
        active = [car for car in self.cars if car.finish_ms is None]
        previous = []
        for car in active:
            if car is not self.player and self.elapsed_ms - car.last_gate_ms > 3500:
                self.recover(car)
            previous.append(car.pos.copy())
            if car is self.player:
                car.drive(throttle, steering)
            else:
                car.drive(*ai_controls(car, self.difficulty, self.elapsed_ms))

        for a, b in combinations(active, 2):
            separate(a, b)
        for car, old in zip(active, previous):
            car.pos.x = min(945, max(15, car.pos.x))
            car.pos.y = min(481, max(79, car.pos.y))
            car.check_gate(old, self.elapsed_ms)

    def update(self, elapsed_ms, throttle=0, steering=0):
        if self.finished:
            return
        countdown = min(elapsed_ms, self.countdown_ms)
        self.countdown_ms -= countdown
        self.remainder_ms += elapsed_ms - countdown
        while self.remainder_ms >= STEP_MS:
            self.remainder_ms -= STEP_MS
            # Finish the field quickly once the player is across the line.
            for _ in range(8 if self.player.finish_ms is not None else 1):
                self.step(throttle, steering)
                if self.finished:
                    self.remainder_ms = 0
                    return
