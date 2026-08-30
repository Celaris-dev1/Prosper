"""Core game loop and state management."""
from typing import List, Optional
from .player import Player
from .obstacle import Obstacle
from .score import Score


class Game:
    """Manages the game state, updates, and win/lose conditions.

    Attributes:
        screen_width: Width of the play area.
        screen_height: Height of the play area.
        player: The player object.
        obstacles: List of active obstacles.
        score: Score tracker.
        game_over: True if the game has ended (win or lose).
        win: True if the game was won, False if lost (only valid when game_over).
        spawn_timer: Accumulated time since last obstacle spawn.
        spawn_interval: Time between obstacle spawns.
        score_threshold: Score needed to win.
    """

    def __init__(
        self,
        screen_width: float = 800,
        screen_height: float = 600,
        player_speed: float = 300.0,
        obstacle_speed: float = 200.0,
        spawn_interval: float = 1.0,
        score_threshold: int = 10,
    ) -> None:
        """Initialize a new game.

        Args:
            screen_width: Width of the play area.
            screen_height: Height of the play area.
            player_speed: Player movement speed.
            obstacle_speed: Obstacle fall speed.
            spawn_interval: Seconds between obstacle spawns.
            score_threshold: Score needed to win.
        """
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.player = Player(
            x=screen_width / 2 - 25,
            y=screen_height - 50,
            width=50,
            height=30,
            speed=player_speed,
        )
        self.obstacles: List[Obstacle] = []
        self.score = Score()
        self.game_over = False
        self.win = False
        self.spawn_timer = 0.0
        self.spawn_interval = spawn_interval
        self.score_threshold = score_threshold
        self._obstacle_speed = obstacle_speed

    def reset(self) -> None:
        """Reset the game to its initial state."""
        self.player.x = self.screen_width / 2 - 25
        self.player.y = self.screen_height - 50
        self.obstacles.clear()
        self.score.reset()
        self.game_over = False
        self.win = False
        self.spawn_timer = 0.0

    def spawn_obstacle(self) -> None:
        """Create a new obstacle at a random horizontal position."""
        import random

        width = random.uniform(20, 60)
        height = random.uniform(20, 40)
        x = random.uniform(0, self.screen_width - width)
        self.obstacles.append(
            Obstacle(
                x=x,
                y=-height,
                width=width,
                height=height,
                speed=self._obstacle_speed,
            )
        )

    def _check_collision(self) -> bool:
        """Return True if the player overlaps any obstacle."""
        for obs in self.obstacles:
            if (
                self.player.x < obs.x + obs.width
                and self.player.x + self.player.width > obs.x
                and self.player.y < obs.y + obs.height
                and self.player.y + self.player.height > obs.y
            ):
                return True
        return False

    def update(self, dt: float, input_state: Optional[dict] = None) -> None:
        """Advance the game by dt seconds.

        Args:
            dt: Delta time in seconds.
            input_state: Dict with optional 'left' and 'right' booleans.
        """
        if self.game_over:
            return

        if input_state is None:
            input_state = {}

        # Update player
        self.player.update(dt, input_state, self.screen_width)

        # Spawn obstacles
        self.spawn_timer += dt
        if self.spawn_timer >= self.spawn_interval:
            self.spawn_obstacle()
            self.spawn_timer = 0.0

        # Update obstacles and remove off-screen ones
        for obs in self.obstacles:
            obs.update(dt)
        self.obstacles = [obs for obs in self.obstacles if not obs.is_off_screen(self.screen_height)]

        # Check collision
        if self._check_collision():
            self.game_over = True
            self.win = False
            return

        # Score: +1 for each obstacle that has passed the player (i.e., its top > player's bottom)
        # We'll count obstacles that have moved past the player's bottom edge and not yet counted.
        # To keep it simple, we'll increment score when an obstacle's top goes below the player's bottom.
        # We'll track a set of obstacles already counted.
        if not hasattr(self, "_counted_obstacles"):
            self._counted_obstacles = set()
        for obs in self.obstacles:
            if id(obs) not in self._counted_obstacles and obs.y > self.player.y + self.player.height:
                self.score.add(1)
                self._counted_obstacles.add(id(obs))

        # Win condition
        if self.score.value >= self.score_threshold:
            self.game_over = True
            self.win = True

    def get_state(self) -> dict:
        """Return a snapshot of the game state for rendering or serialization."""
        return {
            "player": {
                "x": self.player.x,
                "y": self.player.y,
                "width": self.player.width,
                "height": self.player.height,
            },
            "obstacles": [
                {
                    "x": obs.x,
                    "y": obs.y,
                    "width": obs.width,
                    "height": obs.height,
                }
                for obs in self.obstacles
            ],
            "score": self.score.value,
            "game_over": self.game_over,
            "win": self.win,
        }