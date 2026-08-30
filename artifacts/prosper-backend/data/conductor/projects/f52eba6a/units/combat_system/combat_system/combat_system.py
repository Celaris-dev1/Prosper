"""Server-side combat system for Storm Riders."""
from __future__ import annotations

import time
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from .projectile import Projectile
from .hit_detection import Entity, find_hits

Vector3 = Tuple[float, float, float]


@dataclass
class Weapon:
    """Weapon configuration."""
    name: str
    damage: float
    fire_rate: float  # shots per second
    projectile_speed: float
    projectile_radius: float = 0.1
    projectile_lifespan: float = 5.0


@dataclass
class CombatEntity:
    """Entity with health and shield."""
    entity_id: str
    position: Vector3
    radius: float
    max_health: float = 100.0
    max_shield: float = 50.0
    health: float = 100.0
    shield: float = 50.0
    weapon: Optional[Weapon] = None
    last_shot_time: float = 0.0

    def take_damage(self, amount: float) -> float:
        """Apply damage to shield first, then health. Returns actual damage dealt."""
        remaining = amount
        if self.shield > 0:
            absorbed = min(self.shield, remaining)
            self.shield -= absorbed
            remaining -= absorbed
        if remaining > 0:
            self.health -= remaining
        return amount - remaining

    @property
    def is_alive(self) -> bool:
        return self.health > 0


class CombatSystem:
    """Manages combat state, firing, projectile updates, and validation."""

    def __init__(self):
        self.entities: Dict[str, CombatEntity] = {}
        self.projectiles: List[Projectile] = []
        self._tokens: Dict[str, float] = defaultdict(lambda: 0.0)
        self._last_token_refill: Dict[str, float] = defaultdict(time.time)
        self._token_rate = 10.0  # tokens per second
        self._token_capacity = 10.0
        self._valid_tokens: Dict[str, str] = {}  # player_id -> auth token

    # ---------- Auth ----------
    def register_player(self, player_id: str, auth_token: str) -> None:
        """Register a player with an auth token."""
        self._valid_tokens[player_id] = auth_token

    def validate_auth(self, player_id: str, auth_token: str) -> bool:
        """Check if player token is valid."""
        return self._valid_tokens.get(player_id) == auth_token

    # ---------- Rate limiting ----------
    def _consume_token(self, player_id: str) -> bool:
        """Token bucket rate limiter."""
        now = time.time()
        elapsed = now - self._last_token_refill[player_id]
        self._tokens[player_id] = min(
            self._token_capacity,
            self._tokens[player_id] + elapsed * self._token_rate
        )
        self._last_token_refill[player_id] = now
        if self._tokens[player_id] >= 1.0:
            self._tokens[player_id] -= 1.0
            return True
        return False

    # ---------- Entity management ----------
    def add_entity(self, entity: CombatEntity) -> None:
        """Add an entity to the combat simulation."""
        self.entities[entity.entity_id] = entity

    def remove_entity(self, entity_id: str) -> None:
        """Remove an entity."""
        self.entities.pop(entity_id, None)

    # ---------- Combat actions ----------
    def fire_weapon(
        self,
        player_id: str,
        auth_token: str,
        target_position: Vector3,
        weapon_name: Optional[str] = None,
    ) -> Optional[Projectile]:
        """Attempt to fire a weapon. Returns projectile if successful, else None."""
        if not self.validate_auth(player_id, auth_token):
            raise PermissionError("Invalid auth token")
        if not self._consume_token(player_id):
            return None  # rate limited

        entity = self.entities.get(player_id)
        if not entity or not entity.is_alive:
            return None

        weapon = entity.weapon
        if weapon_name:
            # In a real system we'd look up weapon by name; here we just use entity's weapon
            pass

        if not weapon:
            return None

        now = time.time()
        if now - entity.last_shot_time < 1.0 / weapon.fire_rate:
            return None  # cooldown

        entity.last_shot_time = now

        # Compute direction from entity to target
        dx = target_position[0] - entity.position[0]
        dy = target_position[1] - entity.position[1]
        dz = target_position[2] - entity.position[2]
        dist = (dx * dx + dy * dy + dz * dz) ** 0.5
        if dist == 0:
            return None
        dir_vec = (dx / dist, dy / dist, dz / dist)

        velocity = (
            dir_vec[0] * weapon.projectile_speed,
            dir_vec[1] * weapon.projectile_speed,
            dir_vec[2] * weapon.projectile_speed,
        )

        projectile = Projectile(
            owner_id=player_id,
            position=entity.position,
            velocity=velocity,
            damage=weapon.damage,
            radius=weapon.projectile_radius,
            lifespan=weapon.projectile_lifespan,
        )
        self.projectiles.append(projectile)
        return projectile

    def update(self, dt: float) -> None:
        """Advance simulation by dt seconds."""
        # Update projectiles
        for proj in self.projectiles:
            proj.update(dt)

        # Check hits
        entities = [
            Entity(e.entity_id, e.position, e.radius)
            for e in self.entities.values()
            if e.is_alive
        ]
        for proj in self.projectiles:
            if not proj.alive:
                continue
            hits = find_hits(proj, entities)
            for hit in hits:
                target = self.entities[hit.entity_id]
                target.take_damage(proj.damage)
                proj.alive = False
                break  # projectile consumed on first hit

        # Remove dead projectiles and entities
        self.projectiles = [p for p in self.projectiles if p.alive]
        self.entities = {k: v for k, v in self.entities.items() if v.is_alive}

    # ---------- Input validation ----------
    @staticmethod
    def validate_position(pos: Vector3) -> bool:
        """Ensure position is finite and within world bounds."""
        if len(pos) != 3:
            return False
        for coord in pos:
            if not isinstance(coord, (int, float)):
                return False
            if not math.isfinite(coord):
                return False
            if abs(coord) > 10000:  # world limit
                return False
        return True

    def fire_weapon_safe(
        self,
        player_id: str,
        auth_token: str,
        target_position: Vector3,
        weapon_name: Optional[str] = None,
    ) -> Optional[Projectile]:
        """Validated version of fire_weapon."""
        if not self.validate_position(target_position):
            raise ValueError("Invalid target position")
        return self.fire_weapon(player_id, auth_token, target_position, weapon_name)