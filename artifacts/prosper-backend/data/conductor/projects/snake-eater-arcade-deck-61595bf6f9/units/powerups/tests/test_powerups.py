"""Unit tests for the powerups service."""

import unittest
from datetime import datetime, timedelta, timezone

from powerups import PowerUp, PowerUpService, PowerUpType


class FakeSnake:
    """Minimal snake stub for testing."""

    def __init__(self):
        self.speed = 1.0
        self.shield = False
        self.length = 1

    def grow(self):
        self.length += 1


class TestPowerUpModel(unittest.TestCase):
    def test_valid_powerup(self):
        p = PowerUp(position=(1, 2), type=PowerUpType.GROW)
        self.assertEqual(p.position, (1, 2))
        self.assertEqual(p.type, PowerUpType.GROW)
        self.assertTrue(p.active)
        self.assertIsNotNone(p.id)

    def test_invalid_position(self):
        with self.assertRaises(ValueError):
            PowerUp(position=(1, -1), type=PowerUpType.GROW)

    def test_invalid_type(self):
        with self.assertRaises(ValueError):
            PowerUp(position=(1, 2), type="grow")  # not enum

    def test_invalid_duration(self):
        with self.assertRaises(ValueError):
            PowerUp(position=(1, 2), type=PowerUpType.GROW, duration=0)


class TestPowerUpService(unittest.TestCase):
    def setUp(self):
        self.service = PowerUpService(grid_width=10, grid_height=10)

    def test_spawn_with_position(self):
        p = self.service.spawn_powerup(position=(3, 4), type=PowerUpType.SHIELD)
        self.assertEqual(p.position, (3, 4))
        self.assertEqual(p.type, PowerUpType.SHIELD)
        self.assertIn(p.id, self.service._powerups)

    def test_spawn_random(self):
        p = self.service.spawn_powerup()
        self.assertIn(p.id, self.service._powerups)
        self.assertTrue(0 <= p.position[0] < 10)
        self.assertTrue(0 <= p.position[1] < 10)

    def test_spawn_invalid_position(self):
        with self.assertRaises(ValueError):
            self.service.spawn_powerup(position=(10, 0))  # out of bounds

    def test_apply_grow(self):
        p = self.service.spawn_powerup(position=(1, 1), type=PowerUpType.GROW)
        snake = FakeSnake()
        self.service.apply_powerup(p.id, snake)
        self.assertEqual(snake.length, 2)
        self.assertFalse(p.active)

    def test_apply_slow(self):
        p = self.service.spawn_powerup(position=(1, 1), type=PowerUpType.SLOW)
        snake = FakeSnake()
        self.service.apply_powerup(p.id, snake)
        self.assertEqual(snake.speed, 0.5)

    def test_apply_shield(self):
        p = self.service.spawn_powerup(position=(1, 1), type=PowerUpType.SHIELD)
        snake = FakeSnake()
        self.service.apply_powerup(p.id, snake)
        self.assertTrue(snake.shield)

    def test_apply_inactive(self):
        p = self.service.spawn_powerup(position=(1, 1), type=PowerUpType.GROW)
        p.active = False
        snake = FakeSnake()
        with self.assertRaises(ValueError):
            self.service.apply_powerup(p.id, snake)

    def test_remove(self):
        p = self.service.spawn_powerup(position=(1, 1))
        self.service.remove_powerup(p.id)
        self.assertNotIn(p.id, self.service._powerups)

    def test_remove_missing(self):
        with self.assertRaises(KeyError):
            self.service.remove_powerup("nonexistent")

    def test_get_active(self):
        p1 = self.service.spawn_powerup(position=(1, 1))
        p2 = self.service.spawn_powerup(position=(2, 2))
        p2.active = False
        active = self.service.get_active_powerups()
        self.assertEqual(len(active), 1)
        self.assertEqual(active[0].id, p1.id)

    def test_update_expires(self):
        p = self.service.spawn_powerup(position=(1, 1), duration=0.1)
        # Simulate time passing
        p.created_at = datetime.now(timezone.utc) - timedelta(seconds=0.2)
        self.service.update(dt=0.0)
        self.assertNotIn(p.id, self.service._powerups)

    def test_update_invalid_dt(self):
        with self.assertRaises(ValueError):
            self.service.update(dt=-1)


if __name__ == "__main__":
    unittest.main()