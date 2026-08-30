"""Game engine for Snake Eater Arcade Deck.

Handles the core game loop: movement, collision detection, food/power-up
consumption, scoring, level progression, and win/lose conditions.
"""

from __future__ import annotations

import random
from typing import Optional

from .models import (
    DEFAULT_CONFIG,
    Direction,
    GameConfig,
    GameState,
    GameStatus,
    Point,
    PowerUp,
    PowerUpType,
    create_random_point,
)


class GameEngine:
    """Encapsulates the game logic and state transitions."""

    def __init__(self, config: Optional[GameConfig] = None) -> None:
        """Initialize the engine with a configuration.

        Args:
            config: Game configuration; uses DEFAULT_CONFIG if None.
        """
        self.config = config or DEFAULT_CONFIG
        self.rng = random.Random(self.config.random_seed)
        self.state: Optional[GameState] = None
        self.reset()

    def reset(self) -> None:
        """Reset the game to its initial state."""
        cfg = self.config
        # Place snake in the middle, moving right
        start_x = cfg.grid_width // 2
        start_y = cfg.grid_height // 2
        snake = [
            Point(start_x - i, start_y) for i in range(cfg.initial_snake_length)
        ]
        # Generate food away from snake
        excluded = set(snake)
        food = create_random_point(cfg.grid_width, cfg.grid_height, excluded, self.rng)
        self.state = GameState(
            snake=snake,
            direction=Direction.RIGHT,
            food=food,
            score=0,
            level=1,
            speed=cfg.initial_speed,
            powerups=[],
            obstacles=[],
            status=GameStatus.PLAYING,
        )

    def apply_input(self, direction: Direction) -> None:
        """Set the snake's direction based on player input.

        Args:
            direction: Desired movement direction.

        Raises:
            ValueError: If the direction is invalid or would reverse the snake.
        """
        if not isinstance(direction, Direction):
            raise TypeError("direction must be a Direction")
        if self.state is None or self.state.status != GameStatus.PLAYING:
            return
        # Prevent reversing into itself
        current = self.state.direction
        if (current.value[0] + direction.value[0] == 0 and
                current.value[1] + direction.value[1] == 0):
            raise ValueError("Cannot reverse direction")
        self.state.direction = direction

    def step(self) -> None:
        """Advance the game by one tick.

        Moves the snake, checks collisions, processes food/power-ups,
        updates score, and evaluates win/lose conditions.
        """
        if self.state is None or self.state.status != GameStatus.PLAYING:
            return

        state = self.state
        cfg = self.config

        # Compute new head position
        head = state.snake[0]
        delta = state.direction.value
        new_head = Point(head.x + delta[0], head.y + delta[1])

        # Check wall collision
        if not (0 <= new_head.x < cfg.grid_width and 0 <= new_head.y < cfg.grid_height):
            self._handle_collision(obstacle=True)
            return

        # Check obstacle collision
        if new_head in state.obstacles:
            self._handle_collision(obstacle=True)
            return

        # Check self-collision (excluding tail if it will move)
        will_grow = new_head == state.food
        body_to_check = state.snake[:-1] if not will_grow else state.snake
        if new_head in body_to_check:
            self._handle_collision(obstacle=False)
            return

        # Move snake
        state.snake.insert(0, new_head)
        if not will_grow:
            state.snake.pop()
        else:
            # Eat food
            state.score += cfg.food_points
            self._spawn_food()
            # Possibly spawn a power-up
            if self.rng.random() < cfg.powerup_spawn_chance:
                self._spawn_powerup()

        # Process power-ups at the new head position
        self._collect_powerups(new_head)

        # Update timers for slow/shield
        self._update_effect_timers()

        # Check level progression
        self._check_level_progression()

        # Increment step counter
        state.steps_taken += 1

        # Check win condition
        if state.level > cfg.max_level:
            state.status = GameStatus.WON

    def _handle_collision(self, obstacle: bool) -> None:
        """Handle a collision event.

        If shield is active, consume it and continue; otherwise lose the game.

        Args:
            obstacle: True if collision was with wall/obstacle, False if self.
        """
        state = self.state
        if state is None:
            return
        if state.shield_active:
            state.shield_active = False
            state.shield_remaining = 0
            # Do not lose; just continue (the collision is negated)
            return
        state.status = GameStatus.LOST

    def _spawn_food(self) -> None:
        """Place a new food item at a random free location."""
        state = self.state
        if state is None:
            return
        cfg = self.config
        excluded = set(state.snake) | set(state.obstacles)
        try:
            state.food = create_random_point(
                cfg.grid_width, cfg.grid_height, excluded, self.rng
            )
        except ValueError:
            # No free cells -> win
            state.status = GameStatus.WON

    def _spawn_powerup(self) -> None:
        """Place a random power-up at a free location."""
        state = self.state
        if state is None:
            return
        cfg = self.config
        excluded = set(state.snake) | set(state.obstacles) | {state.food}
        try:
            pos = create_random_point(
                cfg.grid_width, cfg.grid_height, excluded, self.rng
            )
        except ValueError:
            return  # No space, skip
        ptype = self.rng.choice(list(PowerUpType))
        duration = cfg.powerup_duration if ptype != PowerUpType.GROW else 0
        state.powerups.append(PowerUp(type=ptype, position=pos, duration=duration))

    def _collect_powerups(self, head: Point) -> None:
        """Apply any power-ups at the given position and remove them."""
        state = self.state
        if state is None:
            return
        cfg = self.config
        collected = [p for p in state.powerups if p.position == head]
        for powerup in collected:
            state.powerups.remove(powerup)
            state.score += cfg.powerup_points
            if powerup.type == PowerUpType.GROW:
                # Grow by adding a tail segment (will be handled by not popping)
                # We simulate growth by adding a dummy segment at the end
                # The next step will not pop because we set a flag? Simpler:
                # We'll just add an extra segment immediately.
                tail = state.snake[-1]
                state.snake.append(tail)  # Duplicate tail to grow
            elif powerup.type == PowerUpType.SLOW:
                state.slow_active = True
                state.slow_remaining = powerup.duration
            elif powerup.type == PowerUpType.SHIELD:
                state.shield_active = True
                state.shield_remaining = powerup.duration

    def _update_effect_timers(self) -> None:
        """Decrement active effect timers and deactivate when expired."""
        state = self.state
        if state is None:
            return
        if state.slow_active:
            state.slow_remaining -= 1
            if state.slow_remaining <= 0:
                state.slow_active = False
        if state.shield_active:
            state.shield_remaining -= 1
            if state.shield_remaining <= 0:
                state.shield_active = False

    def _check_level_progression(self) -> None:
        """Advance level when a threshold is reached.

        The threshold is based on the number of food items eaten.
        For simplicity, we use score thresholds: each level requires
        `level * 5` food points (i.e., 5 food items per level).
        """
        state = self.state
        if state is None:
            return
        cfg = self.config
        # Determine required score for next level
        required_score = state.level * 5 * cfg.food_points
        if state.score >= required_score and state.level < cfg.max_level:
            state.level += 1
            state.speed += cfg.speed_increment_per_level
            state.score += cfg.level_bonus
            # Add a few obstacles for the new level
            self._add_obstacles_for_level(state.level)

    def _add_obstacles_for_level(self, level: int) -> None:
        """Generate obstacles for the given level.

        Obstacles are placed in a pattern that becomes denser with level.
        """
        state = self.state
        if state is None:
            return
        cfg = self.config
        # Clear previous obstacles
        state.obstacles = []
        # Add a simple border pattern for levels >= 2
        if level >= 2:
            # Add a few random obstacles, avoiding snake and food
            num_obstacles = min(level * 2, (cfg.grid_width * cfg.grid_height) // 10)
            excluded = set(state.snake) | {state.food}
            for _ in range(num_obstacles):
                try:
                    pos = create_random_point(
                        cfg.grid_width, cfg.grid_height, excluded, self.rng
                    )
                    state.obstacles.append(pos)
                    excluded.add(pos)
                except ValueError:
                    break


def create_game(config: Optional[GameConfig] = None) -> GameEngine:
    """Factory function to create a new game engine.

    Args:
        config: Optional game configuration.

    Returns:
        A GameEngine instance ready to play.
    """
    return GameEngine(config)