"""
Difficulty scaling for enemy AI.
"""

class Difficulty:
    """Manages difficulty-based stat modifications."""
    
    def __init__(self, level=1):
        self.level = level
        self.health_multiplier = 1.0 + (level - 1) * 0.1
        self.damage_multiplier = 1.0 + (level - 1) * 0.05
        self.speed_multiplier = 1.0 + (level - 1) * 0.02
    
    def apply_to(self, enemy):
        """Apply difficulty multipliers to enemy stats."""
        enemy.max_health *= self.health_multiplier
        enemy.health = enemy.max_health
        enemy.damage *= self.damage_multiplier
        enemy.speed *= self.speed_multiplier
    
    def increase_level(self):
        """Raise difficulty level."""
        self.level += 1
        self.health_multiplier = 1.0 + (self.level - 1) * 0.1
        self.damage_multiplier = 1.0 + (self.level - 1) * 0.05
        self.speed_multiplier = 1.0 + (self.level - 1) * 0.02