"""Game engine implementing the core Fruit Catch mechanics."""

from __future__ import annotations

import random
from typing import Optional

from .models import GameState, Fruit, Bomb, PlayerAction


class GameEngine:
    """Handles game logic: spawning, movement, collisions, scoring, and game over."""

    def __init__(self, state: Optional[GameState] = None):
        self.state = state or GameState()

    @classmethod
    def create_game(
        cls,
        width: float = 800.0,
        height: float = 600.0,
        basket_width: float = 100.0,
        basket_height: float = 20.0,
        basket_speed: float = 300.0,
        max_missed_bombs: int = 3,
        spawn_interval: float = 1.0,
        fruit_speed_range: tuple[float, float] = (100.0, 200.0),
        bomb_speed_range: tuple[float, float] = (80.0, 150.0),
    ) -> "GameEngine":
        """Create a new game with the given parameters."""
        state = GameState(
            width=width,
            height=height,
            basket_x=width / 2,
            basket_width=basket_width,
            basket_height=basket_height,
            basket_speed=basket_speed,
            max_missed_bombs=max_missed_bombs,
            spawn_interval=spawn_interval,
            fruit_speed_range=fruit_speed_range,
            bomb_speed_range=bomb_speed_range,
        )
        return cls(state)

    def update(self, dt: float, action: PlayerAction) -> None:
        """Advance the game by dt seconds, applying the player's action."""
        if self.state.game_over:
            return

        # Move basket
        if action == PlayerAction.LEFT:
            self.state.basket_x -= self.state.basket_speed * dt
        elif action == PlayerAction.RIGHT:
            self.state.basket_x += self.state.basket_speed * dt
        # Clamp basket within bounds
        half_basket = self.state.basket_width / 2
        self.state.basket_x = max(half_basket, min(self.state.width - half_basket, self.state.basket_x))

        # Spawn new items
        self.state.time_since_spawn += dt
        if self.state.time_since_spawn >= self.state.spawn_interval:
            self._spawn_item()
            self.state.time_since_spawn = 0.0

        # Update positions
        for fruit in self.state.fruits:
            fruit.y += fruit.speed * dt
        for bomb in self.state.bombs:
            bomb.y += bomb.speed * dt

        # Check collisions and removals
        self._check_collisions()
        self._remove_offscreen()

        # Update timestamp
        self.state.last_update += dt

    def _spawn_item(self) -> None:
        """Spawn either a fruit or a bomb at a random x position."""
        # 70% fruit, 30% bomb
        if random.random() < 0.7:
            speed = random.uniform(*self.state.fruit_speed_range)
            fruit = Fruit(
                x=random.uniform(0, self.state.width),
                y=0.0,
                speed=speed,
            )
            self.state.fruits.append(fruit)
        else:
            speed = random.uniform(*self.state.bomb_speed_range)
            bomb = Bomb(
                x=random.uniform(0, self.state.width),
                y=0.0,
                speed=speed,
            )
            self.state.bombs.append(bomb)

    def _check_collisions(self) -> None:
        """Detect fruit caught by basket and bombs reaching the bottom."""
        basket_y = self.state.basket_y
        basket_left = self.state.basket_x - self.state.basket_width / 2
        basket_right = self.state.basket_x + self.state.basket_width / 2

        # Fruits
        remaining_fruits = []
        for fruit in self.state.fruits:
            if fruit.y + fruit.radius >= basket_y and basket_left <= fruit.x <= basket_right:
                # Caught
                self.state.score += 1
            else:
                remaining_fruits.append(fruit)
        self.state.fruits = remaining_fruits

        # Bombs
        remaining_bombs = []
        for bomb in self.state.bombs:
            if bomb.y + bomb.radius >= basket_y and basket_left <= bomb.x <= basket_right:
                # Bomb caught by basket? In this game, catching a bomb is not a miss; it's just avoided.
                # We treat it as a miss only if it reaches the bottom without being caught.
                # But the spec says "avoiding bombs" and "game ends after three bombs missed".
                # So a bomb that reaches the bottom is a miss. A bomb caught by the basket is also a miss? 
                # The description: "basket moves left and right to catch falling fruit while avoiding bombs."
                # So the basket should avoid bombs, meaning if a bomb hits the basket, it's a miss? 
                # Actually "avoiding bombs" means the basket should not touch bombs. If a bomb touches the basket, that's a miss.
                # But the spec says "game ends after three bombs missed" - missed bombs likely means bombs that fall past the basket without being caught? 
                # Let's interpret: The basket catches fruit, but bombs should be avoided. If a bomb hits the basket, that's a miss (or maybe a hit). 
                # The phrase "bombs missed" could mean bombs that the player failed to avoid (i.e., they hit the basket). 
                # Alternatively, "missed" could mean bombs that fell to the ground without being caught (but you don't catch bombs). 
                # I think the intended mechanic: The basket moves to catch fruit, but if a bomb touches the basket, you lose a life (missed bomb). 
                # So we'll treat a bomb that overlaps the basket as a missed bomb. 
                # Also, if a bomb falls past the bottom without touching the basket, it's not a miss (it just disappears). 
                # But the spec says "game ends after three bombs missed" - so we need to count bombs that hit the basket. 
                # Let's implement that: if a bomb's y + radius >= basket_y and x within basket range, then it's a miss, increment missed_bombs, remove bomb.
                # If a bomb goes below the screen without hitting the basket, we just remove it (no penalty).
                # This matches "avoiding bombs" - you must dodge them.
                self.state.missed_bombs += 1
                if self.state.missed_bombs >= self.state.max_missed_bombs:
                    self.state.game_over = True
                # Remove bomb regardless
            else:
                remaining_bombs.append(bomb)
        self.state.bombs = remaining_bombs

    def _remove_offscreen(self) -> None:
        """Remove items that have fallen below the screen."""
        self.state.fruits = [f for f in self.state.fruits if f.y - f.radius <= self.state.height]
        self.state.bombs = [b for b in self.state.bombs if b.y - b.radius <= self.state.height]

    def get_state(self) -> GameState:
        """Return the current game state."""
        return self.state