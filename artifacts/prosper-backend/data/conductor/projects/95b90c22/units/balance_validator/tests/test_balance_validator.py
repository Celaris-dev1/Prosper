import unittest
from balance_validator.services import BalanceValidator
from balance_validator.models import PlayerShip, Enemy, CombatOutcome

class TestBalanceValidator(unittest.TestCase):

    def test_simulate_combat_player_win(self):
        player = PlayerShip(hp=100, damage=10, speed=5)
        enemy = Enemy(hp=50, damage=5, speed=3)
        validator = BalanceValidator(player, enemy)
        outcome = validator.simulate_combat()
        self.assertTrue(outcome.player_win)

    def test_simulate_combat_enemy_win(self):
        player = PlayerShip(hp=50, damage=5, speed=3)
        enemy = Enemy(hp=100, damage=10, speed=5)
        validator = BalanceValidator(player, enemy)
        outcome = validator.simulate_combat()
        self.assertFalse(outcome.player_win)

    def test_detect_dominant_strategy(self):
        player = PlayerShip(hp=100, damage=10, speed=5)
        enemy = Enemy(hp=50, damage=5, speed=3)
        validator = BalanceValidator(player, enemy)
        strategy = validator.detect_dominant_strategy()
        self.assertGreater(strategy["player_win_rate"], 0.5)
        self.assertGreater(strategy["avg_ttk"], 0)

if __name__ == '__main__':
    unittest.main()