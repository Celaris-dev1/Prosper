class EnemyWave:
    def __init__(self, size, difficulty_multiplier):
        self.size = size
        self.difficulty_multiplier = difficulty_multiplier

    def calculate_effective_size(self):
        return self.size * self.difficulty_multiplier

class CombatSimulationResult:
    def __init__(self, player_damage, enemy_damage, is_player_victory):
        self.player_damage = player_damage
        self.enemy_damage = enemy_damage
        self.is_player_victory = is_player_victory