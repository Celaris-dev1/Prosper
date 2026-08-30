import unittest
from balance_validator.services import BalanceValidatorService

class TestBalanceValidator(unittest.TestCase):

    def test_monte_carlo_simulation(self):
        service = BalanceValidatorService(num_simulations=10)
        results = service.run_monte_carlo_simulation()
        self.assertEqual(len(results), 10)

    def test_ttk_outlier_detection(self):
        service = BalanceValidatorService()
        simulation_results = [  # Example results
            BalanceValidatorService.CombatSimulationResult(50, 40, "win"),
            BalanceValidatorService.CombatSimulationResult(30, 60, "loss"),
            # ... more results ...
        ]
        detection = service.detect_ttk_outliers(simulation_results)
        self.assertIsNotNone(detection.average_ttk)
        self.assertIsInstance(detection.outliers, list)

if __name__ == '__main__':
    unittest.main()