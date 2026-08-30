from balance_validator.services import BalanceValidator
from balance_validator.models import PlayerShipStats, EnemyWave
import unittest

class TestBalanceValidator(unittest.TestCase):

    def test_balanced_encounter(self):
        validator = BalanceValidator()
        player = PlayerShipStats(fire_rate=10, shield_strength=5, movement_speed=5)
        enemy = EnemyWave(size=10, speed=2, fire_rate=8)
        is_balanced, win_rate = validator.check_balance(player, enemy)
        self.assertTrue(is_balanced)
        self.assertBetween(win_rate, 0.4, 0.6)

    def test_unbalanced_encounter(self):
        validator = BalanceValidator()
        player = PlayerShipStats(fire_rate=20, shield_strength=10, movement_speed=10)
        enemy = EnemyWave(size=5, speed=1, fire_rate=2)
        is_balanced, win_rate = validator.check_balance(player, enemy)
        self.assertFalse(is_balanced)
        self.assertGreater(win_rate, 0.6)

if __name__ == '__main__':
    unittest.main()