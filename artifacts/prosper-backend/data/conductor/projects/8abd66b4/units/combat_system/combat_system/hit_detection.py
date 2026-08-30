"""
Hit detection using ray-sphere intersection with occlusion.
Assumes world_server provides collision data (static geometry) and entity positions.
"""

from typing import List, Tuple, Optional
import math


class HitDetector:
    def __init__(self, world_data_provider):
        """
        world_data_provider: callable returning collision geometry and entities.
        Interface: get_colliders() -> list of (position, radius) or (aabb)
        get_entities() -> list of (id, position, radius)
        """
        self._world = world_data_provider

    def ray_sphere_intersect(self, ray_origin: Tuple, ray_dir: Tuple, sphere_center: Tuple, sphere_radius: float) -> Optional[float]:
        """Return distance to intersection if hit, else None."""
        oc = tuple(o - c for o, c in zip(ray_origin, sphere_center))
        b = sum(o*d for o, d in zip(oc, ray_dir))
        c = sum(o*o for o in oc) - sphere_radius**2
        disc = b*b - c
        if disc < 0:
            return None
        sqrt_disc = math.sqrt(disc)
        t1 = -b - sqrt_disc
        t2 = -b + sqrt_disc
        if t1 >= 0:
            return t1
        if t2 >= 0:
            return t2
        return None

    def line_of_sight(self, start: Tuple, end: Tuple) -> bool:
        """Check if line from start to end is unobstructed by static geometry."""
        # Simplified: use world colliders to test occlusion.
        # For each collider, check if segment intersects.
        for collider in self._world.get_colliders():
            # collider: (center, radius)
            center, radius = collider
            # Compute closest point on segment to sphere
            # Use ray-sphere with direction = normalized(end-start)
            dir_vec = tuple(e - s for s, e in zip(start, end))
            length = math.sqrt(sum(c*c for c in dir_vec))
            if length == 0:
                continue
            dir_norm = tuple(c / length for c in dir_vec)
            t = self.ray_sphere_intersect(start, dir_norm, center, radius)
            if t is not None and 0 <= t <= length:
                return False
        return True

    def find_hits(self, projectile, entities: List[Tuple[str, Tuple, float]]) -> List[str]:
        """
        Given a projectile and list of entities (id, position, radius),
        return IDs of entities that are hit, respecting line of sight.
        """
        hits = []
        # Check each entity
        for ent_id, pos, radius in entities:
            # Skip owner? Usually can't hit self unless friendly fire enabled.
            if ent_id == projectile.owner_id:
                continue
            # Check if entity is within range
            # Compute distance from projectile current position to entity
            # But we need to check along the projectile path. Since we update in steps,
            # we can do a segment-sphere intersection from previous to current position.
            # We'll use current position and direction, but we'll approximate by checking
            # if entity is within radius of the current position plus a small epsilon.
            # For simplicity, we'll do a ray-sphere test from projectile origin to current position.
            # Actually we need to consider the full path. We'll use the projectile's origin and direction.
            # We'll compute distance from origin to entity center.
            # Use ray-sphere intersection with origin = projectile.position, direction = projectile.direction
            t = self.ray_sphere_intersect(projectile.position, projectile.direction, pos, radius)
            if t is not None and t <= projectile.traveled + 0.1:  # within traveled distance
                # Check line of sight from projectile origin to hit point
                hit_point = tuple(p + d * t for p, d in zip(projectile.position, projectile.direction))
                if self.line_of_sight(projectile.position, hit_point):
                    hits.append(ent_id)
        return hits