"""
CombatManager handles weapon firing, projectile lifecycle, hit detection, and health/shield application.
Designed to be integrated into the world server tick loop.
"""

from __future__ import annotations

import time
import uuid
from typing import Dict, List, Optional, Tuple

from .projectiles import Projectile
from .weapons import Weapon, WeaponRegistry, WeaponError

class CombatError(Exception):
    """Base combat exception."""

class InvalidFiringError(CombatError):
    """Raised when a firing request is invalid."""

class CombatManager:
    """
    Manages all combat state for a single game session.
    This is a per-room instance; the world server creates one per zone.
    """

    def __init__(self, tick_rate: float = 20.0):
        self.tick_rate = tick_rate
        self.projectiles: Dict[str, Projectile] = {}
        self._player_weapons: Dict[str, str] = {}  # player_id -> weapon_id
        self._player_ammo: Dict[str, int] = {}
        self._player_last_fire: Dict[str, float] = {}
        self._player_reloading: Dict[str, float] = {}  # player_id -> reload_end_time

    # ------------------------------------------------------------------
    # Player state management
    # ------------------------------------------------------------------
    def register_player(self, player_id: str, weapon_id: str) -> None:
        """Assign a weapon to a player and set full ammo."""
        try:
            weapon = WeaponRegistry.get(weapon_id)
        except WeaponError as e:
            raise InvalidFiringError(f"Cannot register player: {e}") from e
        self._player_weapons[player_id] = weapon_id
        self._player_ammo[player_id] = weapon.max_ammo
        self._player_last_fire[player_id] = 0.0
        self._player_reloading[player_id] = 0.0

    def unregister_player(self, player_id: str) -> None:
        """Remove player state."""
        self._player_weapons.pop(player_id, None)
        self._player_ammo.pop(player_id, None)
        self._player_last_fire.pop(player_id, None)
        self._player_reloading.pop(player_id, None)

    # ------------------------------------------------------------------
    # Firing
    # ------------------------------------------------------------------
    def try_fire(self, player_id: str, origin: Tuple[float, float, float],
                 direction: Tuple[float, float, float], now: float) -> Optional[str]:
        """
        Attempt to fire a weapon.
        Returns a projectile ID if successful, None otherwise.
        Validates cooldown, ammo, reload state, and direction vector.
        """
        # Validate player exists
        if player_id not in self._player_weapons:
            raise InvalidFiringError("Player not registered")

        weapon = WeaponRegistry.get(self._player_weapons[player_id])

        # Check reload state
        if self._player_reloading.get(player_id, 0.0) > now:
            return None  # still reloading

        # Check fire rate cooldown
        last = self._player_last_fire.get(player_id, 0.0)
        if now - last < 1.0 / weapon.fire_rate:
            return None

        # Check ammo
        if self._player_ammo.get(player_id, 0) <= 0:
            # Auto-start reload
            self.start_reload(player_id, now)
            return None

        # Validate direction (normalize, ensure non-zero)
        dx, dy, dz = direction
        length = (dx*dx + dy*dy + dz*dz) ** 0.5
        if length < 1e-6:
            raise InvalidFiringError("Direction vector must be non-zero")
        norm_dir = (dx/length, dy/length, dz/length)

        # Consume ammo
        self._player_ammo[player_id] -= 1
        self._player_last_fire[player_id] = now

        # Create projectile
        proj_id = str(uuid.uuid4())
        velocity = (norm_dir[0] * weapon.projectile_speed,
                    norm_dir[1] * weapon.projectile_speed,
                    norm_dir[2] * weapon.projectile_speed)
        projectile = Projectile(
            id=proj_id,
            owner_id=player_id,
            weapon_id=weapon.id,
            damage=weapon.damage,
            speed=weapon.projectile_speed,
            max_range=weapon.max_range,
            position=origin,
            velocity=velocity,
        )
        self.projectiles[proj_id] = projectile
        return proj_id

    def start_reload(self, player_id: str, now: float) -> None:
        """Initiate a reload for a player."""
        if player_id not in self._player_weapons:
            raise InvalidFiringError("Player not registered")
        weapon = WeaponRegistry.get(self._player_weapons[player_id])
        self._player_reloading[player_id] = now + weapon.reload_time

    def complete_reload(self, player_id: str) -> None:
        """Set ammo to full after reload completes (called by tick)."""
        if player_id not in self._player_weapons:
            return
        weapon = WeaponRegistry.get(self._player_weapons[player_id])
        self._player_ammo[player_id] = weapon.max_ammo
        self._player_reloading[player_id] = 0.0

    # ------------------------------------------------------------------
    # Simulation / Tick
    # ------------------------------------------------------------------
    def update(self, dt: float, now: float,
               hit_test: callable) -> List[dict]:
        """
        Advance all projectiles and process collisions.
        `hit_test` is a callback: (projectile, position) -> Optional[target_id]
        Returns list of hit events as dicts.
        """
        # Handle reload completion
        for pid in list(self._player_reloading.keys()):
            if self._player_reloading[pid] > 0.0 and self._player_reloading[pid] <= now:
                self.complete_reload(pid)

        # Update projectiles
        hits = []
        for proj_id, proj in list(self.projectiles.items()):
            if not proj.active:
                continue
            proj.update(dt)
            if not proj.active:
                continue  # expired

            # Check collision with world/enemies
            target_id = hit_test(proj, proj.position)
            if target_id is not None:
                proj.deactivate()
                hits.append({
                    "projectile_id": proj.id,
                    "owner_id": proj.owner_id,
                    "target_id": target_id,
                    "damage": proj.damage,
                    "position": proj.position,
                })
                # Remove projectile from active set
                self.projectiles.pop(proj.id, None)

        return hits

    # ------------------------------------------------------------------
    # Health/Shield Application
    # ------------------------------------------------------------------
    @staticmethod
    def apply_damage(current_health: float, current_shield: float,
                     damage: float) -> Tuple[float, float]:
        """
        Apply damage to shield first, then health.
        Returns (new_health, new_shield).
        """
        if damage <= 0:
            return current_health, current_shield

        shield_absorb = min(current_shield, damage)
        remaining = damage - shield_absorb
        new_shield = current_shield - shield_absorb
        new_health = current_health - remaining
        return new_health, new_shield

    # ------------------------------------------------------------------
    # Serialization (for network sync)
    # ------------------------------------------------------------------
    def get_active_projectiles(self) -> List[dict]:
        """Return serialized list of all active projectiles."""
        return [p.to_dict() for p in self.projectiles.values() if p.active]

# Usage example (commented as required)
if __name__ == "__main__":
    # Example usage
    cm = CombatManager()
    cm.register_player("player_1", "rifle")
    now = time.time()
    proj_id = cm.try_fire("player_1", (0,0,0), (1,0,0), now)
    if proj_id:
        print(f"Fired projectile: {proj_id}")
    # Simulate a tick
    def hit_test(proj, pos):
        # Placeholder: no hit
        return None
    cm.update(0.05, now + 0.05, hit_test)
    print(cm.get_active_projectiles())