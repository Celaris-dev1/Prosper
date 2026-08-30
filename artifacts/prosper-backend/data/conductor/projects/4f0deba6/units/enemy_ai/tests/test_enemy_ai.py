import unittest
from enemy_ai.enemy import Enemy
from enemy_ai.patrol import PatrolBehavior
from enemy_ai.aggro import AggroBehavior
from enemy_ai.attack import AttackPattern
from enemy_ai.pool import EnemyPool
from enemy_ai.boss import BossEnemy
from enemy_ai.manager import EnemyManager


class TestEnemy(unittest.TestCase):
    def test_initialization(self):
        e = Enemy(10, 20, 100, 2)
        self.assertEqual(e.x, 10)
        self.assertEqual(e.y, 20)
        self.assertEqual(e.health, 100)
        self.assertEqual(e.speed, 2)
        self.assertTrue(e.alive)
        self.assertEqual(e.state, "idle")

    def test_take_damage(self):
        e = Enemy(0, 0, 50)
        e.take_damage(20)
        self.assertEqual(e.health, 30)
        e.take_damage(30)
        self.assertEqual(e.health, 0)
        self.assertFalse(e.alive)
        self.assertEqual(e.state, "dead")

    def test_invalid_damage(self):
        e = Enemy()
        with self.assertRaises(TypeError):
            e.take_damage("abc")
        with self.assertRaises(ValueError):
            e.take_damage(-5)

    def test_respawn(self):
        e = Enemy(0, 0, 10)
        e.take_damage(10)
        e.respawn(5, 6, 100)
        self.assertEqual(e.x, 5)
        self.assertEqual(e.y, 6)
        self.assertEqual(e.health, 100)
        self.assertTrue(e.alive)


class TestPatrolBehavior(unittest.TestCase):
    def test_movement(self):
        e = Enemy(0, 0, speed=1)
        patrol = PatrolBehavior([(0, 0), (10, 0)], speed=1)
        e.set_patrol(patrol)
        e.update(1.0)
        self.assertAlmostEqual(e.x, 1.0, places=5)
        self.assertAlmostEqual(e.y, 0.0, places=5)

    def test_waypoint_reached(self):
        e = Enemy(0, 0, speed=10)
        patrol = PatrolBehavior([(0, 0), (10, 0)], speed=10)
        e.set_patrol(patrol)
        e.update(1.0)
        self.assertAlmostEqual(e.x, 10.0, places=5)
        e.update(0.1)
        # Should now move back toward (0,0)
        self.assertLess(e.x, 10.0)

    def test_single_waypoint_no_move(self):
        e = Enemy(5, 5, speed=10)
        patrol = PatrolBehavior([(5, 5)], speed=10)
        e.set_patrol(patrol)
        e.update(1.0)
        self.assertEqual(e.x, 5)
        self.assertEqual(e.y, 5)


class TestAggroBehavior(unittest.TestCase):
    def test_aggro_detection(self):
        aggro = AggroBehavior(radius=10)
        self.assertTrue(aggro.is_aggroed(0, 0, (5, 0)))
        self.assertFalse(aggro.is_aggroed(0, 0, (15, 0)))

    def test_invalid_player_pos(self):
        aggro = AggroBehavior()
        with self.assertRaises(TypeError):
            aggro.is_aggroed(0, 0, (1, 2, 3))


class TestAttackPattern(unittest.TestCase):
    def test_attack_cooldown(self):
        attack = AttackPattern(damage=10, cooldown=1.0, range=50)
        enemy = Enemy(0, 0)
        enemy.set_attack(attack)
        # First attack should succeed
        self.assertTrue(attack.attack(enemy, (10, 0), 0.0))
        # Immediate second attack should fail
        self.assertFalse(attack.attack(enemy, (10, 0), 0.5))
        # After cooldown, should succeed
        self.assertTrue(attack.attack(enemy, (10, 0), 1.0))

    def test_attack_out_of_range(self):
        attack = AttackPattern(range=10)
        enemy = Enemy(0, 0)
        self.assertFalse(attack.attack(enemy, (20, 0), 0.0))


class TestEnemyPool(unittest.TestCase):
    def test_spawn_despawn(self):
        pool = EnemyPool(Enemy, initial_size=2)
        e1 = pool.spawn(1, 2, 100)
        e2 = pool.spawn(3, 4, 100)
        self.assertEqual(pool.active_count(), 2)
        pool.despawn(e1)
        self.assertEqual(pool.active_count(), 1)
        e3 = pool.spawn(5, 6, 100)
        self.assertEqual(pool.active_count(), 2)
        self.assertIsNot(e3, e2)  # Should reuse from pool

    def test_clear(self):
        pool = EnemyPool(Enemy, initial_size=1)
        pool.spawn(0, 0, 100)
        pool.clear()
        self.assertEqual(pool.active_count(), 0)


class TestBossEnemy(unittest.TestCase):
    def test_phase_transition(self):
        boss = BossEnemy(0, 0, health=100)
        boss.add_phase(health_threshold=50, attack=AttackPattern(damage=5))
        boss.add_phase(health_threshold=0, attack=AttackPattern(damage=10))
        self.assertEqual(boss.current_phase, 0)
        boss.take_damage(60)  # health now 40
        boss.update(0.1)
        self.assertEqual(boss.current_phase, 1)

    def test_no_phase_without_threshold(self):
        boss = BossEnemy(health=100)
        boss.take_damage(10)
        boss.update(0.1)
        self.assertEqual(boss.current_phase, 0)


class TestEnemyManager(unittest.TestCase):
    def test_spawn_and_update(self):
        manager = EnemyManager()
        pool = EnemyPool(Enemy, initial_size=1)
        manager.register_pool("basic", pool)
        enemy = manager.spawn_enemy("basic", 0, 0, 100)
        self.assertEqual(manager._active_enemies, [enemy])
        manager.update_all(0.1, player_pos=(1, 0))
        self.assertTrue(enemy.alive)

    def test_despawn(self):
        manager = EnemyManager()
        pool = EnemyPool(Enemy, initial_size=1)
        manager.register_pool("basic", pool)
        enemy = manager.spawn_enemy("basic", 0, 0, 100)
        manager.despawn_enemy(enemy)
        self.assertEqual(manager._active_enemies, [])
        self.assertEqual(pool.active_count(), 0)


if __name__ == "__main__":
    unittest.main()