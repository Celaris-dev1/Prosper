"""
Attack pattern definitions for enemy AI.
"""

class AttackPatterns:
    """Collection of attack behaviors."""
    
    def __init__(self):
        self.patterns = {
            "melee": self._melee_attack,
            "ranged": self._ranged_attack,
            "charge": self._charge_attack,
        }
        self.current_pattern = "melee"
    
    def set_pattern(self, name):
        """Switch to a named pattern."""
        if name in self.patterns:
            self.current_pattern = name
    
    def execute(self, enemy, target, dt):
        """Execute current attack pattern."""
        return self.patterns[self.current_pattern](enemy, target, dt)
    
    def _melee_attack(self, enemy, target, dt):
        """Close-range melee attack."""
        # Placeholder: return damage or action
        return {"type": "melee", "damage": 10}
    
    def _ranged_attack(self, enemy, target, dt):
        """Ranged projectile attack."""
        return {"type": "ranged", "projectile": "fireball", "damage": 5}
    
    def _charge_attack(self, enemy, target, dt):
        """Charge toward target."""
        return {"type": "charge", "speed_multiplier": 2.0}