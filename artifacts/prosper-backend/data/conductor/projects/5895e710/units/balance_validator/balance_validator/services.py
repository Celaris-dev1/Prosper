import random
from .models import CombatSimulationResult, TTKOutlierReport

class BalanceValidatorService:
    def __init__(self, player_damage_range, enemy_health, iterations=10000):
        self.player_damage_range = player_damage_range
        self.enemy_health = enemy_health
        self.iterations = iterations

    def run_monte_carlo_simulation(self):
        damages = [random.randint(*self.player_damage_range) for _ in range(self.iterations)]
        average_damage = sum(damages) / self.iterations
        std_dev = (sum((x - average_damage) ** 2 for x in damages) / self.iterations) ** 0.5
        return CombatSimulationResult(self.iterations, average_damage, std_dev)

    def detect_ttk_outliers(self, expected_ttk, actual_ttks):
        reports = []
        for enemy_type, actual_ttk in actual_ttks.items():
            deviation = (actual_ttk - expected_ttk) / expected_ttk if expected_ttk != 0 else float('inf')
            reports.append(TTKOutlierReport(enemy_type, expected_ttk, actual_ttk, deviation))
        return [report for report in reports if abs(report.deviation) > 0.2]  # 20% deviation threshold