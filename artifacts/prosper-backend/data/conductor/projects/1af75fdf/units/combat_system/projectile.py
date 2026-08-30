import math

class Projectile:
    """
    Represents a moving projectile with position, velocity, damage, and lifetime.
    """

    def __init__(
        self,
        owner_id: str,
        position: tuple[float, float],
        velocity: tuple[float, float],
        damage: float,
        weapon_id: str,
        lifespan: float = 3.0,
    ):
        """
        Args:
            owner_id: ID of the player who fired the projectile.
            position: Initial (x, y) coordinates.
            velocity: (vx, vy) speed in units/second.
            damage: Damage dealt on hit.
            weapon_id: Identifier of the weapon that fired.
            lifespan: Time in seconds before the projectile expires.
        """
        self.owner_id = owner_id
        self.x, self.y = position
        self.vx, self.vy = velocity
        self.damage = damage
        self.weapon_id = weapon_id
        self.lifespan = lifespan
        self.time_alive = 0.0
        self._expired = False

    def update(self, dt: float) -> None:
        """Advances the projectile position and lifetime."""
        if self._expired:
            return
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.time_alive += dt
        if self.time_alive >= self.lifespan:
            self._expired = True

    def is_expired(self) -> bool:
        """Returns True if the projectile has expired or hit a target."""
        return self._expired

    def expire(self) -> None:
        """Marks the projectile as expired (e.g., after a collision)."""
        self._expired = True

    def get_position(self) -> tuple[float, float]:
        """Returns the current (x, y) position."""
        return (self.x, self.y)