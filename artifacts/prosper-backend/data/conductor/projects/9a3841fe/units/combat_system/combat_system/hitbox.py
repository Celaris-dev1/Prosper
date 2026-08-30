"""Hitbox module for combat system."""

from dataclasses import dataclass
from typing import Tuple, List

@dataclass
class Hitbox:
    """Represents a hitbox for combat entities."""
    entity_id: str
    shape: str  # 'rectangle', 'circle', etc.
    coordinates: Tuple[float, float]
    dimensions: Tuple[float, float]  # width, height for rectangle; radius for circle
    active: bool = True
    damage_multiplier: float = 1.0

    def contains(self, point: Tuple[float, float]) -> bool:
        """Check if a point is within the hitbox."""
        if not self.active:
            return False

        px, py = point
        cx, cy = self.coordinates

        if self.shape == 'rectangle':
            w, h = self.dimensions
            return (cx - w/2 <= px <= cx + w/2 and
                    cy - h/2 <= py <= cy + h/2)
        elif self.shape == 'circle':
            r = self.dimensions[0]
            return (px - cx)**2 + (py - cy)**2 <= r**2
        return False

    def overlaps(self, other: 'Hitbox') -> bool:
        """Check if this hitbox overlaps with another."""
        if not self.active or not other.active:
            return False
        # Simplified overlap check (would use proper collision detection in production)
        return (self.contains(other.coordinates) or
                other.contains(self.coordinates))