import unittest
from datetime import datetime, timedelta

from powerups.models import PowerUp, PowerUpType, ActiveEffect
from powerups.api import register_powerup, apply_powerup, list_active_effects, get_powerup
from powerups.services import is_effect_active, get_player_effectiveness


class TestPowerUps(unittest.TestCase):
    def setUp(self):
        # Clear global state for isolation
        from powerups import api
        api._powerups.clear()
        api._active_effects.clear()

    def test_register_and_get_powerup(self):
        p = register_powerup("Speed Boost", PowerUpType.SPEED, 1.5, 30)
        self.assertEqual(p.id, 1)
        self.assertEqual(get_powerup(p.id), p)

    def test_apply_powerup_creates_active_effect(self):
        p = register_powerup("Shield", PowerUpType.SHIELD, 1.0, 60)
        effect = apply_powerup(p.id, player_id=42)
        self.assertIsNotNone(effect)
        self.assertTrue(effect.active)
        self.assertGreater(effect.end_time, datetime.now())

    def test_list_active_effects_filter(self):
        p1 = register_powerup("Speed", PowerUpType.SPEED, 1.2, 10)
        p2 = register_powerup("Shield", PowerUpType.SHIELD, 1.0, 20)
        apply_powerup(p1.id, player_id=1)
        apply_powerup(p2.id, player_id=2)
        self.assertEqual(len(list_active_effects(player_id=1)), 1)
        self.assertEqual(len(list_active_effects(player_id=2)), 1)
        self.assertEqual(len(list_active_effects()), 2)

    def test_effect_expiry(self):
        p = register_powerup("Speed", PowerUpType.SPEED, 1.2, 1)
        effect = apply_powerup(p.id, player_id=1)
        # Simulate expiry by setting end_time in the past
        effect.end_time = datetime.now() - timedelta(seconds=1)
        self.assertFalse(is_effect_active(effect))

    def test_player_effectiveness(self):
        p1 = register_powerup("Speed", PowerUpType.SPEED, 1.5, 30)
        p2 = register_powerup("Shield", PowerUpType.SHIELD, 1.0, 30)
        apply_powerup(p1.id, player_id=7)
        apply_powerup(p2.id, player_id=7)
        summary = get_player_effectiveness(7)
        self.assertAlmostEqual(summary["speed_multiplier"], 1.5)
        self.assertTrue(summary["has_shield"])
        self.assertFalse(summary["has_invincibility"])
        self.assertFalse(summary["double_points"])
        self.assertEqual(summary["active_effect_count"], 2)


if __name__ == "__main__":
    unittest.main()