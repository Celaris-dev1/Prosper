"""
Core Game class: orchestrates snake, food, collision, and scoring.
"""
import random
from .constants import GRID_WIDTH, GRID_HEIGHT, INITIAL_SNAKE_LENGTH
from .snake import Snake
from .food import Food
from .collision import check_wall_collision, check_self_collision

class Game:
    def __init__(self, width=GRID_WIDTH, height=GRID_HEIGHT):
        """
        Initialize a new game with given grid size.
        Snake starts at the center moving right.
        """
        self.width = width
        self.height = height
        self.score = 0
        self.game_over = False
        # Snake starts at center, moving right
        start_x = width // 2
        start_y = height // 2
        self.snake = Snake(start_x, start_y, 'RIGHT')
        self.food = Food()
        self.food.spawn(self.snake.body)

    def update(self, direction=None):
        """
        Advance the game by one tick.
        direction: optional new direction to apply before moving.
        Returns True if the game is still running, False if game over.
        """
        if self.game_over:
            return False

        if direction:
            self.snake.set_direction(direction)

        # Compute new head position without moving yet (to check collisions)
        dx, dy = __import__('constants', fromlist=['DIRECTIONS']).DIRECTIONS[self.snake.direction]
        new_head = (self.snake.head()[0] + dx, self.snake.head()[1] + dy)

        # Wall collision
        if check_wall_collision(new_head):
            self.game_over = True
            return False

        # Check if food is eaten (before moving, because head will move onto it)
        food_eaten = self.food.is_eaten_by(new_head)

        # Move snake (this updates body)
        self.snake.move()

        # Self-collision after moving (head is now at new_head)
        if check_self_collision(self.snake):
            self.game_over = True
            return False

        # Handle food
        if food_eaten:
            self.snake.grow()
            self.score += 1
            # Spawn new food; if no empty cells, player wins (game over)
            if not self.food.spawn(self.snake.body):
                self.game_over = True
                return False

        return True

    def get_state(self):
        """
        Return a dict with current game state for rendering.
        """
        return {
            'snake': list(self.snake.body),
            'food': self.food.position,
            'score': self.score,
            'game_over': self.game_over,
            'width': self.width,
            'height': self.height
        }

# Example usage
if __name__ == '__main__':
    game = Game()
    state = game.get_state()
    print("Initial state:", state)
    # Simulate a few moves
    for i in range(5):
        game.update()
        print("After move", i+1, game.get_state())