import unittest
from levels_progression.models import LevelConfig, ProgressionState
from levels_progression.services import LevelProgressionService

class TestLevelProgressionService(unittest.TestCase):
    def setUp(self):
        self.service = LevelProgressionService()

    def test_default_levels_exist(self):
        self.assertEqual(len(self.service._levels), 10)

    def test_get_level_config_valid(self):
        config = self.service.get_level_config(1)
        self.assertEqual(config.level, 1)
        self.assertGreater(config.speed, 0)

    def test_get_level_config_invalid_low(self):
        with self.assertRaises(ValueError):
            self.service.get_level_config(0)

    def test_get_level_config_beyond_defined(self):
        config = self.service.get_level_config(11)
        self.assertEqual(config.level, 11)
        # Should use last level's base speed and increment
        self.assertEqual(config.base_speed, self.service._levels[-1].base_speed)

    def test_speed_increases_with_level(self):
        speed1 = self.service.get_speed_for_level(1)
        speed2 = self.service.get_speed_for_level(2)
        self.assertGreater(speed2, speed1)

    def test_should_advance_level(self):
        state = ProgressionState(current_level=1, score=100)
        self.assertTrue(self.service.should_advance_level(state))
        state.score = 99
        self.assertFalse(self.service.should_advance_level(state))

    def test_advance_level(self):
        state = ProgressionState(current_level=1, score=100)
        new_state = self.service.advance_level(state)
        self.assertEqual(new_state.current_level, 2)
        self.assertEqual(state.current_level, 2)  # in-place modification

    def test_validate_level_config(self):
        config = self.service.get_level_config(1)
        self.assertTrue(self.service.validate_level_config(config))
        # Invalid config
        bad_config = LevelConfig(level=0, base_speed=5, speed_increment=0.5, obstacle_map=[[0]], power_up_spawn_rate=0.1, power_up_types=["slow"])
        self.assertFalse(self.service.validate_level_config(bad_config))

if __name__ == '__main__':
    unittest.main()