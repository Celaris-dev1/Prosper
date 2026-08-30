"""
Core game logic for Snake Eater Reborn.
Handles game state updates, movement, collisions, and scoring.
"""

import random
from typing import Optional

from core_gameplay.models import Point, Snake, Food, GameState
from core_gameplay.constants import (
    GRID_WIDTH, GRID_HEIGHT, INITIAL_SNAKE_LENGTH, INITIAL_SNAKE_DIRECTION,
    DIRECTIONS, OPPOSITE_DIRECTIONS, SCORE_PER_FOOD
)

class Game:
    """
    Manages the core gameplay loop, state, and rules for Snake Eater Reborn.
    """

    def __init__(self, grid_width: int = GRID_WIDTH, grid_height: int = GRID_HEIGHT):
        """
        Initializes a new game instance.
        """
        self.grid_width = grid_width
        self.grid_height = grid_height
        self.state: Optional[GameState] = None
        self.reset_game()

    def reset_game(self) -> None:
        """
        Resets the game to its initial state.
        """
        initial_snake_head_x = self.grid_width // 2
        initial_snake_head_y = self.grid_height // 2
        initial_snake_body = [
            Point(initial_snake_head_x - i, initial_snake_head_y)
            for i in range(INITIAL_SNAKE_LENGTH)
        ]
        initial_snake = Snake(body=initial_snake_body, direction=INITIAL_SNAKE_DIRECTION, alive=True)

        self.state = GameState(
            snake=initial_snake,
            food=self._spawn_food(initial_snake.body),
            score=0,
            game_over=False,
            grid_width=self.grid_width,
            grid_height=self.grid_height
        )

    def _spawn_food(self, snake_body: List[Point]) -> Food:
        """
        Spawns food at a random location not occupied by the snake.
        Raises RuntimeError if no free space is found (should not happen in normal play).
        """
        available_positions = []
        for x in range(self.grid_width):
            for y in range(self.grid_height):
                point = Point(x, y)
                if point not in snake_body:
                    available_positions.append(point)

        if not available_positions:
            raise RuntimeError("No free space to spawn food!")

        food_position = random.choice(available_positions)
        return Food(position=food_position)

    def change_direction(self, new_direction: str) -> None:
        """
        Changes the snake's direction based on player input.
        Prevents immediate U-turns.
        """
        if self.state and self.state.snake.alive and not self.state.game_over:
            new_direction = new_direction.upper()
            current_direction = self.state.snake.direction
            if new_direction in DIRECTIONS and new_direction != OPPOSITE_DIRECTIONS.get(current_direction):
                self.state.snake.direction = new_direction

    def update(self) -> None:
        """
        Updates the game state for one tick.
        Moves the snake, checks for collisions, handles food consumption, and updates score.
        """
        if not self.state or self.state.game_over or not self.state.snake.alive:
            return

        snake = self.state.snake
        current_head = snake.body[0]
        dx, dy = DIRECTIONS[snake.direction]
        new_head = Point(current_head.x + dx, current_head.y + dy)

        # Check for collisions
        if self._is_collision(new_head, snake.body):
            snake.alive = False
            self.state.game_over = True
            return

        # Move snake
        snake.body.insert(0, new_head)

        # Check if food was eaten
        if new_head == self.state.food.position:
            self.state.score += SCORE_PER_FOOD
            try:
                self.state.food = self._spawn_food(snake.body)
            except RuntimeError:
                # If no space for food, game might end or enter a special state
                # For now, we'll just mark it as game over if no food can be spawned.
                snake.alive = False
                self.state.game_over = True
                return
        else:
            # Remove tail if no food was eaten
            snake.body.pop()

    def _is_collision(self, head: Point, snake_body: List[Point]) -> bool:
        """
        Checks if the snake's head collides with walls or its own body.
        """
        # Wall collision
        if not (0 <= head.x < self.grid_width and 0 <= head.y < self.grid_height):
            return True

        # Self-collision (check against body segments, excluding the current tail if not growing)
        # The new head cannot collide with the body *except* the very last segment if it's about to be removed.
        # A simpler way is to check against all body segments, and if the head is the same as the tail, it's fine.
        # However, if the snake is not growing, the tail will be removed, so it's not a collision.
        # If the snake *is* growing (just ate food), the tail is NOT removed, so it *is* a collision if head == tail.
        # Let's simplify: check against all body parts *except* the last one if the snake is not growing.
        # Or, more robustly: check against all body parts *except* the current tail if the head is not the food.
        # The current implementation of `update` removes the tail *after* collision check, so we check against the current body.
        # If the new head is the same as the current tail, it's not a collision if the tail is about to be removed.
        # This logic is tricky. A common approach is to check against `snake_body[1:]` (all but current head)
        # and if the snake just ate food, the tail won't be removed, so `snake_body` will be longer.
        # Let's use the simpler `head in snake_body[1:]` for self-collision.
        # If the snake just ate food, the tail won't be popped, so `snake_body` will be one longer.
        # If `new_head` is the same as `self.state.food.position`, the snake grows.
        # In this case, `snake_body` will effectively include the old tail.
        # If `new_head` is NOT `self.state.food.position`, the snake does not grow, and the tail will be popped.
        # So, we should check `new_head` against `snake_body[:-1]` (all but the tail) if not growing.
        # If growing, check against `snake_body`.

        # Let's refine: The `snake_body` passed here is the *current* body.
        # If `new_head` is equal to `snake_body[-1]` AND the snake is NOT eating food, it's not a collision
        # because the tail will be removed.
        # Otherwise, if `new_head` is in `snake_body`, it's a collision.

        # Check against all body parts except the last one (which will be removed if not eating food)
        # If the snake just ate food, the body will grow, so the tail won't be removed.
        # The `update` method first inserts `new_head`, then checks for food.
        # So, `snake_body` here is the *old* body.
        # The `new_head` is compared against the *existing* body segments.
        # If `new_head` is `snake_body[0]`, it's the current head, which is fine.
        # If `new_head` is `snake_body[1:]`, it's a self-collision.
        # The only exception is if `new_head` is `snake_body[-1]` AND the snake is NOT eating food,
        # because that tail segment is about to disappear.

        # A robust way: check if `new_head` is in `snake_body` *excluding* the tail if the snake is not growing.
        # Since `update` handles the growth/no-growth logic, we can simplify this.
        # `snake_body` here is the body *before* the new head is added and tail potentially removed.
        # So, `new_head` should not be any part of `snake_body` *except* potentially the tail if it's about to be removed.

        # Simplified self-collision check:
        # If the new head is in any part of the snake's body *except* the very last segment (tail)
        # AND the new head is NOT the food (meaning the snake is not growing this turn), then it's a collision.
        # If the new head IS the food, the snake grows, and the tail is NOT removed.
        # So, if new_head == tail AND new_head == food, it IS a collision.
        # If new_head == tail AND new_head != food, it is NOT a collision (tail moves).
        # If new_head is any other body part, it IS a collision.

        # Let's use a clear approach:
        # 1. If the snake is about to eat food, its length will increase.
        #    In this case, the new head cannot collide with any existing body segment.
        # 2. If the snake is not about to eat food, its length remains the same.
        #    The tail segment will be removed. So, the new head cannot collide with any existing body segment
        #    *except* the tail.

        is_eating_food = (head == self.state.food.position)

        if is_eating_food:
            # If eating food, the snake grows, so the new head cannot overlap with any existing body part.
            # This includes the tail, as it won't be removed.
            return head in snake_body
        else:
            # If not eating food, the snake's length stays the same, and the tail will be removed.
            # So, the new head can overlap with the current tail without collision.
            return head in snake_body[:-1] # Check against all but the last segment

    def get_current_state(self) -> Optional[GameState]:
        """
        Returns the current immutable game state.
        """
        if self.state:
            # Return a deep copy or immutable representation if necessary for external consumption
            # For now, returning the mutable state directly for internal use.
            # If this were exposed via API, a deep copy or DTO conversion would be essential.
            return self.state
        return None