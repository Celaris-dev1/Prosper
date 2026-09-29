import Phaser from 'phaser';
import {
  EnemyKind,
  EnemyAIOptions,
  EnemySpawn,
  EnemyState,
  ENEMY_STATS,
  TEXTURE_BY_KIND,
  clampFinite,
} from './EnemyTypes';

/**
 * EnemyAI — patrol, aggro radius, steering "pathfinding", attack patterns,
 * difficulty scaling, and pooled enemy management for Void Runner.
 */
export class EnemyAI {
  private readonly scene: Phaser.Scene;
  private readonly options: Required<Pick<EnemyAIOptions, 'width' | 'height' | 'maxEnemies' | 'baseFireIntervalMs'>> & EnemyAIOptions;
  private readonly pool: Phaser.Physics.Arcade.Group;
  private readonly states = new Map<Phaser.Physics.Arcade.Image, EnemyState>();
  private target: Phaser.GameObjects.GameObject | null = null;
  private difficulty = 1;
  private elapsed = 0;
  private disposed = false;

  constructor(scene: Phaser.Scene, options: EnemyAIOptions) {
    if (!Number.isFinite(options.width) || options.width <= 0 ||
        !Number.isFinite(options.height) || options.height <= 0) {
      throw new RangeError('EnemyAI requires positive finite world dimensions.');
    }
    this.scene = scene;
    this.options = {
      ...options,
      width: options.width,
      height: options.height,
      maxEnemies: Math.max(1, Math.floor(options.maxEnemies ?? 48)),
      baseFireIntervalMs: Math.max(250, options.baseFireIntervalMs ?? 1500),
    };
    this.pool = scene.physics.add.group({
      classType: Phaser.Physics.Arcade.Image,
      maxSize: this.options.maxEnemies,
      runChildUpdate: false,
    });
  }

  setTarget(target: Phaser.GameObjects.GameObject | null): void {
    this.target = target;
  }

  setDifficulty(level: number): void {
    this.difficulty = clampFinite(level, 0.5, 5, 1);
  }

  getDifficulty(): number {
    return this.difficulty;
  }

  getGroup(): Phaser.Physics.Arcade.Group {
    return this.pool;
  }

  getActiveEnemies(): Phaser.Physics.Arcade.Image[] {
    const alive: Phaser.Physics.Arcade.Image[] = [];
    this.states.forEach((state, enemy) => {
      if (enemy.active && state.health > 0) alive.push(enemy);
    });
    return alive;
  }

  getEnemyKind(enemy: Phaser.Physics.Arcade.Image): EnemyKind | null {
    const state = this.states.get(enemy);
    return state ? state.kind : null;
  }

  spawn(spawn: EnemySpawn): Phaser.Physics.Arcade.Image | null {
    if (this.disposed || !Number.isFinite(spawn.x) || !Number.isFinite(spawn.y)) return null;
    const kind: EnemyKind = spawn.kind ?? 'fighter';
    const texture = TEXTURE_BY_KIND[kind];
    if (!this.scene.textures.exists(texture)) {
      throw new Error(`Enemy texture "${texture}" is not loaded.`);
    }

    const enemy = this.pool.get(spawn.x, spawn.y, texture) as Phaser.Physics.Arcade.Image | null;
    if (!enemy) return null;

    const stats = ENEMY_STATS[kind];
    const health = Math.max(1, Math.floor(spawn.health ?? stats.health));
    enemy.setActive(true).setVisible(true).setPosition(spawn.x, spawn.y);
    enemy.setDepth(10);
    enemy.setData('kind', kind);
    enemy.setData('health', health);
    enemy.setVelocity(0, 0);
    enemy.setCollideWorldBounds(false);
    if (enemy.body) enemy.body.enable = true;
    this.states.set(enemy, {
      kind,
      health,
      maxHealth: health,
      patrolOriginX: spawn.x,
      patrolOriginY: spawn.y,
      phase: Math.random() * Math.PI * 2,
      nextShotAt: this.elapsed + Phaser.Math.Between(400, this.options.baseFireIntervalMs),
      aggro: false,
    });
    return enemy;
  }

  spawnWave(rows: number, columns: number, startX: number, startY: number, spacingX = 92, spacingY = 78): Phaser.Physics.Arcade.Image[] {
    const spawned: Phaser.Physics.Arcade.Image[] = [];
    const rowCount = Phaser.Math.Clamp(Math.floor(rows), 1, 8);
    const columnCount = Phaser.Math.Clamp(Math.floor(columns), 1, this.options.maxEnemies);
    const kinds: EnemyKind[] = ['fighter', 'scout', 'fighter', 'heavy'];
    for (let row = 0; row < rowCount; row += 1) {
      for (let column = 0; column < columnCount; column += 1) {
        const kind = kinds[(row + column) % kinds.length];
        const enemy = this.spawn({
          x: startX + (column - (columnCount - 1) / 2) * spacingX,
          y: startY + row * spacingY,
          kind,
        });
        if (enemy) spawned.push(enemy);
      }
    }
    return spawned;
  }

  damage(enemy: Phaser.Physics.Arcade.Image, amount: number): boolean {
    const state = this.states.get(enemy);
    if (!state || !enemy.active || !Number.isFinite(amount) || amount <= 0) return false;
    state.health -= Math.floor(amount);
    enemy.setData('health', state.health);
    if (state.health <= 0) {
      this.destroy(enemy);
      return true;
    }
    return false;
  }

  destroy(enemy: Phaser.Physics.Arcade.Image): void {
    const state = this.states.get(enemy);
    if (!state) return;
    this.states.delete(enemy);
    enemy.setData('health', 0);
    if (enemy.body) enemy.body.enable = false;
    enemy.setActive(false).setVisible(false);
    this.pool.killAndHide(enemy);
    this.options.onDestroyed?.(enemy);
  }

  update(time: number, delta: number): void {
    if (this.disposed) return;
    this.elapsed = Math.max(this.elapsed, Number.isFinite(time) ? time : this.elapsed);
    const dt = clampFinite(delta / 1000, 0, 0.05, 0);
    const targetPoint = this.getTargetPoint();

    for (const [enemy, state] of this.states) {
      if (!enemy.active || !enemy.body) {
        this.states.delete(enemy);
        continue;
      }
      const stats = ENEMY_STATS[state.kind];
      const dx = targetPoint ? targetPoint.x - enemy.x : 0;
      const dy = targetPoint ? targetPoint.y - enemy.y : 0;
      const distance = targetPoint ? Math.hypot(dx, dy) : Infinity;
      state.aggro = distance <= stats.aggroRadius * Math.sqrt(this.difficulty);

      state.phase += dt * (state.aggro ? 1.8 : 1.1);
      const patrolX = state.patrolOriginX + Math.sin(state.phase) * (state.kind === 'scout' ? 78 : 48);
      const patrolY = state.patrolOriginY + Math.sin(state.phase * 0.63) * 16;
      let destinationX = patrolX;
      let destinationY = patrolY;

      if (state.aggro && targetPoint) {
        // Approach the target's horizontal lane, then strafe while keeping firing distance.
        destinationX = Phaser.Math.Clamp(
          targetPoint.x + Math.sin(state.phase * 1.7) * 86,
          28,
          this.options.width - 28,
        );
        destinationY = Math.min(state.patrolOriginY + 42, targetPoint.y - 150);
      }

      const maxSpeed = stats.speed * this.difficulty;
      const desiredVelocity = new Phaser.Math.Vector2(destinationX - enemy.x, destinationY - enemy.y);
      if (desiredVelocity.length() > 1) desiredVelocity.setLength(maxSpeed);
      else desiredVelocity.set(0, 0);
      const body = enemy.body as Phaser.Physics.Arcade.Body;
      body.velocity.x = Phaser.Math.Linear(body.velocity.x, desiredVelocity.x, Math.min(1, dt * 3.5));
      body.velocity.y = Phaser.Math.Linear(body.velocity.y, desiredVelocity.y, Math.min(1, dt * 3.5));

      if (state.aggro && targetPoint && this.elapsed >= state.nextShotAt) {
        this.options.onShoot?.(enemy, this.target as Phaser.GameObjects.GameObject);
        const interval = this.options.baseFireIntervalMs * stats.fireScale / this.difficulty;
        state.nextShotAt = this.elapsed + Math.max(280, interval * Phaser.Math.FloatBetween(0.82, 1.18));
      }
    }
  }

  private getTargetPoint(): Phaser.Math.Vector2 | null {
    const target = this.target as Phaser.GameObjects.Sprite | null;
    if (!target || !target.active) return null;
    return new Phaser.Math.Vector2(target.x, target.y);
  }

  dispose(): void {
    if (this.disposed) return;
    this.disposed = true;
    for (const enemy of Array.from(this.states.keys())) {
      this.destroy(enemy);
    }
    this.states.clear();
    this.target = null;
  }
}