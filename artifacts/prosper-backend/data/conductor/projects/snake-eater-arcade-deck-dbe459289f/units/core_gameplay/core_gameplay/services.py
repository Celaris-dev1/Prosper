"""Game engine implementing the core snake mechanics."""
from __future__ import annotations

import random
from typing import List, Optional, Set

from .models import Direction, Point, Snake, PowerUp, GameState


class GameEngine:
    """Handles game state transitions, scoring, and win/lose conditions."""

    def __init__(self, width: int = 20, height: int = 20, win_food_count: int = 10):
        self.width = width
        self.height = height
        self.win_food_count = win_food_count
        self.state: Optional[GameState] = None

    def start_game(self) -> GameState:
        """Initialize a new game with a centered snake, food, and obstacles."""
        start_x = self.width // 2
        start_y = self.height // 2
        snake = Snake(
            body=[
                Point(start_x, start_y),
                Point(start_x - 1, start_y),
                Point(start_x - 2, start_y),
            ]
        )
        obstacles = self._generate_obstacles(snake)
        food = self._place_food(snake, obstacles)
        state = GameState(
            width=self.width,
            height=self.height,
            snake=snake,
            food=food,
            obstacles=obstacles,
            win_food_count=self.win_food_count,
        )
        self.state = state
        return state

    def _generate_obstacles(self, snake: Snake) -> Set[Point]:
        """Create a simple maze pattern of obstacles (random blocks)."""
        obstacles: Set[Point] = set()
        # Place a few random blocks, avoiding the snake's initial body
        for _ in range(self.width * self.height // 10):
            x = random.randint(0, self.width - 1)
            y = random.randint(0, self.height - 1)
            p = Point(x, y)
            if p not in snake.body:
                obstacles.add(p)
        return obstacles

    def _place_food(self, snake: Snake, obstacles: Set[Point]) -> Point:
        """Find a free cell for food."""
        while True:
            x = random.randint(0, self.width - 1)
            y = random.randint(0, self.height - 1)
            p = Point(x, y)
            if p not in snake.body and p not in obstacles:
                return p

    def process_input(self, direction: Direction) -> None:
        """Queue a direction change for the snake."""
        if self.state is None or self.state.game_over:
            return
        self.state.snake.set_direction(direction)

    def update(self) -> GameState:
        """Advance the game by one tick."""
        if self.state is None or self.state.game_over:
            return self.state

        state = self.state
        state.turn += 1

        # Move the snake
        state.snake.move()

        # Wall collision always ends the game
        if state.is_wall_collision():
            state.game_over = True
            return state

        # Self/obstacle collisions are ignored while shield is active
        if not state.shield_active:
            if state.is_self_collision() or state.is_obstacle_collision():
                state.game_over = True
                return state

        # Food consumption
        if state.snake.head == state.food:
            state.snake.grow(1)
            state.score += 10
            state.food_collected += 1
            state.food = self._place_food(state.snake, state.obstacles)

            # Win condition
            if state.food_collected >= state.win_food_count:
                state.won = True
                state.game_over = True
                return state

            # Level progression (every 5 foods)
            if state.food_collected % 5 == 0:
                state.level += 1
                state.speed *= 1.1

        # Power-up collection
        for powerup in state.powerups:
            if state.snake.head == powerup.position:
                if powerup.kind == "grow":
                    state.snake.grow(2)
                    state.score += 5
                elif powerup.kind == "shield":
                    state.shield_active = True
                    state.shield_turns = 5
                    state.score += 15
                state.powerups.remove(powerup)
                break

        # Shield timer
        if state.shield_active:
            state.shield_turns -= 1
            if state.shield_turns <= 0:
                state.shield_active = False

        # Random power-up spawn (2% chance per tick, max 2 on board)
        if random.random() < 0.02 and len(state.powerups) < 2:
            free_positions = self._get_free_positions(state)
            if free_positions:
                pos = random.choice(free_positions)
                kind = random.choice(["grow", "shield"])
                state.powerups.append(PowerUp(position=pos, kind=kind))

        return state

    def _get_free_positions(self, state: GameState) -> List[Point]:
        """Return all board cells not occupied by snake, food, obstacles, or power-ups."""
        occupied = (
            set(state.snake.body)
            | {state.food}
            | state.obstacles
            | {p.position for p in state.powerups}
        )
        free = []
        for x in range(state.width):
            for y in range(state.height):
                p = Point(x, y)
                if p not in occupied:
                    free.append(p)
        return free

    def get_state(self) -> Optional[GameState]:
        """Return the current game state."""
        return self.state