from dataclasses import dataclass


@dataclass
class ShipDefense:
    shield: float
    shield_max: float
    shield_regen_rate: float  # per second
    armor: float  # damage reduction percentage (0-1)
    hull: float
    hull_max: float

    def apply_damage(
        self,
        raw_damage: float,
        shield_multiplier: float = 1.0,
        armor_multiplier: float = 1.0,
        hull_multiplier: float = 1.0,
    ) -> float:
        """Apply damage to shields, then armor, then hull. Returns actual damage dealt."""
        remaining_damage = raw_damage
        actual_damage = 0.0

        # Shields
        if self.shield > 0:
            shield_damage = remaining_damage * shield_multiplier
            if shield_damage >= self.shield:
                actual_damage += self.shield
                remaining_damage -= self.shield / shield_multiplier
                self.shield = 0
            else:
                self.shield -= shield_damage
                actual_damage += shield_damage
                remaining_damage = 0

        # Armor (reduces damage)
        if remaining_damage > 0:
            armor_reduction = self.armor * armor_multiplier
            reduced_damage = remaining_damage * (1.0 - armor_reduction)
            if reduced_damage < 0:
                reduced_damage = 0.0
            actual_damage += reduced_damage
            remaining_damage = 0.0

        # Hull
        if remaining_damage > 0:
            hull_damage = remaining_damage * hull_multiplier
            dealt = min(hull_damage, self.hull)
            self.hull -= dealt
            actual_damage += dealt

        return actual_damage

    def regen_shield(self, dt: float):
        """Regenerate shields up to max at shield_regen_rate per second."""
        if self.shield < self.shield_max:
            self.shield = min(self.shield_max, self.shield + self.shield_regen_rate * dt)

    def is_destroyed(self) -> bool:
        return self.hull <= 0
