import pytest
from unittest.mock import patch
from core_gameplay import GameEngine, GameConfig, Direction, Point, PowerUpType, GameStatus


def test_initial_state():
    config = GameConfig(width=10, height=10)
    engine = GameEngine(config)
    state = engine.state
    assert state.status == GameStatus.PLAYING
    assert len(state.snake) == 1
    assert state.snake[0] == Point(5, 5)
    assert state.direction == Direction.RIGHT
    assert state.food is not None
    assert state.score == 0
    assert state.level == 1


def test_movement():
    config = GameConfig(width=10, height=10)
    engine = GameEngine(config)
    # Force food away from path
    with patch('core_gameplay.services.random.randint', side_effect=[0, 0, 9, 9]):
        engine._place_food()
    initial_head = engine.state.snake[0]
    engine.step()
    assert engine.state.snake[0] == Point(initial_head.x + 1, initial_head.y)


def test_eat_food_increases_score_and_length():
    config = GameConfig(width=10, height=10)
    engine = GameEngine(config)
    # Place food directly in front of snake
    head = engine.state.snake[0]
    food_pos = Point(head.x + 1, head.y)
    engine.state.food = food_pos
    initial_len = len(engine.state.snake)
    engine.step()
    assert engine.state.score == 10
    assert len(engine.state.snake) == initial_len + 1  # growth_pending applied


def test_wall_collision_loses():
    config = GameConfig(width=10, height=10)
    engine = GameEngine(config)
    # Move snake to right edge
    engine.state.snake = [Point(9, 5)]
    engine.state.direction = Direction.RIGHT
    engine.step()
    assert engine.state.status == GameStatus.LOST


def test_self_collision_loses():
    config = GameConfig(width=10, height=10)
    engine = GameEngine(config)
    # Create a snake that will collide with itself
    engine.state.snake = [Point(5, 5), Point(4, 5), Point(4, 4), Point(5, 4)]
    engine.state.direction = Direction.LEFT  # will move into (4,5) which is body
    engine.step()
    assert engine.state.status == GameStatus.LOST


def test_obstacle_collision_loses():
    config = GameConfig(width=10, height=10, obstacles=[Point(6, 5)])
    engine = GameEngine(config)
    engine.state.snake = [Point(5, 5)]
    engine.state.direction = Direction.RIGHT
    engine.step()
    assert engine.state.status == GameStatus.LOST


def test_shield_powerup_prevents_death():
    config = GameConfig(width=10, height=10)
    engine = GameEngine(config)
    # Place shield powerup in front
    head = engine.state.snake[0]
    shield_pos = Point(head.x + 1, head.y)
    engine.state.powerups = [PowerUp(shield_pos, PowerUpType.SHIELD)]
    engine.step()
    assert engine.state.shield_active is True
    # Now force a self collision
    engine.state.snake = [Point(5, 5), Point(4, 5), Point(4, 4), Point(5, 4)]
    engine.state.direction = Direction.LEFT
    engine.state.shield_active = True
    engine.step()
    assert engine.state.status == GameStatus.PLAYING
    assert engine.state.shield_active is False


def test_slow_growth_powerup_affects_growth():
    config = GameConfig(width=10, height=10)
    engine = GameEngine(config)
    # Place slow growth powerup in front
    head = engine.state.snake[0]
    slow_pos = Point(head.x + 1, head.y)
    engine.state.powerups = [PowerUp(slow_pos, PowerUpType.SLOW_GROWTH)]
    engine.state.slow_growth_active = True
    engine.state.growth_pending = 1
    engine.step()
    # With slow growth and steps=0 (even), growth should be consumed
    assert engine.state.growth_pending == 0
    assert len(engine.state.snake) == 1  # no growth this step


def test_win_condition():
    config = GameConfig(width=10, height=10, win_score=10)
    engine = GameEngine(config)
    # Place food in front
    head = engine.state.snake[0]
    engine.state.food = Point(head.x + 1, head.y)
    engine.step()
    assert engine.state.status == GameStatus.WON
    assert engine.state.score == 10