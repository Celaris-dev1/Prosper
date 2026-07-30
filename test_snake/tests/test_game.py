"""
Tests for the Snake game logic.
Run with: pytest tests/
"""

import pytest
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from main import Snake, Food, Direction, Config, GameState


class TestSnake:
    """Tests for the Snake class."""
    
    def test_initialization(self):
        """Test snake initialization with default position."""
        snake = Snake()
        assert len(snake.body) == 3
        assert snake.direction == Direction.RIGHT
    
    def test_get_head(self):
        """Test getting the snake's head position."""
        snake = Snake((5, 5))
        assert snake.get_head() == (5, 5)
    
    def test_set_direction(self):
        """Test setting snake direction."""
        snake = Snake()
        snake.set_direction(Direction.UP)
        assert snake.next_direction == Direction.UP
    
    def test_prevent_180_degree_turn(self):
        """Test that 180-degree turns are prevented."""
        snake = Snake()
        # Snake starts moving RIGHT, so LEFT is a 180-degree turn and should be blocked
        snake.set_direction(Direction.LEFT)  # This should be blocked
        assert snake.next_direction == Direction.RIGHT  # Still moving RIGHT

        # Turn UP (valid 90-degree turn)
        snake.set_direction(Direction.UP)
        assert snake.next_direction == Direction.UP

        # Now try to turn DOWN (180 from UP) - should be blocked
        snake.set_direction(Direction.DOWN)
        assert snake.next_direction == Direction.UP  # Still UP
    
    def test_update_moves_snake(self):
        """Test that update moves the snake."""
        snake = Snake((5, 5))
        initial_head = snake.get_head()
        snake.update()
        new_head = snake.get_head()
        assert new_head[0] == initial_head[0] + 1  # Moving right
    
    def test_update_grows_on_food(self):
        """Test that snake grows when food is eaten."""
        snake = Snake()
        initial_length = len(snake.body)
        snake.grow_pending = True
        snake.update()
        assert len(snake.body) == initial_length + 1
    
    def test_check_self_collision_false(self):
        """Test no self collision when snake is short."""
        snake = Snake()
        assert not snake.check_self_collision()
    
    def test_check_self_collision_true(self):
        """Test self collision detection."""
        snake = Snake()
        # Manually create a self-collision scenario
        snake.body = [(5, 5), (5, 6), (5, 5)]
        assert snake.check_self_collision()
    
    def test_check_wall_collision_false(self):
        """Test no wall collision when inside bounds."""
        snake = Snake((10, 10))
        assert not snake.check_wall_collision()
    
    def test_check_wall_collision_true_left(self):
        """Test wall collision on left edge."""
        snake = Snake()
        snake.body = [(-1, 5)]
        assert snake.check_wall_collision()
    
    def test_check_wall_collision_true_right(self):
        """Test wall collision on right edge."""
        snake = Snake()
        snake.body = [(Config.GRID_COLS, 5)]
        assert snake.check_wall_collision()
    
    def test_check_wall_collision_true_top(self):
        """Test wall collision on top edge."""
        snake = Snake()
        snake.body = [(5, -1)]
        assert snake.check_wall_collision()
    
    def test_check_wall_collision_true_bottom(self):
        """Test wall collision on bottom edge."""
        snake = Snake()
        snake.body = [(5, Config.GRID_ROWS)]
        assert snake.check_wall_collision()


class TestFood:
    """Tests for the Food class."""
    
    def test_spawn_not_on_snake(self):
        """Test that food spawns away from snake."""
        food = Food()
        snake_body = [(5, 5), (6, 5), (7, 5)]
        food.spawn(snake_body)
        assert food.position not in snake_body
    
    def test_spawn_multiple_attempts(self):
        """Test food spawns correctly after multiple attempts."""
        food = Food()
        # Fill most of the grid with snake
        snake_body = [(x, y) for x in range(Config.GRID_COLS) for y in range(Config.GRID_ROWS) if (x, y) != (0, 0)]
        food.spawn(snake_body)
        assert food.position == (0, 0)


class TestGameState:
    """Tests for game state transitions."""
    
    def test_state_enum_values(self):
        """Test GameState enum has correct values."""
        assert GameState.PLAYING.value == "playing"
        assert GameState.GAME_OVER.value == "game_over"
        assert GameState.PAUSED.value == "paused"


class TestConfig:
    """Tests for configuration constants."""
    
    def test_window_dimensions(self):
        """Test window dimensions are reasonable."""
        assert Config.WINDOW_WIDTH > 0
        assert Config.WINDOW_HEIGHT > 0
    
    def test_grid_divides_window(self):
        """Test that grid size divides window dimensions evenly."""
        assert Config.WINDOW_WIDTH % Config.GRID_SIZE == 0
        assert Config.WINDOW_HEIGHT % Config.GRID_SIZE == 0
    
    def test_speed_limits(self):
        """Test speed limits are reasonable."""
        assert Config.INITIAL_SPEED > 0
        assert Config.MAX_SPEED > Config.INITIAL_SPEED


class TestDirection:
    """Tests for Direction enum."""
    
    def test_direction_vectors(self):
        """Test direction vectors are correct."""
        assert Direction.UP.value == (0, -1)
        assert Direction.DOWN.value == (0, 1)
        assert Direction.LEFT.value == (-1, 0)
        assert Direction.RIGHT.value == (1, 0)
