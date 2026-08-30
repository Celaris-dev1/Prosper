"""
Aggro detection and management for enemy AI.
"""

class Aggro:
    """Tracks player detection and aggro state."""
    
    def __init__(self, detection_range=10.0, aggro_range=5.0):
        self.detection_range = detection_range
        self.aggro_range = aggro_range
        self.target = None
        self.aggro_level = 0.0
    
    def update(self, player_pos, enemy_pos):
        """Update aggro based on distance."""
        if player_pos is None:
            self.target = None
            self.aggro_level = 0.0
            return
        
        dx = player_pos[0] - enemy_pos[0]
        dy = player_pos[1] - enemy_pos[1]
        dist = (dx**2 + dy**2) ** 0.5
        
        if dist <= self.aggro_range:
            self.target = player_pos
            self.aggro_level = 1.0
        elif dist <= self.detection_range:
            self.target = player_pos
            self.aggro_level = max(0.0, 1.0 - (dist - self.aggro_range) / (self.detection_range - self.aggro_range))
        else:
            self.target = None
            self.aggro_level = 0.0
    
    def is_aggroed(self):
        """Return True if enemy is actively aggroed."""
        return self.aggro_level > 0.5 and self.target is not None