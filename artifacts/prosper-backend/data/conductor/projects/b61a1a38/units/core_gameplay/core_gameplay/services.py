import random
import uuid
from typing import Dict, Optional

from .models import GameState, Snake, Food, Direction, GameStatus


class GameService:
    def __init__(self, grid_width: int = 20, grid_height: int = 20):
        self.grid_width = grid_width
        self.grid_height = grid_height
        self.games: Dict[str, GameState] = {}

    def create_game(self) -> str:
        game_id = uuid.uuid4().hex
        start_x = self.grid_width // 2
        start_y = self.grid_height // 2
        body = [(start_x, start_y), (start_x - 1, start_y), (start_x - 2, start_y)]
        snake = Snake(body=body, direction=Direction.RIGHT)
        food = self._place_food(snake)
        state = GameState(
            grid_width=self.grid_width,
            grid_height=self.grid_height,
            snake=snake,
            food=food,
        )
        self.games[game_id] = state
        return game_id

    def get_game(self, game_id: str) -> Optional[GameState]:
        return self.games.get(game_id)

    def move(self, game_id: str, direction: Optional[Direction] = None) -> GameState:
        state = self.games.get(game_id)
        if not state:
            raise KeyError("Game not found")
        if state.status != GameStatus.ACTIVE:
            return state

        # Update direction if valid (not opposite)
        if direction is not None:
            new_dir = direction
            if (
                (new_dir == Direction.UP and state.snake.direction != Direction.DOWN)
                or (new_dir == Direction.DOWN and state.snake.direction != Direction.UP)
                or (new_dir == Direction.LEFT and state.snake.direction != Direction.RIGHT)
                or (new_dir == Direction.RIGHT and state.snake.direction != Direction.LEFT)
            ):
                state.snake.direction = new_dir

        # Compute new head
        head = state.snake.body[0]
        dx, dy = 0, 0
        if state.snake.direction == Direction.UP:
            dy = -1
        elif state.snake.direction == Direction.DOWN:
            dy = 1
        elif state.snake.direction == Direction.LEFT:
            dx = -1
        elif state.snake.direction == Direction.RIGHT:
            dx = 1
        new_head = (head[0] + dx, head[1] + dy)

        # Wall collision
        if not (0 <= new_head[0] < state.grid_width and 0 <= new_head[1] < state.grid_height):
            state.status = GameStatus.LOST
            return state

        # Self collision (tail moves unless growing)
        will_grow = (new_head == state.food.position)
        body_to_check = state.snake.body if will_grow else state.snake.body[:-1]
        if new_head in body_to_check:
            state.status = GameStatus.LOST
            return state

        # Move snake
        state.snake.body.insert(0, new_head)
        if will_grow:
            state.score += 1
            state.food = self._place_food(state.snake)
            if len(state.snake.body) == state.grid_width * state.grid_height:
                state.status = GameStatus.WON
        else:
            state.snake.body.pop()

        state.moves += 1
        return state

    def _place_food(self, snake: Snake) -> Food:
        occupied = set(snake.body)
        free_cells = [
            (x, y)
            for x in range(self.grid_width)
            for y in range(self.grid_height)
            if (x, y) not in occupied
        ]
        if not free_cells:
            # Should not happen because win is checked before this call
            return Food(position=(-1, -1))
        pos = random.choice(free_cells)
        return Food(position=pos)