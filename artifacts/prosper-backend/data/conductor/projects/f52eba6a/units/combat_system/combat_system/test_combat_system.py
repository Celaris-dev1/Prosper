"""Tests for the combat system."""
import math
import time
import unittest

from .combat_system import CombatSystem, CombatEntity, Weapon
from .projectile import Projectile
from .hit_detection import Entity, sphere_hit, find_hits


class TestProjectile(unittest.TestCase):
    def test_update_moves_projectile(self):
        proj = Projectile(
            owner_id="p1",
            position=(0, 0, 0),
            velocity=(1, 0, 0),
            damage=10,
        )
        proj.update(1.0)
        self.assertEqual(proj.position, (1.0, 0.0, 0.0))
        self.assertTrue(proj.alive)

    def test_lifespan_expires(self):
        proj = Projectile(
            owner_id="p1",
            position=(0, 0, 0),
            velocity=(0, 0, 0),
            damage=10,
            lifespan=0.5,
        )
        proj.update(0.6)
        self.assertFalse(proj.alive)


class TestHitDetection(unittest.TestCase):
    def test_sphere_hit(self):
        proj = Projectile(owner_id="p1", position=(0, 0, 0), velocity=(0, 0, 0), damage=1, radius=0.5)
        entity = Entity("e1", (0.4, 0, 0), 0.5)
        self.assertTrue(sphere_hit(proj, entity))

    def test_sphere_miss(self):
        proj = Projectile(owner_id="p1", position=(0, 0, 0), velocity=(0, 0, 0), damage=1, radius=0.1)
        entity = Entity("e1", (2, 0, 0), 0.5)
        self.assertFalse(sphere_hit(proj, entity))

    def test_find_hits_ignores_owner(self):
        proj = Projectile(owner_id="p1", position=(0, 0, 0), velocity=(0, 0, 0), damage=1, radius=1)
        entities = [
            Entity("p1", (0, 0, 0), 0.5),
            Entity("e1", (0.5, 0, 0), 0.5),
        ]
        hits = find_hits(proj, entities)
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0].entity_id, "e1")


class TestCombatSystem(unittest.TestCase):
    def setUp(self):
        self.cs = CombatSystem()
        self.cs.register_player("p1", "token1")
        self.cs.register_player("p2", "token2")
        weapon = Weapon(name="blaster", damage=20, fire_rate=2, projectile_speed=10)
        self.cs.add_entity(CombatEntity("p1", (0, 0, 0), 0.5, weapon=weapon))
        self.cs.add_entity(CombatEntity("p2", (10, 0, 0), 0.5, weapon=weapon))

    def test_fire_weapon_success(self):
        proj = self.cs.fire_weapon_safe("p1", "token1", (10, 0, 0))
        self.assertIsNotNone(proj)
        self.assertEqual(len(self.cs.projectiles), 1)

    def test_fire_weapon_invalid_auth(self):
        with self.assertRaises(PermissionError):
            self.cs.fire_weapon_safe("p1", "wrong", (10, 0, 0))

    def test_fire_weapon_rate_limited(self):
        # Fire many times quickly; should be limited
        for _ in range(20):
            self.cs.fire_weapon_safe("p1", "token1", (10, 0, 0))
        # After 20 attempts, only a few should succeed due to rate limit
        self.assertLess(len(self.cs.projectiles), 20)

    def test_fire_weapon_cooldown(self):
        self.cs.fire_weapon_safe("p1", "token1", (10, 0, 0))
        # Immediate second shot should fail due to cooldown
        proj2 = self.cs.fire_weapon_safe("p1", "token1", (10, 0, 0))
        self.assertIsNone(proj2)

    def test_damage_shield_first(self):
        entity = self.cs.entities["p2"]
        entity.take_damage(30)
        self.assertEqual(entity.shield, 20)
        self.assertEqual(entity.health, 100)

    def test_damage_health_after_shield(self):
        entity = self.cs.entities["p2"]
        entity.take_damage(60)
        self.assertEqual(entity.shield, 0)
        self.assertEqual(entity.health, 90)

    def test_update_hits_entity(self):
        # Place p2 close to p1 and fire
        self.cs.entities["p2"].position = (1, 0, 0)
        proj = self.cs.fire_weapon_safe("p1", "token1", (1, 0, 0))
        self.assertIsNotNone(proj)
        # Move projectile to hit
        proj.position = (0.5, 0, 0)
        self.cs.update(0.1)
        self.assertEqual(self.cs.entities["p2"].health, 80)  # 100 - 20 damage

    def test_validate_position(self):
        self.assertTrue(self.cs.validate_position((0, 0, 0)))
        self.assertFalse(self.cs.validate_position((0, 0)))
        self.assertFalse(self.cs.validate_position((float('nan'), 0, 0)))
        self.assertFalse(self.cs.validate_position((10001, 0, 0)))


if __name__ == "__main__":
    unittest.main()