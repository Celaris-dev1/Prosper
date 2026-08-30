"""Hit detection between projectiles and entities."""
from __future__ import annotations

from typing import List, Tuple

from .projectile import Projectile

Vector3 = Tuple[float, float, float]


class Entity:
    """Minimal entity interface for hit detection."""
    def __init__(self, entity_id: str, position: Vector3, radius: float):
        self.entity_id = entity_id
        self.position = position
        self.radius = radius


def sphere_hit(projectile: Projectile, entity: Entity) -> bool:
    """Check if projectile sphere intersects entity sphere."""
    dx = projectile.position[0] - entity.position[0]
    dy = projectile.position[1] - entity.position[1]
    dz = projectile.position[2] - entity.position[2]
    dist_sq = dx * dx + dy * dy + dz * dz
    r_sum = projectile.radius + entity.radius
    return dist_sq <= r_sum * r_sum


def find_hits(projectile: Projectile, entities: List[Entity]) -> List[Entity]:
    """Return all entities hit by the projectile."""
    hits = []
    for entity in entities:
        if entity.entity_id == projectile.owner_id:
            continue  # ignore owner
        if sphere_hit(projectile, entity):
            hits.append(entity)
    return hits