import unittest

from core_gameplay.models import Direction, Point, GameStatus
from core_gameplay.services import SnakeGame


class TestSnakeGame(unittest.TestCase):
    def setUp(self):
        self.game = SnakeGame(width=10, height=10)
        self.game.start()

    def test_initial_state(self):
        state = self.game.state
        self.assertEqual(state.status, GameStatus.PLAYING)
        self.assertEqual(state.score, 0)
        self.assertEqual(len(state.snake.body), 1)
        self.assertEqual(state.snake.direction, Direction.RIGHT)

    def test_change_direction_valid(self):
        self.assertTrue(self.game.change_direction(Direction.UP))
        self.assertEqual(self.game.state.snake.direction, Direction.UP)

    def test_change_direction_opposite(self):
        self.assertFalse(self.game.change_direction(Direction.LEFT))  # opposite of RIGHT
        self.assertEqual(self.game.state.snake.direction, Direction.RIGHT)

    def test_step_moves_snake(self):
        initial_head = self.game.state.snake.head()
        self.game.step()
        new_head = self.game.state.snake.head()
        self.assertEqual(new_head, Point(initial_head.x + 1, initial_head.y))

    def test_eat_food_grows(self):
        # Force food to be directly ahead of snake
        head = self.game.state.snake.head()
        food_pos = Point(head.x + 1, head.y)
        self.game.state.food.position = food_pos
        initial_length = len(self.game.state.snake.body)
        self.game.step()
        self.assertEqual(len(self.game.state.snake.body), initial_length + 1)
        self.assertEqual(self.game.state.score, 10)

    def test_wall_collision(self):
        # Move snake to right edge
        self.game.state.snake.body = [Point(self.game.width - 1, 0)]
        self.game.state.snake.direction = Direction.RIGHT
        self.game.step()
        self.assertEqual(self.game.state.status, GameStatus.GAME_OVER)

    def test_self_collision(self):
        # Set up a snake that will collide with itself
        self.game.state.snake.body = [Point(2, 0), Point(1, 0), Point(0, 0)]
        self.game.state.snake.direction = Direction.LEFT
        self.game.step()
        self.assertEqual(self.game.state.status, GameStatus.GAME_OVER)

    def test_win_condition(self):
        # Use a 5x5 grid and fill all but one cell, then eat the last food
        game = SnakeGame(width=5, height=5)
        game.start()
        all_cells = [Point(x, y) for x in range(5) for y in range(5)]
        # Snake body covers all cells except (4,4)
        snake_body = [p for p in all_cells if p != Point(4, 4)]
        # Ensure head is at (3,4) and direction RIGHT so next move goes to (4,4)
        snake_body.remove(Point(3, 4))
        snake_body.insert(0, Point(3, 4))
        game.state.snake.body = snake_body
        game.state.snake.direction = Direction.RIGHT
        game.state.food.position = Point(4, 4)
        game.step()
        self.assertEqual(game.state.status, GameStatus.WIN)


if __name__ == "__main__":
    unittest.main()