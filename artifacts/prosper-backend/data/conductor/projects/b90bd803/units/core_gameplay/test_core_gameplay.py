"""
Unit tests for core_gameplay.SnakeGame.
Run with: python -m unittest test_core_gameplay
"""

import unittest
from core_gameplay import SnakeGame


class TestSnakeGame(unittest.TestCase):

    def setUp(self):
        self.game = SnakeGame(width=10, height=10, initial_length=3)

    def test_initial_state(self):
        state = self.game.get_state()
        self.assertEqual(len(state['snake']), 3)
        self.assertEqual(state['score'], 0)
        self.assertFalse(state['game_over'])
        self.assertFalse(state['win'])
        self.assertEqual(state['direction'], 'right')
        self.assertIsNotNone(state['food'])

    def test_movement_right(self):
        initial_head = self.game.snake[0]
        self.game.step()
        new_head = self.game.snake[0]
        self.assertEqual(new_head, (initial_head[0] + 1, initial_head[1]))

    def test_direction_change(self):
        self.game.set_direction('up')
        self.assertEqual(self.game.direction, 'up')
        self.game.step()
        # Head should move up
        self.assertEqual(self.game.snake[0], (5, 4))  # assuming start at (5,5) with length 3

    def test_reverse_direction_ignored(self):
        self.game.set_direction('left')  # opposite of right, should be ignored
        self.assertEqual(self.game.direction, 'right')

    def test_invalid_direction_raises(self):
        with self.assertRaises(ValueError):
            self.game.set_direction('diagonal')

    def test_wall_collision_no_wrap(self):
        # Move right until hitting wall
        for _ in range(10):
            self.game.step()
            if self.game.game_over:
                break
        self.assertTrue(self.game.game_over)

    def test_wall_wrap(self):
        game = SnakeGame(width=5, height=5, initial_length=3, wrap=True)
        # Move right 5 steps -> head wraps to x=0
        for _ in range(5):
            game.step()
        self.assertEqual(game.snake[0][0], 0)
        self.assertFalse(game.game_over)

    def test_self_collision(self):
        # Force a loop: right, down, left, up (should collide on 4th move)
        self.game.set_direction('down')
        self.game.step()
        self.game.set_direction('left')
        self.game.step()
        self.game.set_direction('up')
        self.game.step()
        self.game.set_direction('right')
        self.game.step()
        self.assertTrue(self.game.game_over)

    def test_food_eating_and_growth(self):
        # Manually place food right in front of head
        head = self.game.snake[0]
        food_pos = (head[0] + 1, head[1])
        self.game.food = food_pos
        initial_length = len(self.game.snake)
        self.game.step()
        self.assertEqual(len(self.game.snake), initial_length + 1)  # grew
        self.assertEqual(self.game.score, 1)
        self.assertNotEqual(self.game.food, food_pos)  # new food placed

    def test_win_condition(self):
        # Fill the grid manually (simulate snake occupying all cells)
        width, height = 3, 3
        game = SnakeGame(width=width, height=height, initial_length=width)
        # Manually set snake to cover all cells except one, then eat food to fill it
        cells = [(x, y) for x in range(width) for y in range(height)]
        # Start with snake at top row, then move down to cover all
        # This is complex; we'll directly set state to test win detection via _place_food
        game.snake = cells[:-1]  # all but one cell
        game.food = cells[-1]    # last free cell
        game.step()  # eat food -> _place_food finds no free cells -> win
        self.assertTrue(game.win)
        self.assertTrue(game.game_over)

    def test_reset(self):
        self.game.set_direction('down')
        self.game.step()
        self.game.reset()
        state = self.game.get_state()
        self.assertEqual(len(state['snake']), 3)
        self.assertEqual(state['score'], 0)
        self.assertFalse(state['game_over'])


if __name__ == '__main__':
    unittest.main()