import random
from .models import EnemyWave, PlayerShipStats

class MonteCarloSimulator:
    def __init__(self, iterations=1000):
        self.iterations = iterations

    def simulate_combat(self, player_stats, enemy_wave):
        # Simplified simulation for demonstration
        player_wins = 0
        for _ in range(self.iterations):
            if random.random() < (player_stats.fire_rate / (player_stats.fire_rate + enemy_wave.fire_rate)):
                player_wins += 1
        return player_wins / self.iterations

class BalanceValidator:
    def __init__(self, simulator=MonteCarloSimulator()):
        self.simulator = simulator

    def check_balance(self, player_stats, enemy_wave):
        win_rate = self.simulator.simulate_combat(player_stats, enemy_wave)
        if win_rate < 0.4 or win_rate > 0.6:
            return False, win_rate
        return True, win_rate