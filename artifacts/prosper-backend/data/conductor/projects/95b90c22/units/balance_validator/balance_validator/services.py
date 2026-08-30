import random
from .models import Enemy, PlayerShip, CombatOutcome

class BalanceValidator:
    def __init__(self, player_ship: PlayerShip, enemy: Enemy):
        self.player_ship = player_ship
        self.enemy = enemy

    def simulate_combat(self) -> CombatOutcome:
        # Simplified simulation for demonstration
        player_damage_dealt = self.player_ship.damage
        enemy_damage_dealt = self.enemy.damage
        
        player_time_to_kill = self.enemy.hp / player_damage_dealt if player_damage_dealt > 0 else float('inf')
        enemy_time_to_kill = self.player_ship.hp / enemy_damage_dealt if enemy_damage_dealt > 0 else float('inf')
        
        player_win = player_time_to_kill < enemy_time_to_kill
        time_to_kill = min(player_time_to_kill, enemy_time_to_kill)
        
        return CombatOutcome(player_win, time_to_kill)

    def detect_dominant_strategy(self, simulations: int = 1000) -> dict:
        outcomes = [self.simulate_combat() for _ in range(simulations)]
        player_win_rate = sum(1 for outcome in outcomes if outcome.player_win) / simulations
        avg_ttk = sum(outcome.time_to_kill for outcome in outcomes) / simulations
        
        return {"player_win_rate": player_win_rate, "avg_ttk": avg_ttk}