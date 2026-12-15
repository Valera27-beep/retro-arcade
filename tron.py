"""Grid rules and AI for one round of Tron Arena."""
from collections import deque
import random


COLS, ROWS = 65, 29
# Each direction moves one cell. In screen coordinates, y grows downward.
DIRECTIONS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}
OPPOSITE = {"up": "down", "down": "up", "left": "right", "right": "left"}
SPACE_LIMIT = 128


def neighbor(cell, direction):
    x, y = cell
    dx, dy = DIRECTIONS[direction]
    return x + dx, y + dy


def free(cell, occupied):
    # A cell is safe if it is inside the board and outside both riders' trails.
    x, y = cell
    return 0 <= x < COLS and 0 <= y < ROWS and cell not in occupied


def reachable_space(start, occupied):
    """Count connected free cells, stopping early in large open areas."""
    # Explore neighboring cells with a queue. Stop at SPACE_LIMIT to limit work per move.
    seen = {start}
    frontier = deque([start])
    while frontier:
        cell = frontier.popleft()
        for direction in DIRECTIONS:
            nxt = neighbor(cell, direction)
            if nxt not in seen and free(nxt, occupied):
                seen.add(nxt)
                if len(seen) == SPACE_LIMIT:
                    return SPACE_LIMIT
                frontier.append(nxt)
    return len(seen)


class Cycle:
    def __init__(self, start, direction):
        # The last cell in the trail doubles as the rider's current position.
        self.trail = [start]
        self.direction = direction

    @property
    def head(self):
        return self.trail[-1]

    def can_turn(self, direction):
        # A rider can keep going or turn sideways. A U-turn would hit its own trail.
        return direction in DIRECTIONS and direction != OPPOSITE[self.direction]

    def target(self, turn):
        if self.can_turn(turn):
            self.direction = turn
        return neighbor(self.head, self.direction)


class Round:
    def __init__(self):
        self.player = Cycle((COLS // 4, ROWS // 2), "right")
        self.ai = Cycle((COLS - 1 - COLS // 4, ROWS // 2), "left")
        self.occupied = {self.player.head, self.ai.head}

    def step(self, player_turn, ai_turn):
        """Resolve both moves against the same board, including both old heads."""
        # Choose both destinations before adding either one to the board.
        player = self.player.target(player_turn)
        ai = self.ai.target(ai_turn)
        if player == ai:
            return "draw"

        player_hit = not free(player, self.occupied)
        ai_hit = not free(ai, self.occupied)
        if not player_hit:
            self.player.trail.append(player)
            self.occupied.add(player)
        if not ai_hit:
            self.ai.trail.append(ai)
            self.occupied.add(ai)

        if player_hit and ai_hit:
            return "draw"
        if player_hit:
            return "ai"
        if ai_hit:
            return "player"
        return None

    def ai_direction(self, difficulty):
        heading = self.ai.direction
        # All difficulties start with the same list of legal, currently empty destinations.
        moves = [d for d in DIRECTIONS if self.ai.can_turn(d)
                 and free(neighbor(self.ai.head, d), self.occupied)]
        if not moves:
            return heading  # Trapped. The normal collision rules end the round.
        if len(moves) == 1:
            return moves[0]
        if difficulty == "Easy":
            # Usually go straight, occasionally take an unplanned turn.
            if heading in moves:
                if random.random() < 0.9:
                    return heading
                moves.remove(heading)
            return random.choice(moves)

        def score(direction):
            target = neighbor(self.ai.head, direction)
            exits = sum(free(neighbor(target, d), self.occupied) for d in DIRECTIONS)
            clear = 0
            cell = target
            for _ in range(5):
                cell = neighbor(cell, direction)
                if not free(cell, self.occupied):
                    break
                clear += 1
            # A cell next to the player could be their next destination too.
            px, py = self.player.head
            contested = abs(target[0] - px) + abs(target[1] - py) == 1
            space = reachable_space(target, self.occupied) if difficulty == "Hard" else 0
            # Compare left to right: head-on risk, room on Hard, exits, clear path, then heading.
            return not contested, space, exits, clear, direction == heading

        random.shuffle(moves)  # Break equal scores without always favoring up.
        return max(moves, key=score)
