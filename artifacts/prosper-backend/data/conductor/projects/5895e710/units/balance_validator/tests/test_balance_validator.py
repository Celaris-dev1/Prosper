import unittest
from balance_validator.services import BalanceValidatorService
from balance_validator.models import CombatSimulationResult, TTKOutlierReport

class TestBalanceValidator(unittest.TestCase):

    def test_monte_carlo_simulation(self):
        service = BalanceValidatorService((10, 20), 100)
        result = service.run_monte_carlo_simulation()
        self.assertGreater(result.iterations, 0)
        self.assertGreater(result.average_damage, 0)
        self.assertGreater(result.std_dev, 0)

    def test_ttk_outlier_detection(self):
        service = BalanceValidatorService((10, 20), 100)
        expected_ttk = 10
        actual_ttks = {"easy": 9, "medium": 11, "hard": 20}
        outliers = service.detect_ttk_outliers(expected_ttk, actual_ttks)
        self.assertIn("hard", [o.enemy_type for o in outliers])
        self.assertNotIn("easy", [o.enemy_type for o in outliers])  # Assuming 9 is within 20% of 10

if __name__ == '__main__':
    unittest.main()