import random
import uuid
from typing import Dict, Optional

from .models import Direction, GameState, GameStatus, Position


class GameService:
    """Core game logic for Snake Eater Reborn."""

    def __init__(self, board_width: int = 20, board_height: int = 20):
        self.board_width = board_width
        self.board_height = board_height
        self._games: Dict[str, GameState] = {}

    def create_game(self) -> GameState:
        """Create a new game with initial snake and food."""
        game_id = str(uuid.uuid4())
        # Initial snake: 3 segments in the middle, moving right
        mid_x = self.board_width // 2
        mid_y = self.board_height // 2
        snake = [
            Position(x=mid_x, y=mid_y),
            Position(x=mid_x - 1, y=mid_y),
            Position(x=mid_x - 2, y=mid_y),
        ]
        food = self._place_food(snake)
        state = GameState(
            game_id=game_id,
            snake=snake,
            food=food,
            score=0,
            status=GameStatus.ACTIVE,
            board_width=self.board_width,
            board_height=self.board_height,
        )
        self._games[game_id] = state
        return state

    def get_game(self, game_id: str) -> Optional[GameState]:
        return self._games.get(game_id)

    def delete_game(self, game_id: str) -> bool:
        return self._games.pop(game_id, None) is not None

    def move(self, game_id: str, direction: Direction) -> Optional[GameState]:
        """Advance the snake one step in the given direction."""
        state = self._games.get(game_id)
        if not state:
            return None
        if state.status != GameStatus.ACTIVE:
            return state  # Game already over/won

        # Validate direction is not reverse of current heading
        current_head = state.snake[0]
        next_head = self._next_position(current_head, direction)
        # Check if direction is opposite to current movement (if snake length > 1)
        if len(state.snake) > 1:
            second = state.snake[1]
            # If moving directly backwards, reject
            if next_head == second:
                return state  # Invalid move, ignore

        # Determine if food is eaten
        will_grow = (next_head == state.food)

        # Build new snake
        new_snake = [next_head] + state.snake
        if not will_grow:
            new_snake.pop()  # remove tail

        # Check collisions
        if self._is_collision(new_snake, will_grow):
            state.status = GameStatus.GAME_OVER
            return state

        # Check win condition
        if len(new_snake) == self.board_width * self.board_height:
            state.status = GameStatus.WON

        state.snake = new_snake
        if will_grow:
            state.score += 10
            state.food = self._place_food(new_snake)

        return state

    def _next_position(self, pos: Position, direction: Direction) -> Position:
        if direction == Direction.UP:
            return Position(x=pos.x, y=pos.y - 1)
        elif direction == Direction.DOWN:
            return Position(x=pos.x, y=pos.y + 1)
        elif direction == Direction.LEFT:
            return Position(x=pos.x - 1, y=pos.y)
        elif direction == Direction.RIGHT:
            return Position(x=pos.x + 1, y=pos.y)
        # Should never happen
        raise ValueError("Invalid direction")

    def _is_collision(self, snake: list, growing: bool) -> bool:
        """Check if head hits wall or body."""
        head = snake[0]
        # Wall collision
        if (head.x < 0 or head.x >= self.board_width or
                head.y < 0 or head.y >= self.board_height):
            return True
        # Self collision
        body = snake[1:] if growing else snake[1:-1]  # exclude tail if not growing
        return head in body

    def _place_food(self, snake: list) -> Position:
        """Place food on a random empty cell."""
        occupied = {(p.x, p.y) for p in snake}
        free_cells = [
            (x, y)
            for x in range(self.board_width)
            for y in range(self.board_height)
            if (x, y) not in occupied
        ]
        if not free_cells:
            # Board full, game should be won already
            raise RuntimeError("No free cells for food")
        x, y = random.choice(free_cells)
        return Position(x=x, y=y)