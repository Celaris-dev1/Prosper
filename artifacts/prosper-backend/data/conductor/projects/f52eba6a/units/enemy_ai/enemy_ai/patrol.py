"""
Patrol behavior for enemy AI.
"""

class Patrol:
    """Handles enemy patrolling logic."""
    
    def __init__(self, waypoints=None, speed=1.0):
        self.waypoints = waypoints if waypoints is not None else []
        self.current_index = 0
        self.speed = speed
        self.direction = 1  # 1 forward, -1 reverse
    
    def update(self, dt, position):
        """Move toward current waypoint."""
        if not self.waypoints:
            return position
        
        target = self.waypoints[self.current_index]
        # Simple linear movement
        dx = target[0] - position[0]
        dy = target[1] - position[1]
        dist = (dx**2 + dy**2) ** 0.5
        if dist < 0.1:
            self._advance()
            return position
        
        step = self.speed * dt
        if step >= dist:
            return target
        else:
            ratio = step / dist
            return (position[0] + dx * ratio, position[1] + dy * ratio)
    
    def _advance(self):
        """Move to next waypoint."""
        if not self.waypoints:
            return
        self.current_index += self.direction
        if self.current_index >= len(self.waypoints):
            self.current_index = len(self.waypoints) - 2
            self.direction = -1
        elif self.current_index < 0:
            self.current_index = 1
            self.direction = 1