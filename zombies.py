"""Fixed-step rules for Zombie Hex, independent of input, drawing and sound."""
from dataclasses import dataclass, field
from itertools import combinations
from random import Random

from pygame.math import Vector2


STEP_MS = 10
DT = STEP_MS / 1000
WAVES = 5
MAX_HEALTH = 5
WEAPONS = ("ember", "frost", "void")
COOLDOWN = {"ember": 180, "frost": 540, "void": 480}
DAMAGE = {"ember": 2, "frost": 2, "void": 5}
BUFF_MS = {"haste": 5000, "freeze": 2500, "shield": 3500}
DROPS = ("freeze", "shield", "heart", "haste")
HEALTH = {"walker": 4, "runner": 2, "brute": 15}
SPEED = {"walker": 60, "runner": 107, "brute": 44}
RADIUS = {"walker": 13, "runner": 11, "brute": 20}
DIFFICULTY = {"Easy": 0.78, "Medium": 1.0, "Hard": 1.23}


def keep_inside(pos):
    pos.x = min(920, max(40, pos.x))
    pos.y = min(464, max(92, pos.y))


@dataclass(eq=False)
class Zombie:
    kind: str
    pos: Vector2
    slow_ms: int = 0
    hit_ms: int = 0
    hp: int = field(init=False)

    def __post_init__(self):
        self.hp = HEALTH[self.kind]


@dataclass
class Bolt:
    weapon: str
    pos: Vector2
    velocity: Vector2
    # A piercing bolt must only hit each zombie once, even across several ticks.
    hits: set[Zombie] = field(default_factory=set)


@dataclass
class Pickup:
    kind: str
    pos: Vector2
    ms: int = 12000


class Arena:
    def __init__(self, difficulty, weapon, rng=None):
        self.factor = DIFFICULTY[difficulty]
        self.rng = rng or Random()
        self.weapon = weapon
        self.player = Vector2(480, 278)
        self.aim = Vector2(1, 0)
        self.health = MAX_HEALTH
        self.hurt_ms = self.cooldown_ms = 0
        self.buffs = dict.fromkeys(BUFF_MS, 0)
        self.pickups = [Pickup("haste", Vector2(595, 278))]
        self.zombies = []
        self.bolts = []
        self.events = []
        self.elapsed_ms = self.remainder_ms = 0
        self.wave = self.kills = self.break_ms = 0
        self.result = None
        self.start_wave()

    def start_wave(self):
        self.wave += 1
        self.wave_size = 6 + 6 * self.wave
        self.remaining = self.wave_size
        self.interval_ms = round((920 - 100 * self.wave) / self.factor)
        self.spawn_ms = self.interval_ms
        for side in range(4):
            self.spawn(side)

    def spawn(self, side):
        # Enter from a random spot on the edge, never right beside the player.
        if side < 2:
            pos = Vector2(22 if side == 0 else 938, self.rng.randint(92, 464))
        else:
            pos = Vector2(self.rng.randint(40, 920), 84 if side == 2 else 472)
        if pos.distance_squared_to(self.player) < 180 ** 2:
            pos = Vector2(960, 556) - pos
        index = self.wave_size - self.remaining
        kind = "walker"
        if self.wave >= 3 and index % 7 == 0:
            kind = "brute"
        elif self.wave >= 2 and index % 3 == 1:
            kind = "runner"
        self.zombies.append(Zombie(kind, pos))
        self.remaining -= 1

    def collect(self):
        for item in self.pickups.copy():
            item.ms -= STEP_MS
            if self.player.distance_squared_to(item.pos) <= 28 ** 2:
                if item.kind == "heart":
                    self.health = min(MAX_HEALTH, self.health + 1)
                else:
                    self.buffs[item.kind] = BUFF_MS[item.kind]
                self.events.append((item.kind, item.pos))
                self.pickups.remove(item)
            elif item.ms <= 0:
                self.pickups.remove(item)

    def shoot(self, fire, target):
        if target is None:
            if not self.zombies:
                return
            target = min(self.zombies, key=lambda z: z.pos.distance_squared_to(self.player)).pos
        direction = target - self.player
        if direction.length_squared():
            self.aim = direction.normalize()
        if not fire or self.cooldown_ms:
            return
        self.cooldown_ms = COOLDOWN[self.weapon] // (2 if self.buffs["haste"] else 1)
        angles = (-18, -9, 0, 9, 18) if self.weapon == "frost" else (0,)
        speed = 740 if self.weapon == "void" else 530
        for angle in angles:
            self.bolts.append(Bolt(self.weapon, self.player.copy(), self.aim.rotate(angle) * speed))
        self.events.append((self.weapon, self.player + self.aim * 22))

    def hit(self, zombie, bolt):
        zombie.hp -= DAMAGE[bolt.weapon]
        zombie.hit_ms = 90
        if bolt.weapon == "frost":
            zombie.slow_ms = 1400
        if zombie.hp <= 0:
            self.zombies.remove(zombie)
            self.kills += 1
            self.events.append(("kill", zombie.pos))
            if self.kills % 6 == 2:
                kind = DROPS[(self.kills // 6) % len(DROPS)]
                pos = zombie.pos.copy()
                keep_inside(pos)
                self.pickups.append(Pickup(kind, pos))

    def move_bolts(self):
        for bolt in self.bolts.copy():
            bolt.pos += bolt.velocity * DT
            if not (0 <= bolt.pos.x <= 960 and 60 <= bolt.pos.y < 496):
                self.bolts.remove(bolt)
                continue
            for zombie in self.zombies.copy():
                if zombie in bolt.hits or bolt.pos.distance_squared_to(zombie.pos) > (RADIUS[zombie.kind] + 5) ** 2:
                    continue
                self.hit(zombie, bolt)
                if bolt.weapon != "void":
                    self.bolts.remove(bolt)
                    break
                bolt.hits.add(zombie)

    def move_zombies(self):
        for zombie in self.zombies:
            zombie.hit_ms = max(0, zombie.hit_ms - STEP_MS)
            zombie.slow_ms = max(0, zombie.slow_ms - STEP_MS)
        if self.buffs["freeze"]:
            return
        for zombie in self.zombies:
            delta = self.player - zombie.pos
            speed = (SPEED[zombie.kind] + 8 * (self.wave - 1)) * self.factor
            distance = delta.length()
            if distance:
                zombie.pos += delta * (speed * DT * (0.4 if zombie.slow_ms else 1) / distance)
            if distance < RADIUS[zombie.kind] + 11 and not (self.hurt_ms or self.buffs["shield"]):
                self.health -= 1
                self.hurt_ms = 1200
                self.events.append(("hurt", self.player.copy()))
                if not self.health:
                    self.result = "lose"
                    return

        # Spread the horde out so enemies stay visible when they converge.
        for a, b in combinations(self.zombies, 2):
            delta = b.pos - a.pos
            distance = delta.length()
            overlap = RADIUS[a.kind] + RADIUS[b.kind] - distance
            if overlap > 0:
                push = (delta / distance if distance else Vector2(1, 0)) * (overlap / 2)
                a.pos -= push
                b.pos += push

    def step(self, movement, fire, target):
        self.elapsed_ms += STEP_MS
        self.player += movement * (196 * DT)
        keep_inside(self.player)
        self.hurt_ms = max(0, self.hurt_ms - STEP_MS)
        self.cooldown_ms = max(0, self.cooldown_ms - STEP_MS)
        for kind in self.buffs:
            self.buffs[kind] = max(0, self.buffs[kind] - STEP_MS)
        self.collect()
        if self.break_ms:
            self.break_ms -= STEP_MS
            if not self.break_ms:
                self.start_wave()
            return
        if self.remaining:
            self.spawn_ms -= STEP_MS
            if self.spawn_ms <= 0:
                self.spawn(self.rng.randrange(4))
                self.spawn_ms += self.interval_ms
        self.shoot(fire, target)
        self.move_bolts()
        self.move_zombies()
        if not self.remaining and not self.zombies:
            self.bolts.clear()
            if self.wave == WAVES:
                self.result = "win"
            else:
                self.break_ms = 2200
                self.events.append(("wave", self.player.copy()))

    def update(self, elapsed_ms, movement=(0, 0), fire=False, target=None):
        """Use a mouse target when provided, otherwise aim at the nearest zombie."""
        self.events.clear()
        direction = Vector2(movement)
        if direction.length_squared() > 1:
            direction.normalize_ip()
        self.remainder_ms += elapsed_ms
        while self.remainder_ms >= STEP_MS and not self.result:
            self.remainder_ms -= STEP_MS
            self.step(direction, fire, target)
