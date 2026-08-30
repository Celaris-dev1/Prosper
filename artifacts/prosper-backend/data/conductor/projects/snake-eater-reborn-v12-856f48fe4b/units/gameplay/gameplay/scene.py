from typing import List, Tuple, Callable, Optional
from .snake import Snake
from .food import Food
from .collision import check_wall, check_self

class Scene:
    def __init__(self, grid_width: int, grid_height: int, initial_snake_pos: Tuple[int, int] = (0,0), initial_direction: str = 'right', start_length: int = 3):
        self.grid_width = grid_width
        self.grid_height = grid_height
        self.snake = Snake(grid_width, grid_height, initial_snake_pos, start_length, initial_direction)
        self.food = Food(grid_width, grid_height)
        self.score = 0
        self.game_over = False
        self.listeners = []  # list of (event_name, callback)
        # Spawn initial food
        self.food.spawn(self.snake.get_body())

    def on(self, event_name: str, callback: Callable):
        """Register event listener."""
        self.listeners.append((event_name, callback))

    def _emit(self, event_name: str, **kwargs):
        for name, cb in self.listeners:
            if name == event_name:
                cb(**kwargs)

    def tick(self):
        """Advance one game step."""
        if self.game_over:
            return
        # Move snake
        new_head = self.snake.move()
        # Check wall collision
        if check_wall(new_head, self.grid_width, self.grid_height):
            self.game_over = True
            self._emit('game_over', reason='wall')
            return
        # Check self collision
        if check_self(new_head, self.snake.get_body()):
            self.game_over = True
            self._emit('game_over', reason='self')
            return
        # Check food eaten
        if self.food.get_position() == new_head:
            self.snake.grow()
            self.score += 1
            self._emit('score', score=self.score)
            # Spawn new food
            new_food_pos = self.food.spawn(self.snake.get_body())
            if new_food_pos is None:
                # No space left, game over? Or win? We'll emit game_over with reason 'win'
                self.game_over = True
                self._emit('game_over', reason='win')
                return
        # Emit move event? Not required but could be useful.
        self._emit('move', head=new_head, body=self.snake.get_body())

    def set_direction(self, direction: str) -> bool:
        """Set snake direction, returns True if accepted."""
        return self.snake.set_direction(direction)

    def get_state(self) -> dict:
        return {
            'snake': self.snake.get_body(),
            'food': self.food.get_position(),
            'score': self.score,
            'game_over': self.game_over,
            'grid_width': self.grid_width,
            'grid_height': self.grid_height
        }