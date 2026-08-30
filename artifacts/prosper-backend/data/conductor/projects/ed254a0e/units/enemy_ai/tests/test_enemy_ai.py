import unittest
from enemy_ai.enemy import Enemy, EnemyState
from enemy_ai.pool import EnemyPool
from enemy_ai.boss import BossEnemy
from enemy_ai.ai_controller import AIController


class DummyPlayer:
    def __init__(self, x=0.0, y=0.0):
        self.x = x
        self.y = y


class DummyLevel:
    def __init__(self, difficulty=1.0, spawn_interval=1.0, boss_spawn_threshold=5.0):
        self.difficulty = difficulty
        self.spawn_interval = spawn_interval
        self.boss_spawn_threshold = boss_spawn_threshold


class TestEnemy(unittest.TestCase):
    def test_patrol_to_aggro(self):
        player = DummyPlayer(x=0, y=0)
        enemy = Enemy(1, x=10, y=0, speed=1, aggro_radius=5)
        enemy.update(1.0, player)
        self.assertEqual(enemy.state, EnemyState.AGGRO)
        self.assertLess(enemy.x, 10)

    def test_aggro_to_attack(self):
        player = DummyPlayer(x=0, y=0)
        enemy = Enemy(1, x=2, y=0, speed=1, aggro_radius=5)
        enemy.set_state(EnemyState.AGGRO)
        enemy.update(1.0, player)
        self.assertEqual(enemy.state, EnemyState.ATTACK)

    def test_invalid_speed(self):
        with self.assertRaises(ValueError):
            Enemy(1, 0, 0, -1, 5)


class TestPool(unittest.TestCase):
    def test_acquire_release(self):
        pool = EnemyPool(Enemy, initial_size=2)
        e = pool.acquire(10, 10, 5, 10)
        self.assertIn(e, pool.active_enemies)
        pool.release(e)
        self.assertNotIn(e, pool.active_enemies)
        self.assertIn(e, pool._inactive)

    def test_pool_reuses(self):
        pool = EnemyPool(Enemy, initial_size=1)
        e1 = pool.acquire(1, 1, 1, 1)
        pool.release(e1)
        e2 = pool.acquire(2, 2, 2, 2)
        self.assertIs(e1, e2)


class TestBoss(unittest.TestCase):
    def test_phase_transition(self):
        phases = [
            {'speed_multiplier': 1.0},
            {'speed_multiplier': 2.0},
        ]
        boss = BossEnemy(1, 200, 0, 10, 100, phases)
        self.assertEqual(boss.phase, 0)
        boss.x = 50  # trigger phase change
        boss.update(0.1, DummyPlayer())
        self.assertEqual(boss.phase, 1)
        self.assertAlmostEqual(boss.speed, 20.0)

    def test_last_phase_kills(self):
        phases = [{'speed_multiplier': 1.0}]
        boss = BossEnemy(1, 200, 0, 10, 100, phases)
        boss.x = 50
        boss.update(0.1, DummyPlayer())
        self.assertFalse(boss.alive)


class TestAIController(unittest.TestCase):
    def test_spawns_enemy(self):
        pool = EnemyPool(Enemy, initial_size=0)
        level = DummyLevel(spawn_interval=0.1)
        player = DummyPlayer()
        controller = AIController(pool, level, player)
        controller.update(0.1)
        self.assertEqual(len(pool.active_enemies), 1)

    def test_boss_spawn(self):
        pool = EnemyPool(Enemy, initial_size=0)
        level = DummyLevel(difficulty=10, boss_spawn_threshold=5)
        player = DummyPlayer()
        controller = AIController(pool, level, player)
        controller.update(0.1)
        self.assertTrue(any(isinstance(e, BossEnemy) for e in pool.active_enemies))


if __name__ == '__main__':
    unittest.main()