"""
Core game engine implementing the snake mechanics.
"""

from __future__ import annotations

import random
from typing import List, Optional

from .models import (
    Direction,
    Food,
    GameConfig,
    GameState,
    GameStatus,
    Obstacle,
    Position,
    PowerUpType,
    Snake,
)


class GameEngine:
    """
    Handles the game loop, movement, collisions, scoring, and level progression.
    """

    def __init__(self, config: Optional[GameConfig] = None) -> None:
        self.config = config or GameConfig()
        self._rng = random.Random(self.config.random_seed)
        self.reset()

    def reset(self) -> None:
        """Reset the game to its initial state."""
        self.state = GameState(
            snake=self._create_initial_snake(),
            food=self._create_initial_food(),
            obstacles=self._create_initial_obstacles(),
            score=0,
            level=1,
            speed=self.config.initial_speed,
            status=GameStatus.ACTIVE,
        )

    def _create_initial_snake(self) -> Snake:
        """Create the snake at the starting position."""
        body = []
        head = self.config.initial_snake_position
        # Build body backwards from head
        for i in range(self.config.initial_snake_length):
            body.append(head)
            # Move opposite to initial direction to place segments behind
            opposite = self._opposite_direction(self.config.initial_direction)
            head = head + Position(*opposite.value)
        return Snake(body=body, direction=self.config.initial_direction)

    def _create_initial_food(self) -> Food:
        """Place the first food item at a random free position."""
        pos = self._random_free_position()
        return Food(position=pos, type=PowerUpType.NORMAL, points=self.config.normal_points)

    def _create_initial_obstacles(self) -> List[Obstacle]:
        """Place obstacles for level 1."""
        return self._generate_obstacles(self.config.obstacle_count_per_level)

    def _generate_obstacles(self, count: int) -> List[Obstacle]:
        """Generate a list of obstacles at random free positions."""
        obstacles = []
        for _ in range(count):
            pos = self._random_free_position(exclude=obstacles)
            obstacles.append(Obstacle(position=pos))
        return obstacles

    def _random_free_position(
        self, exclude: Optional[List[Obstacle]] = None
    ) -> Position:
        """Return a random position not occupied by snake, food, or obstacles."""
        occupied = set(self.state.snake.body)
        if self.state.food:
            occupied.add(self.state.food.position)
        if exclude:
            for obs in exclude:
                occupied.add(obs.position)
        while True:
            x = self._rng.randint(0, self.config.width - 1)
            y = self._rng.randint(0, self.config.height - 1)
            pos = Position(x, y)
            if pos not in occupied:
                return pos

    def change_direction(self, new_direction: Direction) -> bool:
        """
        Attempt to change the snake's direction.
        Returns True if the change is valid and applied, False otherwise.
        """
        if self.state.status != GameStatus.ACTIVE:
            return False
        if new_direction == self.state.snake.direction:
            return True  # no-op
        # Prevent reversing into itself
        if new_direction == self._opposite_direction(self.state.snake.direction):
            return False
        self.state.snake.direction = new_direction
        return True

    def step(self) -> None:
        """
        Advance the game by one tick.
        Moves the snake, checks collisions, handles food and power-ups.
        """
        if self.state.status != GameStatus.ACTIVE:
            return

        self._move_snake()
        self._check_collisions()
        if self.state.status != GameStatus.ACTIVE:
            return

        self._check_food()
        self._update_power_up_timers()
        self._check_level_progression()
        self._check_win_condition()

    def _move_snake(self) -> None:
        """Move the snake one step in its current direction."""
        snake = self.state.snake
        new_head = snake.head + Position(*snake.direction.value)
        # Insert new head
        snake.body.insert(0, new_head)
        # If growth pending, consume one and don't remove tail
        if snake.growth_pending > 0:
            snake.growth_pending -= 1
        else:
            snake.body.pop()

    def _check_collisions(self) -> None:
        """Check for collisions with walls, obstacles, or self."""
        snake = self.state.snake
        head = snake.head

        # Wall collision
        if not (0 <= head.x < self.config.width and 0 <= head.y < self.config.height):
            self._lose()
            return

        # Obstacle collision
        for obs in self.state.obstacles:
            if head == obs.position:
                if snake.shield_active:
                    # Shield absorbs the hit
                    snake.shield_active = False
                    # Remove the obstacle? Or just ignore? We'll remove it.
                    self.state.obstacles.remove(obs)
                else:
                    self._lose()
                return

        # Self collision (head collides with body, but head is at index 0)
        if head in snake.body[1:]:
            if snake.shield_active:
                snake.shield_active = False
            else:
                self._lose()

    def _check_food(self) -> None:
        """Check if the snake ate the food and apply effects."""
        snake = self.state.snake
        if snake.head == self.state.food.position:
            food = self.state.food
            # Add points
            self.state.score += food.points
            # Apply power-up effects
            if food.type == PowerUpType.SLOW:
                self.state.slow_remaining = self.config.slow_duration
                # Slow effect: reduce speed temporarily
                self.state.speed = max(
                    0.1, self.state.speed - 0.2
                )  # arbitrary reduction
            elif food.type == PowerUpType.SHIELD:
                self.state.shield_remaining = self.config.shield_duration
                snake.shield_active = True
            else:
                # Normal food: grow by 1
                snake.growth_pending += 1

            # Spawn new food
            self.state.food = self._spawn_food()

    def _spawn_food(self) -> Food:
        """Spawn a new food item with a random type."""
        pos = self._random_free_position()
        # Random type with probabilities: 70% normal, 15% slow, 15% shield
        roll = self._rng.random()
        if roll < 0.7:
            ftype = PowerUpType.NORMAL
            points = self.config.normal_points
        elif roll < 0.85:
            ftype = PowerUpType.SLOW
            points = self.config.slow_points
        else:
            ftype = PowerUpType.SHIELD
            points = self.config.shield_points
        return Food(position=pos, type=ftype, points=points)

    def _update_power_up_timers(self) -> None:
        """Decrement power-up timers and clear effects when they expire."""
        if self.state.slow_remaining > 0:
            self.state.slow_remaining -= 1
            if self.state.slow_remaining == 0:
                # Restore speed to base level
                self.state.speed = self.config.initial_speed + (
                    self.state.level - 1
                ) * self.config.speed_increment

        if self.state.shield_remaining > 0:
            self.state.shield_remaining -= 1
            if self.state.shield_remaining == 0:
                self.state.snake.shield_active = False

    def _check_level_progression(self) -> None:
        """Advance to the next level if score threshold is met."""
        if self.state.level >= self.config.max_level:
            return
        threshold = self.config.level_up_score * self.state.level
        if self.state.score >= threshold:
            self.state.level += 1
            # Increase speed
            self.state.speed += self.config.speed_increment
            # Add more obstacles
            new_obstacles = self._generate_obstacles(
                self.config.obstacle_count_per_level
            )
            self.state.obstacles.extend(new_obstacles)

    def _check_win_condition(self) -> None:
        """Check if the player has won."""
        if self.state.score >= self.config.win_score:
            self.state.status = GameStatus.WON

    def _lose(self) -> None:
        """Set the game status to lost."""
        self.state.status = GameStatus.LOST

    def _opposite_direction(self, direction: Direction) -> Direction:
        """Return the opposite direction."""
        mapping = {
            Direction.UP: Direction.DOWN,
            Direction.DOWN: Direction.UP,
            Direction.LEFT: Direction.RIGHT,
            Direction.RIGHT: Direction.LEFT,
        }
        return mapping[direction]

    def get_state(self) -> GameState:
        """Return a copy of the current game state."""
        # Deep copy to prevent external mutation
        import copy

        return copy.deepcopy(self.state)