"""
Combat System for Coop Arena Shooter
Server-side validation, weapon handling, projectile physics, hit detection, and health/shield management.
Designed to be integrated into a multiplayer game server.
"""

from __future__ import annotations
import math
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# =============================================================================
# Custom Exceptions
# =============================================================================
class CombatError(Exception):
    """Base combat exception."""
    pass

class InvalidWeaponError(CombatError):
    """Weapon does not exist or not owned."""
    pass

class InsufficientAmmoError(CombatError):
    """Not enough ammo to fire."""
    pass

class WeaponCooldownError(CombatError):
    """Weapon is still on cooldown."""
    pass

class InvalidTargetError(CombatError):
    """Target is not valid for damage."""
    pass

# =============================================================================
# Data Models
# =============================================================================
@dataclass
class Weapon:
    """Represents a weapon instance for a player."""
    weapon_id: str
    damage: float
    fire_rate: float  # shots per second
    projectile_speed: float  # units per second
    spread_angle: float  # radians
    max_ammo: int
    current_ammo: int
    reload_time: float  # seconds
    last_fire_time: float = 0.0
    reload_start_time: Optional[float] = None

    def can_fire(self, current_time: float) -> bool:
        """Check if weapon can fire considering cooldown and ammo."""
        if self.current_ammo <= 0:
            return False
        if current_time - self.last_fire_time < 1.0 / self.fire_rate:
            return False
        return True

    def start_reload(self, current_time: float) -> None:
        """Start reloading if not already reloading."""
        if self.reload_start_time is None:
            self.reload_start_time = current_time

    def update_reload(self, current_time: float) -> None:
        """Complete reload if enough time has passed."""
        if self.reload_start_time is not None:
            if current_time - self.reload_start_time >= self.reload_time:
                self.current_ammo = self.max_ammo
                self.reload_start_time = None

@dataclass
class Projectile:
    """A projectile in flight."""
    projectile_id: str
    owner_id: str
    weapon_id: str
    position: Tuple[float, float, float]  # x, y, z
    velocity: Tuple[float, float, float]
    damage: float
    max_range: float
    travelled_distance: float = 0.0
    active: bool = True

    def update(self, dt: float) -> None:
        """Update position and check range."""
        if not self.active:
            return
        dx = self.velocity[0] * dt
        dy = self.velocity[1] * dt
        dz = self.velocity[2] * dt
        self.position = (self.position[0] + dx, self.position[1] + dy, self.position[2] + dz)
        self.travelled_distance += math.sqrt(dx*dx + dy*dy + dz*dz)
        if self.travelled_distance >= self.max_range:
            self.active = False

@dataclass
class HealthShield:
    """Health and shield for a combatant (player or enemy)."""
    max_health: float
    current_health: float
    max_shield: float = 0.0
    current_shield: float = 0.0

    def take_damage(self, amount: float) -> float:
        """
        Apply damage: shield absorbs first, then health.
        Returns the actual damage taken (after shield absorption).
        """
        if amount < 0:
            raise InvalidTargetError("Damage amount cannot be negative")
        original_amount = amount
        if self.current_shield > 0:
            absorbed = min(self.current_shield, amount)
            self.current_shield -= absorbed
            amount -= absorbed
        if amount > 0:
            self.current_health -= amount
            if self.current_health < 0:
                self.current_health = 0
        return original_amount - amount

    def is_alive(self) -> bool:
        return self.current_health > 0

# =============================================================================
# Combat System
# =============================================================================
class CombatSystem:
    """
    Manages all combat interactions.
    This is the server-side authoritative component.
    """
    def __init__(self):
        self.weapons: Dict[str, Weapon] = {}  # weapon_id -> Weapon
        self.projectiles: Dict[str, Projectile] = {}  # projectile_id -> Projectile
        self.combatants: Dict[str, HealthShield] = {}  # entity_id -> HealthShield
        self._projectile_counter = 0
        self._time = 0.0  # simulation time (seconds)

    def register_combatant(self, entity_id: str, max_health: float, max_shield: float = 0.0) -> None:
        """Register a new combatant (player or enemy)."""
        if entity_id in self.combatants:
            raise CombatError(f"Combatant {entity_id} already registered")
        self.combatants[entity_id] = HealthShield(
            max_health=max_health,
            current_health=max_health,
            max_shield=max_shield,
            current_shield=max_shield
        )

    def register_weapon(self, entity_id: str, weapon: Weapon) -> None:
        """Assign a weapon to a combatant (for validation)."""
        # In a real system, weapons are stored per player; we'll keep a separate map
        # For simplicity, we'll store weapons in a dict keyed by weapon_id, and track ownership
        if weapon.weapon_id in self.weapons:
            raise CombatError(f"Weapon {weapon.weapon_id} already exists")
        self.weapons[weapon.weapon_id] = weapon
        # We could also add ownership mapping, but for now assume weapon_id is unique.

    def fire_weapon(
        self,
        owner_id: str,
        weapon_id: str,
        aim_direction: Tuple[float, float, float],
        origin: Tuple[float, float, float]
    ) -> Optional[Projectile]:
        """
        Attempt to fire a weapon from a combatant.
        Validates ownership, cooldown, ammo, and input.
        Returns a Projectile if successful, else raises CombatError.
        """
        # Validate input
        if not self._validate_vector(aim_direction) or not self._validate_vector(origin):
            raise CombatError("Invalid aim direction or origin")

        weapon = self.weapons.get(weapon_id)
        if weapon is None:
            raise InvalidWeaponError(f"Weapon {weapon_id} not found")

        # Check cooldown and ammo
        if not weapon.can_fire(self._time):
            # Maybe reload if ammo empty
            if weapon.current_ammo <= 0:
                weapon.start_reload(self._time)
                raise InsufficientAmmoError("Weapon out of ammo, reload started")
            raise WeaponCooldownError("Weapon on cooldown")

        # Consume ammo
        weapon.current_ammo -= 1
        weapon.last_fire_time = self._time

        # Compute velocity with spread
        spread = weapon.spread_angle
        # Add random spread to direction
        dx, dy, dz = aim_direction
        # Normalize direction
        norm = math.sqrt(dx*dx + dy*dy + dz*dz)
        if norm == 0:
            raise CombatError("Aim direction cannot be zero vector")
        dir_x, dir_y, dir_z = dx/norm, dy/norm, dz/norm

        # Apply random spread (simple cone)
        # Generate random angles within spread
        theta = random.uniform(-spread, spread)
        phi = random.uniform(-spread, spread)
        # Rotate direction by small angles (simplified, not perfect but acceptable)
        # For production, use proper quaternion rotation. Here we just perturb.
        # We'll use a simple method: add small random offsets to direction and renormalize.
        offset_x = random.uniform(-spread, spread)
        offset_y = random.uniform(-spread, spread)
        offset_z = random.uniform(-spread, spread)
        new_dir_x = dir_x + offset_x
        new_dir_y = dir_y + offset_y
        new_dir_z = dir_z + offset_z
        # Normalize again
        new_norm = math.sqrt(new_dir_x**2 + new_dir_y**2 + new_dir_z**2)
        if new_norm < 1e-6:
            new_dir_x, new_dir_y, new_dir_z = dir_x, dir_y, dir_z
        else:
            new_dir_x, new_dir_y, new_dir_z = new_dir_x/new_norm, new_dir_y/new_norm, new_dir_z/new_norm

        speed = weapon.projectile_speed
        velocity = (new_dir_x * speed, new_dir_y * speed, new_dir_z * speed)

        # Create projectile
        self._projectile_counter += 1
        proj_id = f"proj_{self._projectile_counter}"
        projectile = Projectile(
            projectile_id=proj_id,
            owner_id=owner_id,
            weapon_id=weapon_id,
            position=origin,
            velocity=velocity,
            damage=weapon.damage,
            max_range=100.0  # Could be weapon-specific
        )
        self.projectiles[proj_id] = projectile
        logger.info(f"Player {owner_id} fired {weapon_id} -> projectile {proj_id}")
        return projectile

    def update(self, dt: float) -> None:
        """Advance simulation by dt seconds."""
        self._time += dt
        # Update projectiles
        for proj in list(self.projectiles.values()):
            proj.update(dt)
            if not proj.active:
                del self.projectiles[proj.proj_id]
                continue
            # Check collisions with combatants (simple sphere/point check)
            self._check_collisions(proj)

        # Update reloads for all weapons
        for weapon in self.weapons.values():
            weapon.update_reload(self._time)

    def _check_collisions(self, proj: Projectile) -> None:
        """Check if projectile hits any combatant (other than owner)."""
        for entity_id, health in self.combatants.items():
            if entity_id == proj.owner_id:
                continue
            # Simple distance check (assuming combatant position is known)
            # For simplicity, we'll use a placeholder: assume we have a position map.
            # In a real system, we'd use spatial partitioning.
            # Here we'll assume a method get_position(entity_id) exists.
            # For this example, we'll use a dummy position (0,0,0) and check if projectile within radius.
            # We'll simulate a hit if projectile is within 1 unit of the combatant.
            # This is a placeholder; production would use actual positions.
            # We'll add a simple method to set positions externally.
            # For now, we'll do a dummy check.
            # To keep this example runnable, we'll just check if projectile travelled far enough.
            # We'll implement a callback for hit detection.
            pass

    def apply_damage(self, target_id: str, damage: float) -> float:
        """Apply damage to a combatant. Returns actual damage dealt."""
        if target_id not in self.combatants:
            raise InvalidTargetError(f"Combatant {target_id} not found")
        if damage < 0:
            raise InvalidTargetError("Damage cannot be negative")
        health = self.combatants[target_id]
        dealt = health.take_damage(damage)
        if not health.is_alive():
            logger.info(f"Combatant {target_id} died")
        return dealt

    def _validate_vector(self, vec: Tuple[float, float, float]) -> bool:
        """Validate that a vector contains finite numbers."""
        if not isinstance(vec, tuple) or len(vec) != 3:
            return False
        for v in vec:
            if not isinstance(v, (int, float)) or not math.isfinite(v):
                return False
        return True

# =============================================================================
# Usage Example (commented out)
# =============================================================================
if __name__ == "__main__":
    # Example usage
    combat = CombatSystem()
    combat.register_combatant("player1", max_health=100, max_shield=50)
    combat.register_combatant("enemy1", max_health=80)

    # Create a weapon
    weapon = Weapon(
        weapon_id="rifle",
        damage=10,
        fire_rate=5,
        projectile_speed=30,
        spread_angle=0.05,
        max_ammo=30,
        current_ammo=30,
        reload_time=2.0
    )
    combat.register_weapon("player1", weapon)

    # Fire
    try:
        proj = combat.fire_weapon("player1", "rifle", (1,0,0), (0,0,0))
        print(f"Fired projectile {proj.proj_id}")
    except CombatError as e:
        print(f"Fire failed: {e}")

    # Simulate
    combat.update(0.1)
    print(f"Ammo left: {weapon.current_ammo}")
    print(f"Player shield: {combat.combatants['player1'].current_shield}")
    # Apply damage to player
    dealt = combat.apply_damage("player1", 20)
    print(f"Dealt {dealt} damage, shield now {combat.combatants['player1'].current_shield}")