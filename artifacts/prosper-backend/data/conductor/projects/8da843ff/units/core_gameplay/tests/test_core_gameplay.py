import pytest
from core_gameplay import GameEngine, Direction, GameStatus

def test_start_initializes_state():
    engine = GameEngine(width=5, height=5, time_limit=10)
    state = engine.start(player_start=(0, 0))
    assert state.width == 5
    assert state.height == 5
    assert state.player.x == 0 and state.player.y == 0
    assert state.status == GameStatus.PLAYING
    assert state.score == 0
    assert state.time_remaining == 10
    assert len(state.collectibles) == 2
    assert len(state.obstacles) == 1

def test_start_invalid_player_start():
    engine = GameEngine(width=5, height=5)
    with pytest.raises(ValueError):
        engine.start(player_start=(5, 5))

def test_start_overlapping_positions():
    engine = GameEngine(width=5, height=5)
    with pytest.raises(ValueError):
        engine.start(collectibles=[(1, 1)], obstacles=[(1, 1)], player_start=(0, 0))

def test_handle_input_moves_player():
    engine = GameEngine(width=5, height=5)
    engine.start(player_start=(2, 2))
    engine.handle_input(Direction.UP)
    assert engine.state.player.y == 1
    assert engine.state.moves == 1

def test_handle_input_out_of_bounds_ignored():
    engine = GameEngine(width=5, height=5)
    engine.start(player_start=(0, 0))
    engine.handle_input(Direction.LEFT)
    assert engine.state.player.x == 0
    assert engine.state.moves == 0

def test_handle_input_obstacle_causes_loss():
    engine = GameEngine(width=5, height=5)
    engine.start(collectibles=[(4, 4)], obstacles=[(1, 0)], player_start=(0, 0))
    engine.handle_input(Direction.RIGHT)
    assert engine.state.status == GameStatus.LOST

def test_handle_input_collects_and_scores():
    engine = GameEngine(width=5, height=5)
    engine.start(collectibles=[(1, 0)], obstacles=[], player_start=(0, 0))
    engine.handle_input(Direction.RIGHT)
    assert engine.state.score == 10
    assert engine.state.collectibles[0].collected is True

def test_win_condition():
    engine = GameEngine(width=5, height=5)
    engine.start(collectibles=[(1, 0)], obstacles=[], player_start=(0, 0))
    engine.handle_input(Direction.RIGHT)
    assert engine.state.status == GameStatus.WON

def test_update_decrements_time():
    engine = GameEngine(width=5, height=5, time_limit=10)
    engine.start()
    engine.update(1.0)
    assert engine.state.time_remaining == 9.0

def test_update_timeout_loses():
    engine = GameEngine(width=5, height=5, time_limit=1)
    engine.start()
    engine.update(2.0)
    assert engine.state.status == GameStatus.LOST

def test_input_after_game_over_ignored():
    engine = GameEngine(width=5, height=5)
    engine.start(collectibles=[(1, 0)], obstacles=[], player_start=(0, 0))
    engine.handle_input(Direction.RIGHT)  # win
    engine.handle_input(Direction.LEFT)
    assert engine.state.player.x == 1  # unchanged