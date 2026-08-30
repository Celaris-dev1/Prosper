from .models import GameState, Player, Collectible, Obstacle, Direction, GameStatus
from typing import List, Tuple

class GameEngine:
    def __init__(self, width: int = 10, height: int = 10, time_limit: float = 60.0):
        self.width = width
        self.height = height
        self.time_limit = time_limit
        self.state = None

    def start(self, collectibles: List[Tuple[int, int]] = None,
              obstacles: List[Tuple[int, int]] = None,
              player_start: Tuple[int, int] = (0, 0)) -> GameState:
        """Initialize a new game with given positions."""
        if not (0 <= player_start[0] < self.width and 0 <= player_start[1] < self.height):
            raise ValueError("Player start out of bounds")

        if collectibles is None:
            collectibles = [(self.width - 1, self.height - 1), (self.width // 2, self.height // 2)]
        if obstacles is None:
            obstacles = [(self.width // 2, self.height // 2 + 1)]

        # Validate all positions
        for pos in collectibles + obstacles:
            if not (0 <= pos[0] < self.width and 0 <= pos[1] < self.height):
                raise ValueError("Position out of bounds")

        # Ensure no overlapping positions
        all_positions = set(collectibles + obstacles + [player_start])
        if len(all_positions) != len(collectibles) + len(obstacles) + 1:
            raise ValueError("Positions overlap")

        self.state = GameState(
            width=self.width,
            height=self.height,
            player=Player(*player_start),
            collectibles=[Collectible(x, y) for x, y in collectibles],
            obstacles=[Obstacle(x, y) for x, y in obstacles],
            score=0,
            time_remaining=self.time_limit,
            status=GameStatus.PLAYING,
            moves=0
        )
        return self.state

    def handle_input(self, direction: Direction) -> None:
        """Process a movement command."""
        if self.state is None or self.state.status != GameStatus.PLAYING:
            return

        dx, dy = direction.value
        new_x = self.state.player.x + dx
        new_y = self.state.player.y + dy

        # Bounds check
        if not (0 <= new_x < self.width and 0 <= new_y < self.height):
            return

        # Obstacle collision -> lose
        for obs in self.state.obstacles:
            if obs.x == new_x and obs.y == new_y:
                self.state.status = GameStatus.LOST
                return

        # Move player
        self.state.player.x = new_x
        self.state.player.y = new_y
        self.state.moves += 1

        # Collectible pickup
        for coll in self.state.collectibles:
            if not coll.collected and coll.x == new_x and coll.y == new_y:
                coll.collected = True
                self.state.score += 10

        # Win condition
        if all(coll.collected for coll in self.state.collectibles):
            self.state.status = GameStatus.WON

    def update(self, dt: float) -> None:
        """Advance game time."""
        if self.state is None or self.state.status != GameStatus.PLAYING:
            return

        self.state.time_remaining -= dt
        if self.state.time_remaining <= 0:
            self.state.time_remaining = 0
            self.state.status = GameStatus.LOST

    def get_state(self) -> GameState:
        """Return the current game state."""
        return self.state