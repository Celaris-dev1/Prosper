import random
import math
from typing import List, Tuple, Dict
from .models import ShipConfig, WeaponConfig, SimulationConfig, SimulationResult

class CombatSimulator:
    """
    Server-authoritative Monte Carlo combat simulator.
    Simulates a duel between two ships with discrete time steps.
    """

    def __init__(self, config: SimulationConfig):
        self.config = config
        self.rng = random.Random(config.seed)

    def _roll_hit(self, weapon: WeaponConfig, target_ship: ShipConfig, distance: float) -> bool:
        """Determine if a shot hits based on weapon accuracy, distance, and target agility."""
        # Base accuracy modified by distance (falloff beyond weapon range)
        if distance > weapon.range:
            return False
        # Simple model: accuracy decreases with distance, increased by target agility dodge
        distance_factor = max(0.0, 1.0 - (distance / weapon.range) * 0.5)
        hit_chance = weapon.accuracy * distance_factor * (1.0 - target_ship.agility)
        return self.rng.random() < hit_chance

    def _apply_damage(self, weapon: WeaponConfig, target_ship: ShipConfig, is_critical: bool) -> float:
        """Compute damage after armor reduction and critical multiplier."""
        raw_damage = weapon.damage
        if is_critical:
            raw_damage *= weapon.critical_multiplier
        # Armor reduces damage by a flat amount (min 0)
        reduced = max(0.0, raw_damage - target_ship.armor)
        return reduced

    def _simulate_duel(self) -> SimulationResult:
        ship_a = self.config.ship_a
        ship_b = self.config.ship_b
        # Initialize health pools
        shield_a = ship_a.shield
        hull_a = ship_a.hull
        shield_b = ship_b.shield
        hull_b = ship_b.hull

        # Track stats
        damage_dealt_a = 0.0
        damage_dealt_b = 0.0
        damage_taken_a = 0.0
        damage_taken_b = 0.0
        crit_a = 0
        crit_b = 0

        # Assume ships start at a distance and close in; simple constant distance for now
        distance = 1000.0  # meters

        # Cooldown tracking for each weapon
        cooldown_a: Dict[str, float] = {w.id: 0.0 for w in ship_a.weapons}
        cooldown_b: Dict[str, float] = {w.id: 0.0 for w in ship_b.weapons}

        t = 0.0
        while t < self.config.max_time:
            # Ship A fires
            for weapon in ship_a.weapons:
                if cooldown_a[weapon.id] <= 0:
                    # Fire
                    cooldown_a[weapon.id] = 1.0 / weapon.fire_rate
                    if self._roll_hit(weapon, ship_b, distance):
                        is_crit = self.rng.random() < weapon.critical_chance
                        if is_crit:
                            crit_a += 1
                        dmg = self._apply_damage(weapon, ship_b, is_crit)
                        # Apply to shield first, then hull
                        if shield_b > 0:
                            shield_damage = min(dmg, shield_b)
                            shield_b -= shield_damage
                            damage_dealt_a += shield_damage
                            damage_taken_b += shield_damage
                            remaining = dmg - shield_damage
                            if remaining > 0:
                                hull_b -= remaining
                                damage_dealt_a += remaining
                                damage_taken_b += remaining
                        else:
                            hull_b -= dmg
                            damage_dealt_a += dmg
                            damage_taken_b += dmg
                else:
                    cooldown_a[weapon.id] -= self.config.time_step

            # Ship B fires
            for weapon in ship_b.weapons:
                if cooldown_b[weapon.id] <= 0:
                    cooldown_b[weapon.id] = 1.0 / weapon.fire_rate
                    if self._roll_hit(weapon, ship_a, distance):
                        is_crit = self.rng.random() < weapon.critical_chance
                        if is_crit:
                            crit_b += 1
                        dmg = self._apply_damage(weapon, ship_a, is_crit)
                        if shield_a > 0:
                            shield_damage = min(dmg, shield_a)
                            shield_a -= shield_damage
                            damage_dealt_b += shield_damage
                            damage_taken_a += shield_damage
                            remaining = dmg - shield_damage
                            if remaining > 0:
                                hull_a -= remaining
                                damage_dealt_b += remaining
                                damage_taken_a += remaining
                        else:
                            hull_a -= dmg
                            damage_dealt_b += dmg
                            damage_taken_a += dmg
                else:
                    cooldown_b[weapon.id] -= self.config.time_step

            # Check for destruction
            if hull_a <= 0 or hull_b <= 0:
                break

            t += self.config.time_step

        # Determine winner
        if hull_a <= 0 and hull_b <= 0:
            winner = "draw"
        elif hull_a <= 0:
            winner = ship_b.id
        elif hull_b <= 0:
            winner = ship_a.id
        else:
            winner = "timeout"  # no one died

        return SimulationResult(
            winner=winner,
            time_to_kill=t if winner not in ("draw", "timeout") else float('inf'),
            damage_dealt_a=damage_dealt_a,
            damage_dealt_b=damage_dealt_b,
            damage_taken_a=damage_taken_a,
            damage_taken_b=damage_taken_b,
            critical_hits_a=crit_a,
            critical_hits_b=crit_b
        )

    def run(self) -> List[SimulationResult]:
        """Run multiple simulations and return results."""
        results = []
        for _ in range(self.config.num_simulations):
            results.append(self._simulate_duel())
        return results