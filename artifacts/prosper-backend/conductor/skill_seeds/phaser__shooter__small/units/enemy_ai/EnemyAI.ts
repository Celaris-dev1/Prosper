import Phaser from 'phaser';

export type EnemyKind = 'fighter' | 'scout' | 'heavy' | 'ufo';

export interface EnemyAIOptions {
  width: number;
  height: number;
  maxEnemies?: number;
  baseFireIntervalMs?: number;
  onShoot?: (enemy: Phaser.Physics.Arcade.Image, target: Phaser.GameObjects.GameObject) => void;
  onDestroyed?: (enemy: Phaser.Physics.Arcade.Image) => void;
}

export interface EnemySpawn {
  x: number;
  y: number;
  kind?: EnemyKind;
  health?: number;
}

interface EnemyState {
  kind: EnemyKind;
  health: number;
  maxHealth: number;
  patrolOriginX: number;
  patrolOriginY: number;
  phase: number;
  nextShotAt: number;
  aggro: boolean;
}

const ENEMY_STATS: Record<EnemyKind, { health: number; speed: number; aggroRadius: number; fireScale: number }> = {
  fighter: { health: 2, speed: 52, aggroRadius: 250, fireScale: 1 },
  scout: { health: 1, speed: 92, aggroRadius: 320, fireScale: 0.78 },
  heavy: { health: 5, speed: 34, aggroRadius: 210, fireScale: 1.35 },
  ufo: { health: 12, speed: 68, aggroRadius: 420, fireScale: 0.68 },
};

const TEXTURE_BY_KIND: Record<EnemyKind, string> = {
  fighter: 'enemy_fighter',
  scout: 'enemy_scout',
  heavy: 'enemy_heavy',
  ufo: 'enemy_ufo',
};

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
    if (!Number.isFinite(options.width) || options.width <= 0 || !Number.isFinite(options.height) || options.height <= 0) {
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
    this.difficulty = Phaser.Math.Clamp(Number.isFinite(level) ? level : 1, 0.5, 5);
  }

  spawn(spawn: EnemySpawn): Phaser.Physics.Arcade.Image | null {
    if (this.disposed || !Number.isFinite(spawn.x) || !Number.isFinite(spawn.y)) return null;
    const kind = spawn.kind ?? 'fighter';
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
    enemy.body.enable = true;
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

  update(time: number, delta: number): void {
    if (this.disposed) return;
    this.elapsed = Math.max(this.elapsed, Number.isFinite(time) ? time : this.elapsed);
    const dt = Phaser.Math.Clamp(Number.isFinite(delta) ? delta / 1000 : 0, 0, 0.05);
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
        // Approach the target's horizontal lane, then strafe while maintaining firing distance.
        destinationX = Phaser.Math.Clamp(targetPoint.x + Math.sin(state.phase * 1.7) * 86, 28, this.options.width - 28);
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

      if (enemy.y > this.options.height + 100 || enemy.x < -120 || enemy.x > this.options.width + 120) {
        this.release(enemy);
      }
    }
  }

  damage(enemy: Phaser.Physics.Arcade.Image, amount = 1): boolean {
    const state = this.states.get(enemy);
    if (!state || !enemy.active || !Number.isFinite(amount) || amount <= 0) return false;
    state.health = Math.max(0, state.health - Math.floor(amount));
    enemy.setData('health', state.health);
    if (state.health > 0) {
      enemy.setTint(0xffffff);
      this.scene.time.delayedCall(70, () => {
        if (enemy.active) enemy.clearTint();
      });
      return false;
    }

    this.options.onDestroyed?.(enemy);
    this.release(enemy);
    return true;
  }

  getEnemies(): Phaser.Physics.Arcade.Image[] {
    return [...this.states.keys()].filter((enemy) => enemy.active);
  }

  destroy(): void {
    if (this.disposed) return;
    this.disposed = true;
    this.states.clear();
    this.pool.clear(true, true);
    this.pool.destroy(true);
  }

  private getTargetPoint(): { x: number; y: number } | null {
    if (!this.target || !this.target.active) return null;
    const point = this.target as Phaser.GameObjects.GameObject & { x?: number; y?: number };
    return Number.isFinite(point.x) && Number.isFinite(point.y) ? { x: point.x as number, y: point.y as number } : null;
  }

  private release(enemy: Phaser.Physics.Arcade.Image): void {
    this.states.delete(enemy);
    enemy.setVelocity(0, 0);
    enemy.disableBody(true, true);
  }
}