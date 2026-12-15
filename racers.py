"""Fixed-step racing simulation. Coordinates are in logical screen pixels."""
from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations
from math import sin

from pygame.math import Vector2


LAPS = 3
COUNTDOWN_MS = 3000
# The simulation advances 10 ms at a time. DT is the same duration in seconds.
STEP_MS = 10
DT = STEP_MS / 1000
MAX_SPEED = 218
ROAD_HALF = 46
CAR_RADIUS = 11

# The points go clockwise. The first is the start/finish line; the rest are checkpoints.
GATES = tuple(Vector2(p) for p in (
    (450, 133), (610, 133), (755, 130), (845, 163), (885, 242),
    (874, 340), (810, 410), (715, 426), (626, 389), (550, 329),
    (464, 308), (381, 336), (308, 393), (227, 426), (139, 406),
    (78, 333), (77, 241), (131, 163), (217, 133), (325, 133),
))
N = len(GATES)
# FORWARD points along the road at each gate. SIDE points across the road.
FORWARD = tuple((GATES[(i + 1) % N] - GATES[i - 1]).normalize() for i in range(N))
SIDE = tuple(v.rotate(90) for v in FORWARD)


def circuit():
    """Sample a closed Catmull-Rom curve through the gates for road and scenery."""
    # Sample 20 points along the smooth curve between each pair of gates.
    # Wrapping the indexes connects the final gate back to the first.
    for i, b in enumerate(GATES):
        a, c, d = GATES[i - 1], GATES[(i + 1) % N], GATES[(i + 2) % N]
        for j in range(20):
            t = j / 20
            yield b + 0.5 * t * (c - a + t * (2*a - 5*b + 4*c - d + t * (3*(b-c) + d-a)))


PATH = tuple(circuit())


def on_track(pos):
    # A car is on the road if its center is within half the road's width of the centerline.
    radius_squared = ROAD_HALF ** 2
    return any(pos.distance_squared_to(p) <= radius_squared for p in PATH)


@dataclass
class Car:
    number: int
    pos: Vector2
    angle: float = 0
    speed: float = 0
    passed: int = 0  # Number of checkpoint lines the car has crossed in order.
    missed_gate: bool = False
    last_gate_ms: int = 0
    finish_ms: int | None = None

    @property
    def laps(self):
        # The first crossing starts lap one. Every N crossings after that completes a lap.
        return max(0, (self.passed - 1) // N)

    def drive(self, throttle, steering):
        # Positive throttle accelerates, negative throttle brakes, and zero lets the car coast.
        if throttle > 0:
            self.speed += 132 * throttle * DT
        elif throttle < 0:
            self.speed += 270 * throttle * DT
        else:
            self.speed -= 55 * DT
        self.speed = max(0, min(self.speed, MAX_SPEED))
        # Grass pulls the car's speed down toward 68 when it is moving faster.
        if self.speed > 68 and not on_track(self.pos):
            self.speed = max(68, self.speed - 480 * DT)
        # Steering is slower at high speed. The car can turn in place to get unstuck.
        self.angle = (self.angle + steering * (208 - 58 * self.speed / MAX_SPEED) * DT) % 360
        # Move the car by speed × time in the direction it is pointing.
        self.pos += Vector2(self.speed * DT, 0).rotate(self.angle)

    def check_gate(self, previous, elapsed_ms):
        """Only a forward crossing of the next finite gate counts."""
        # Taking the remainder wraps the next gate index around to the start line.
        i = self.passed % N
        before = (previous - GATES[i]).dot(FORWARD[i])
        after = (self.pos - GATES[i]).dot(FORWARD[i])
        if before < 0 <= after:
            # A change from negative to nonnegative means the car crossed forward.
            # Find where it crossed between steps and check that the point is on the road.
            fraction = -before / (after - before)
            crossing = previous.lerp(self.pos, fraction)
            self.missed_gate = abs((crossing - GATES[i]).dot(SIDE[i])) > ROAD_HALF
            if self.missed_gate:
                return
            self.passed += 1
            self.last_gate_ms = elapsed_ms
            if self.laps == LAPS:
                # Estimate the finish time within this 10 ms step.
                self.finish_ms = elapsed_ms - round(STEP_MS * (1 - fraction))
                self.speed = 0

    def order(self):
        # Rank finishers by time, then the rest by gates passed and distance to the next gate.
        if self.finish_ms is not None:
            return (0, self.finish_ms, 0)
        i = self.passed % N
        # Measure distance to the gate segment, including its endpoints.
        delta = GATES[i] - self.pos
        lateral = max(0, abs(delta.dot(SIDE[i])) - ROAD_HALF)
        return (1, -self.passed, delta.dot(FORWARD[i]) ** 2 + lateral ** 2)


# Each difficulty sets a target speed, an angle for full steering and a steering error.
AI = {"Easy": (116, 35, 10), "Medium": (152, 23, 4), "Hard": (185, 13, 1)}
LANES = (0, -18, 18, 0)
GRID = ((376, 114), (424, 114), (409, 152), (361, 152))


def ai_controls(car, difficulty, elapsed_ms):
    speed, response, error = AI[difficulty]
    i = car.passed % N
    j = (i + 1) % N
    lane = LANES[car.number] + error * sin(elapsed_ms * 0.002 + car.number)
    target = GATES[i] + SIDE[i] * lane
    # Near a gate, aim farther ahead so the AI starts turning into the next bend.
    ahead = max(0, 40 - car.pos.distance_to(target))
    target += (GATES[j] + SIDE[j] * lane - target).normalize() * ahead
    angle = Vector2(1, 0).angle_to(target - car.pos)
    turn = (angle - car.angle + 180) % 360 - 180
    steering = max(-1, min(1, turn / response))
    # Lower the target speed when the car has a sharper turn to make.
    limit = (speed + (car.number - 2) * 7) * max(0.35, 1 - abs(turn) / 140)
    throttle = 1 if car.speed < limit else -1 if car.speed > limit + 8 else 0
    return throttle, steering


def separate(a, b):
    # Treat cars as circles for collisions. Move both apart if their circles overlap.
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
            return True
    return False


class Race:
    def __init__(self, difficulty):
        self.difficulty = difficulty
        self.cars = [Car(i, Vector2(p)) for i, p in enumerate(GRID)]
        self.player = self.cars[0]
        self.countdown_ms = COUNTDOWN_MS
        self.elapsed_ms = 0
        self.remainder_ms = 0
        self.last_player_impact_ms = None

    @property
    def finished(self):
        return all(car.finish_ms is not None for car in self.cars)

    def standings(self):
        return sorted(self.cars, key=Car.order)

    def recover(self, car):
        # Put a stuck AI car at its last completed gate or back in its starting slot.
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
        # Move every car, resolve collisions, then check for gate crossings.
        # Save the old positions to detect crossings between steps.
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
            player_contact = a is self.player or b is self.player
            if separate(a, b) and player_contact and max(a.speed, b.speed) >= 35:
                self.last_player_impact_ms = self.elapsed_ms
        for car, old in zip(active, previous):
            car.pos.x = min(945, max(15, car.pos.x))
            car.pos.y = min(481, max(79, car.pos.y))
            if car is self.player and car.speed >= 35 and (
                (car.pos.x in (15, 945) and car.pos.x != old.x)
                or (car.pos.y in (79, 481) and car.pos.y != old.y)
            ):
                self.last_player_impact_ms = self.elapsed_ms
            car.check_gate(old, self.elapsed_ms)

    def update(self, elapsed_ms, throttle=0, steering=0):
        if self.finished:
            return
        countdown = min(elapsed_ms, self.countdown_ms)
        self.countdown_ms -= countdown
        # Cars stay still during the countdown. After that, run one step for every 10 ms.
        # Carry leftover time into the next frame so physics runs at the same rate on slow frames.
        self.remainder_ms += elapsed_ms - countdown
        while self.remainder_ms >= STEP_MS:
            self.remainder_ms -= STEP_MS
            # Run the remaining cars at eight times normal speed so final results appear sooner.
            for _ in range(8 if self.player.finish_ms is not None else 1):
                self.step(throttle, steering)
                if self.finished:
                    self.remainder_ms = 0
                    return
