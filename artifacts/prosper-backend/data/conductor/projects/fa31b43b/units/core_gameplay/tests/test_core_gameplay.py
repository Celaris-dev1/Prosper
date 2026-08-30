import pytest

from core_gameplay.models import Direction, Point, PowerUp, PowerUpType
from core_gameplay.services import GameEngine, LeaderboardService


def test_initial_state():
    engine = GameEngine(width=10, height=10)
    state = engine.get_state()
    assert state["game_over"] is False
    assert state["score"] == 0
    assert len(state["snake"]) == 3
    assert state["direction"] == "RIGHT"


def test_move_right():
    engine = GameEngine(width=10, height=10)
    initial_head = engine.state.snake.head
    engine.tick()
    new_head = engine.state.snake.head
    assert new_head == Point(initial_head.x + 1, initial_head.y)


def test_wall_collision():
    engine = GameEngine(width=5, height=5)
    engine.state.snake.body = [Point(4, 2), Point(3, 2), Point(2, 2)]
    engine.state.snake.direction = Direction.RIGHT
    engine.tick()
    assert engine.state.game_over is True


def test_self_collision():
    engine = GameEngine(width=10, height=10)
    engine.state.snake.body = [Point(2, 2), Point(2, 3), Point(3, 3), Point(3, 2)]
    engine.state.snake.direction = Direction.UP
    engine.tick()
    assert engine.state.game_over is True


def test_food_eaten():
    engine = GameEngine(width=10, height=10)
    head = engine.state.snake.head
    food_pos = Point(head.x + 1, head.y)
    engine.state.food = [food_pos]
    engine.tick()
    assert engine.state.score == 10
    assert len(engine.state.snake.body) == 4


def test_power_up_shield():
    engine = GameEngine(width=10, height=10)
    head = engine.state.snake.head
    power_pos = Point(head.x + 1, head.y)
    engine.state.power_ups = [
        PowerUp(position=power_pos, type=PowerUpType.SHIELD, duration=5)
    ]
    engine.tick()
    assert engine.state.snake.shield_active is True
    assert engine.state.score == 5


def test_level_speed_increases():
    engine1 = GameEngine(width=10, height=10, initial_level=1)
    engine2 = GameEngine(width=10, height=10, initial_level=2)
    assert engine1.state.config.speed < engine2.state.config.speed


def test_leaderboard(tmp_path):
    storage = tmp_path / "leaderboard.json"
    lb = LeaderboardService(storage_path=str(storage))
    lb.add_score("Alice", 100)
    lb.add_score("Bob", 200)
    scores = lb.get_top_scores()
    assert scores[0]["name"] == "Bob"
    assert scores[1]["name"] == "Alice"