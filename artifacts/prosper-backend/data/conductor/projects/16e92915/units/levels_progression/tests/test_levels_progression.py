import pytest

from levels_progression import (
    Level,
    LevelConfig,
    Obstacle,
    attempt_progression,
    check_level_unlocked,
    create_level,
    create_level_config,
    get_level,
    get_next_level_id,
    unlock_level,
)


@pytest.fixture
def sample_config():
    level1 = create_level("l1", "Level 1", 1, required_score=10)
    level2 = create_level("l2", "Level 2", 2, required_score=20)
    level3 = create_level("l3", "Level 3", 3, required_score=30)
    config = create_level_config([level1, level2, level3], start_level_id="l1")
    # Unlock the first level
    unlock_level(config, "l1")
    return config


def test_get_level(sample_config):
    level = get_level(sample_config, "l2")
    assert level is not None
    assert level.id == "l2"


def test_get_next_level_id(sample_config):
    assert get_next_level_id(sample_config, "l1") == "l2"
    assert get_next_level_id(sample_config, "l3") is None


def test_check_level_unlocked(sample_config):
    assert check_level_unlocked(sample_config, "l1") is True
    assert check_level_unlocked(sample_config, "l2") is False


def test_unlock_level(sample_config):
    assert unlock_level(sample_config, "l2") is True
    assert check_level_unlocked(sample_config, "l2") is True


def test_attempt_progression_success(sample_config):
    result = attempt_progression(sample_config, "l1", 15)
    assert result.success is True
    assert result.next_level is not None
    assert result.next_level.id == "l2"
    assert check_level_unlocked(sample_config, "l2") is True


def test_attempt_progression_failure_low_score(sample_config):
    result = attempt_progression(sample_config, "l1", 5)
    assert result.success is False
    assert result.next_level is None


def test_attempt_progression_locked_level(sample_config):
    result = attempt_progression(sample_config, "l2", 25)
    assert result.success is False
    assert "locked" in result.message.lower()


def test_attempt_progression_last_level(sample_config):
    unlock_level(sample_config, "l2")
    unlock_level(sample_config, "l3")
    result = attempt_progression(sample_config, "l3", 35)
    assert result.success is True
    assert result.next_level is None