import math
from typing import List, Optional, Callable
from projectile import Projectile
from hit_detection import check_collision
from validation import ServerValidator

class CombatSystem:
    """
    Manages weapon firing, projectile updates, hit detection, and damage application.
    All actions are validated through a ServerValidator to enforce fair play in multiplayer.
    """

    def __init__(
        self,
        player,
        validator: ServerValidator,
        get_targets: Callable[[], List[object]],
        projectile_lifespan: float = 3.0,
        max_projectiles: int = 100,
    ):
        """
        Args:
            player: The player entity (from player_controller) with attributes:
                    id, x, y, health, shield, max_health, max_shield.
            validator: Server-side validation service.
            get_targets: Callable that returns a list of target entities (each with x, y, health, shield).
            projectile_lifespan: Default lifetime for projectiles in seconds.
            max_projectiles: Safety cap to prevent resource exhaustion.
        """
        self.player = player
        self.validator = validator
        self.get_targets = get_targets
        self.projectiles: List[Projectile] = []
        self.projectile_lifespan = projectile_lifespan
        self.max_projectiles = max_projectiles

    def fire_weapon(
        self,
        weapon_id: str,
        target_position: tuple[float, float],
        weapon_speed: float = 500.0,
        damage: float = 10.0,
    ) -> Optional[Projectile]:
        """
        Attempts to fire a projectile from the player's position toward a target position.

        Args:
            weapon_id: Identifier of the weapon being used.
            target_position: (x, y) coordinates where the player aimed.
            weapon_speed: Projectile speed in units/second.
            damage: Base damage dealt by the weapon.

        Returns:
            The created Projectile if valid, else None.

        Raises:
            ValueError: If weapon_id is not a string or target_position is malformed.
        """
        # Input validation
        if not isinstance(weapon_id, str) or not weapon_id:
            raise ValueError("weapon_id must be a non-empty string")
        if not isinstance(target_position, (tuple, list)) or len(target_position) != 2:
            raise ValueError("target_position must be a tuple of (x, y)")
        if not all(isinstance(v, (int, float)) for v in target_position):
            raise ValueError("target_position coordinates must be numeric")

        # Server-side validation (prevents cheating)
        if not self.validator.validate_fire_request(
            self.player.id, weapon_id, (self.player.x, self.player.y), target_position
        ):
            return None

        # Enforce projectile cap
        if len(self.projectiles) >= self.max_projectiles:
            return None

        # Compute direction vector
        dx = target_position[0] - self.player.x
        dy = target_position[1] - self.player.y
        distance = math.hypot(dx, dy)
        if distance == 0:
            return None

        # Normalize and scale by speed
        vx = (dx / distance) * weapon_speed
        vy = (dy / distance) * weapon_speed

        projectile = Projectile(
            owner_id=self.player.id,
            position=(self.player.x, self.player.y),
            velocity=(vx, vy),
            damage=damage,
            weapon_id=weapon_id,
            lifespan=self.projectile_lifespan,
        )
        self.projectiles.append(projectile)
        return projectile

    def update(self, dt: float) -> None:
        """
        Advances all projectiles and processes collisions with targets.
        Called each frame.

        Args:
            dt: Time delta in seconds.
        """
        if dt <= 0:
            return

        # Update projectiles and remove expired
        active_projectiles = []
        for proj in self.projectiles:
            proj.update(dt)
            if not proj.is_expired():
                active_projectiles.append(proj)
        self.projectiles = active_projectiles

        # Get current targets
        targets = self.get_targets()

        # Check collisions for each projectile
        for proj in self.projectiles:
            for target in targets:
                # Skip owner
                if getattr(target, "id", None) == proj.owner_id:
                    continue
                if check_collision(proj, target):
                    # Server validates damage before applying
                    if self.validator.validate_damage(
                        proj.owner_id, proj.damage, target.id
                    ):
                        self._apply_damage(target, proj.damage, proj.owner_id)
                    # Remove projectile after hit (hits only once)
                    proj.expire()
                    break  # projectile consumed

        # Cleanup expired projectiles after collision processing
        self.projectiles = [p for p in self.projectiles if not p.is_expired()]

    def _apply_damage(self, target, damage: float, source_id: str) -> None:
        """
        Applies damage to a target, respecting shield first then health.
        This is the only place damage is applied; server validation already passed.

        Args:
            target: The target entity (must have shield, health, etc.)
            damage: Amount to apply.
            source_id: ID of the attacking player.
        """
        if not hasattr(target, "shield") or not hasattr(target, "health"):
            raise AttributeError("Target must have shield and health attributes")

        # Apply to shield first
        shield_damage = min(damage, target.shield)
        target.shield -= shield_damage
        remaining = damage - shield_damage

        # Apply remainder to health
        if remaining > 0:
            target.health -= remaining
            # Clamp health to 0
            if target.health < 0:
                target.health = 0

        # Optional: trigger death event if health is 0
        if target.health <= 0:
            # Could emit a signal or call a callback
            pass

    def clear_projectiles(self) -> None:
        """Removes all active projectiles (e.g., on level reset)."""
        self.projectiles.clear()