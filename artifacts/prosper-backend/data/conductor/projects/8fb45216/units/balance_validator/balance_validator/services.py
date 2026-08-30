import random
from balance_validator.models import CombatSimulationResult, TTKOutlierDetection

class BalanceValidatorService:
    def __init__(self, num_simulations: int = 1000):
        self.num_simulations = num_simulations

    def run_monte_carlo_simulation(self) -> List[CombatSimulationResult]:
        """Runs multiple combat simulations to gather data."""
        results = []
        for _ in range(self.num_simulations):
            # Simplified simulation for demonstration
            player_damage = random.uniform(0, 100)
            enemy_damage = random.uniform(0, 100)
            outcome = "win" if player_damage > enemy_damage else "loss"
            results.append(CombatSimulationResult(player_damage, enemy_damage, outcome))
        return results

    def detect_ttk_outliers(self, simulation_results: List[CombatSimulationResult]) -> TTKOutlierDetection:
        """Detects Time To Kill (TTK) outliers from simulation results."""
        ttks = [result.player_damage / result.enemy_damage for result in simulation_results if result.enemy_damage != 0]
        average_ttk = sum(ttks) / len(ttks) if ttks else 0
        # Simplified outlier detection for demonstration
        outliers = [ttk for ttk in ttks if abs(ttk - average_ttk) > average_ttk * 0.5]
        return TTKOutlierDetection(average_ttk, outliers)