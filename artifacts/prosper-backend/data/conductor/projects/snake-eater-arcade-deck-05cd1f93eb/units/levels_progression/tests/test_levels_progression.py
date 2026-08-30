import pytest
from levels_progression import LevelProgressionService, LevelConfig, PowerUpType, Obstacle

def test_level_progression_service_initialization():
    service = LevelProgressionService(max_level=5)
    assert service.max_level == 5
    assert len(service._levels) == 5

def test_get_level_valid():
    service = LevelProgressionService()
    level = service.get_level(1)
    assert level.level_number == 1
    assert level.speed == 5.0
    assert level.maze_obstacles == []
    assert level.power_ups == []

def test_get_level_invalid():
    service = LevelProgressionService()
    with pytest.raises(ValueError):
        service.get_level(0)
    with pytest.raises(ValueError):
        service.get_level(11)

def test_next_level():
    service = LevelProgressionService(max_level=3)
    next_level = service.next_level(1)
    assert next_level.level_number == 2
    assert next_level.speed == 6.5
    assert next_level.power_ups == [PowerUpType.SHIELD]
    assert service.next_level(3) is None

def test_can_advance():
    service = LevelProgressionService()
    assert service.can_advance(1, 1000) is True
    assert service.can_advance(1, 999) is False

def test_advance():
    service = LevelProgressionService()
    next_level = service.advance(1, 1500)
    assert next_level.level_number == 2
    assert service.advance(1, 500) is None

def test_obstacles_appear_from_level_3():
    service = LevelProgressionService()
    level3 = service.get_level(3)
    assert len(level3.maze_obstacles) == 2  # i=1,2
    level2 = service.get_level(2)
    assert level2.maze_obstacles == []

def test_power_ups_appear_at_expected_levels():
    service = LevelProgressionService()
    level1 = service.get_level(1)
    assert level1.power_ups == []
    level2 = service.get_level(2)
    assert PowerUpType.SHIELD in level2.power_ups
    level4 = service.get_level(4)
    assert PowerUpType.GROW in level4.power_ups
    level6 = service.get_level(6)
    assert PowerUpType.SLOW in level6.power_ups