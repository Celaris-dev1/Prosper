"""Server-side combat manager with validation and rate limiting."""
from __future__ import annotations

import time
from collections import defaultdict
from typing import Dict, List, Optional, Tuple

from .projectiles import Projectile
from .weapons import Weapon

# Assume player_controller provides a Player class with:
# - id: str
# - position: Tuple[float, float, float]
# - radius: float
# - health: float
# - shield: float
# - take_damage(damage: float) -> None
# - is_alive() -> bool
from player_controller import Player  # type: ignore


class CombatManager:
    """Manages all combat state and validates actions for multiplayer."""

    def __init__(self, max_fire_rate_multiplier: float = 1.5):
        self._players: Dict[str, Player] = {}
        self._weapons: Dict[str, Weapon] = {}
        self._projectiles: List[Projectile] = []
        self._last_fire_time: Dict[str, float] = defaultdict(float)
        self._max_fire_rate_multiplier = max_fire_rate_multiplier

        # Register default weapons
        self._register_default_weapons()

    def _register_default_weapons(self) -> None:
        """Populate the weapon registry with standard weapons."""
        from .weapons import Blaster, PlasmaCannon, Railgun

        self._weapons["blaster"] = Blaster()
        self._weapons["railgun"] = Railgun()
        self._weapons["plasma_cannon"] = PlasmaCannon()

    def register_player(self, player: Player) -> None:
        """Add a player to the combat system."""
        if not isinstance(player, Player):
            raise TypeError("player must be an instance of Player")
        if player.id in self._players:
            raise ValueError(f"Player {player.id} already registered")
        self._players[player.id] = player

    def unregister_player(self, player_id: str) -> None:
        """Remove a player from the combat system."""
        if player_id in self._players:
            del self._players[player_id]
            # Clean up any projectiles owned by this player
            self._projectiles = [
                p for p in self._projectiles if p.owner_id != player_id
            ]

    def fire_weapon(
        self,
        player_id: str,
        weapon_id: str,
        direction: Tuple[float, float, float],
    ) -> Optional[Projectile]:
        """Validate and fire a weapon for a player.

        Args:
            player_id: ID of the firing player.
            weapon_id: Identifier of the weapon to fire.
            direction: Aim direction (does not need to be normalized).

        Returns:
            The created Projectile if successful, None otherwise.
        """
        # Validate player exists
        player = self._players.get(player_id)
        if player is None:
            return None

        # Validate weapon exists
        weapon = self._weapons.get(weapon_id)
        if weapon is None:
            return None

        # Validate direction
        if not isinstance(direction, tuple) or len(direction) != 3:
            raise ValueError("direction must be a 3-tuple")
        for component in direction:
            if not isinstance(component, (int, float)):
                raise ValueError("direction components must be numeric")

        # Rate limiting: enforce a maximum fire rate multiplier
        now = time.time()
        min_interval = 1.0 / (weapon.fire_rate * self._max_fire_rate_multiplier)
        if now - self._last_fire_time[player_id] < min_interval:
            return None
        self._last_fire_time[player_id] = now

        # Create projectile
        projectile = weapon.fire(player.position, direction, player_id)
        if projectile is not None:
            self._projectiles.append(projectile)
        return projectile

    def update(self, dt: float) -> None:
        """Advance all projectiles and process collisions."""
        # Update projectiles
        for proj in self._projectiles:
            proj.update(dt)

        # Check collisions against all players
        for proj in self._projectiles:
            if not proj.active:
                continue
            for player in self._players.values():
                if player.id == proj.owner_id:
                    continue  # No friendly fire
                if proj.check_collision(player.position, player.radius):
                    self.apply_damage(player.id, proj.damage, proj.owner_id)
                    proj.deactivate()
                    break

        # Remove inactive projectiles
        self._projectiles = [p for p in self._projectiles if p.active]

    def apply_damage(
        self, target_id: str, damage: float, source_id: str
    ) -> bool:
        """Apply damage to a target, respecting shields and health.

        Args:
            target_id: ID of the player taking damage.
            damage: Amount of damage to apply.
            source_id: ID of the player who dealt the damage.

        Returns:
            True if the target was alive before the damage, False otherwise.
        """
        target = self._players.get(target_id)
        if target is None:
            return False

        # Validate damage value
        if not isinstance(damage, (int, float)) or damage < 0:
            raise ValueError("damage must be a non-negative number")

        # Apply shield first, then health
        shield_damage = min(target.shield, damage)
        target.shield -= shield_damage
        remaining = damage - shield_damage
        if remaining > 0:
            target.health -= remaining

        # If target dies, optionally handle death (e.g., remove from game)
        if target.health <= 0:
            # In a real game, you'd trigger death events here.
            pass

        return True

    def validate_action(self, action: dict) -> bool:
        """Validate an incoming action from a client.

        Args:
            action: Dictionary with keys like 'type', 'player_id', 'weapon_id', 'direction'.

        Returns:
            True if the action is valid and can be processed.
        """
        # Basic schema validation
        if not isinstance(action, dict):
            return False
        action_type = action.get("type")
        if action_type == "fire":
            player_id = action.get("player_id")
            weapon_id = action.get("weapon_id")
            direction = action.get("direction")
            if not isinstance(player_id, str) or not isinstance(weapon_id, str):
                return False
            if not isinstance(direction, (list, tuple)) or len(direction) != 3:
                return False
            # Ensure all direction components are numbers
            if not all(isinstance(c, (int, float)) for c in direction):
                return False
            # Check player exists and weapon exists
            if player_id not in self._players:
                return False
            if weapon_id not in self._weapons:
                return False
            return True
        # Add other action types as needed
        return False