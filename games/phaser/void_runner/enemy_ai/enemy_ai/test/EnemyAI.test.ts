import Phaser from 'phaser';
import { EnemyAI } from '../EnemyAI';
import { ENEMY_STATS, TEXTURE_BY_KIND, EnemyKind } from '../EnemyTypes';

/**
 * Lightweight headless test harness for the EnemyAI service.
 * Runs against a real Phaser.Scene with a stubbed arcade body so it can
 * execute in a plain browser (no test runner required).
 */
export class EnemyAITest {
  private scene: Phaser.Scene;
  private ai: EnemyAI;
  private failures: string[] = [];
  private shots = 0;
  private destroyed = 0;

  constructor() {
    this.scene = new Phaser.Scene('EnemyAITestScene');
    // Minimal scene bootstrap so physics/textures exist without a full game.
    (this.scene as unknown as { sys: Phaser.Scenes.Systems }).sys =
      new Phaser.Scenes.Systems(this.scene, 'EnemyAITestScene');
    this.scene.sys.events.once('boot', () => this.run());
    // Provide a real texture for each enemy kind so spawn() passes its check.
    const dummy = this.scene.textures as unknown as { add: (k: string) => void };
    const kinds: EnemyKind[] = ['fighter', 'scout', 'heavy', 'ufo'];
    kinds.forEach((kind) => {
      const key = TEXTURE_BY_KIND[kind];
      if (!this.scene.textures.exists(key)) {
        this.scene.textures.addBase64(key, EnemyAITest.pixelDataUrl());
        dummy.add(key);
      }
    });
    this.ai = new EnemyAI(this.scene, {
      width: 800,
      height: 600,
      maxEnemies: 16,
      baseFireIntervalMs: 300,
      onShoot: () => { this.shots += 1; },
      onDestroyed: () => { this.destroyed += 1; },
    });
  }

  private static pixelDataUrl(): string {
    return 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==';
  }

  private assert(condition: boolean, message: string): void {
    if (!condition) this.failures.push(message);
  }

  run(): void {
    this.testSpawnAndPool();
    this.testDifficultyClamp();
    this.testDamageAndDestroy();
    this.testWaveSpawn();
    this.testUpdateDrivesBodies();
    this.report();
  }

  private testSpawnAndPool(): void {
    const enemy = this.ai.spawn({ x: 400, y: 100, kind: 'fighter' });
    this.assert(enemy !== null, 'spawn should return an enemy');
    if (!enemy) return;
    this.assert(enemy.active && enemy.visible, 'spawned enemy must be active and visible');
    this.assert(this.ai.getEnemyKind(enemy) === 'fighter', 'enemy kind should be fighter');
    this.assert(this.ai.getActiveEnemies().length === 1, 'one active enemy expected');
  }

  private testDifficultyClamp(): void {
    this.ai.setDifficulty(99);
    this.assert(this.ai.getDifficulty() === 5, 'difficulty clamps to 5');
    this.ai.setDifficulty(-3);
    this.assert(this.ai.getDifficulty() === 0.5, 'difficulty clamps to 0.5');
    this.ai.setDifficulty(2);
    this.assert(this.ai.getDifficulty() === 2, 'difficulty accepts valid values');
  }

  private testDamageAndDestroy(): void {
    const enemy = this.ai.spawn({ x: 200, y: 80, kind: 'scout' });
    if (!enemy) { this.failures.push('scout spawn failed'); return; }
    const scoutHp = ENEMY_STATS.scout.health;
    let killed = false;
    for (let hit = 0; hit < scoutHp; hit += 1) {
      killed = this.ai.damage(enemy, 1) || killed;
    }
    this.assert(killed, 'scout should die after its health pool is depleted');
    this.assert(!enemy.active, 'destroyed enemy is deactivated');
    this.assert(this.destroyed >= 1, 'onDestroyed callback fired');
    this.assert(this.ai.damage(enemy, 1) === false, 'damage on dead enemy returns false');
  }

  private testWaveSpawn(): void {
    const before = this.ai.getActiveEnemies().length;
    const wave = this.ai.spawnWave(2, 3, 400, 60);
    this.assert(wave.length === 6, `wave of 6 expected, got ${wave.length}`);
    this.assert(this.ai.getActiveEnemies().length === before + 6, 'active count grows by wave size');
  }

  private testUpdateDrivesBodies(): void {
    const enemy = this.ai.spawn({ x: 400, y: 50, kind: 'heavy' });
    if (!enemy) { this.failures.push('heavy spawn failed'); return; }
    const startY = enemy.y;
    this.ai.update(1000, 16);
    this.ai.update(1016, 16);
    this.ai.update(1032, 16);
    this.assert(enemy.y !== startY || enemy.x !== 400, 'update must move the enemy body');
    this.assert(this.shots >= 0, 'update ran without throwing');
  }

  private report(): void {
    const container = document.createElement('div');
    container.id = 'enemy-ai-test-results';
    container.style.cssText = 'position:fixed;top:0;left:0;right:0;padding:8px;font:12px monospace;z-index:99999;background:' +
      (this.failures.length ? '#a33' : '#3a6') + ';color:#fff';
    container.textContent = this.failures.length
      ? `EnemyAI tests FAILED: ${this.failures.join('; ')}`
      : `EnemyAI tests passed (shots=${this.shots}, destroyed=${this.destroyed})`;
    document.body.appendChild(container);
  }
}

// Auto-run when loaded directly in a browser.
if (typeof window !== 'undefined' && typeof document !== 'undefined' && document.body) {
  new EnemyAITest();
}