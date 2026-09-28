import Phaser from 'phaser';

export type EnemyKind = 'slime' | 'bat' | 'spider' | 'boss';

export interface EnemyAIConfig {
  scene: Phaser.Scene;
  tileSize?: number;
}

interface EnemyState {
  kind: EnemyKind;
  health: number;
  maxHealth: number;
  speed: number;
  state: 'patrol' | 'chase';
  dirX: number;
  dirY: number;
  moveTimer: number;
}

const ENEMY_STATS: Record<EnemyKind, { health: number; speed: number; texture: string; scoreValue: number }> = {
  slime: { health: 2, speed: 40, texture: 'enemy_slime', scoreValue: 50 },
  bat: { health: 1, speed: 80, texture: 'enemy_bat', scoreValue: 30 },
  spider: { health: 2, speed: 60, texture: 'enemy_spider', scoreValue: 40 },
  boss: { health: 15, speed: 30, texture: 'enemy_boss', scoreValue: 500 },
};

export class EnemyAI {
  readonly group: Phaser.Physics.Arcade.Group;
  private readonly scene: Phaser.Scene;
  private readonly tileSize: number;
  private readonly states = new Map<Phaser.Physics.Arcade.Sprite, EnemyState>();
  private target: Phaser.Physics.Arcade.Sprite | null = null;
  private disposed = false;

  constructor(config: EnemyAIConfig) {
    this.scene = config.scene;
    this.tileSize = config.tileSize ?? 48;

    this.group = this.scene.physics.add.group({
      classType: Phaser.Physics.Arcade.Sprite,
      maxSize: 64,
      runChildUpdate: false,
    });
  }

  setTarget(target: Phaser.Physics.Arcade.Sprite | null): void {
    this.target = target;
  }

  spawn(x: number, y: number, kind: EnemyKind = 'slime'): Phaser.Physics.Arcade.Sprite | null {
    if (this.disposed) return null;
    const stats = ENEMY_STATS[kind];
    if (!this.scene.textures.exists(stats.texture)) return null;

    const enemy = this.group.get(x, y, stats.texture) as Phaser.Physics.Arcade.Sprite;
    if (!enemy) return null;

    enemy.setActive(true).setVisible(true);
    const enemyScale = (this.tileSize / 16) * 0.8;
    enemy.setScale(enemyScale);
    enemy.setDepth(10);
    enemy.setData('kind', kind);
    enemy.setCollideWorldBounds(true);
    (enemy.body as Phaser.Physics.Arcade.Body).setSize(this.tileSize * 0.85, this.tileSize * 0.85, true);

    const state: EnemyState = {
      kind,
      health: stats.health,
      maxHealth: stats.health,
      speed: stats.speed,
      state: 'patrol',
      dirX: Phaser.Math.Between(-1, 1),
      dirY: Phaser.Math.Between(-1, 1),
      moveTimer: 0,
    };
    this.states.set(enemy, state);
    return enemy;
  }

  spawnWave(wave: number, playerX: number, playerY: number): Phaser.Physics.Arcade.Sprite[] {
    const spawned: Phaser.Physics.Arcade.Sprite[] = [];

    let kinds: EnemyKind[] = ['slime', 'bat'];
    if (wave >= 2) kinds = ['slime', 'bat', 'spider'];
    if (wave >= 3) kinds = ['spider', 'bat', 'slime'];

    const count = 3 + wave * 2;
    for (let i = 0; i < count; i++) {
      const kind = kinds[i % kinds.length];
      const offset = 120 + Phaser.Math.Between(-40, 40);
      const angle = (i / count) * Math.PI * 2;
      const x = playerX + Math.cos(angle) * offset;
      const y = playerY + Math.sin(angle) * offset;
      const enemy = this.spawn(x, y, kind);
      if (enemy) spawned.push(enemy);
    }
    return spawned;
  }

  spawnBoss(x: number, y: number): Phaser.Physics.Arcade.Sprite | null {
    return this.spawn(x, y, 'boss');
  }

  damage(enemy: Phaser.Physics.Arcade.Sprite, amount: number = 1): boolean {
    const state = this.states.get(enemy);
    if (!state || !enemy.active) return false;
    state.health = Math.max(0, state.health - amount);

    if (state.health > 0) {
      enemy.setTint(0xffaaaa);
      this.scene.time.delayedCall(80, () => enemy.clearTint());
      return false;
    }

    // Death effect
    const effect = this.scene.add.image(enemy.x, enemy.y, 'explosion').setDepth(11);
    effect.setScale(this.tileSize / 16);
    this.scene.tweens.add({
      targets: effect,
      alpha: 0,
      scale: (this.tileSize / 16) * 1.5,
      duration: 300,
      onComplete: () => effect.destroy(),
    });

    this.group.remove(enemy, true, true);
    this.states.delete(enemy);
    return true;
  }

  getAlive(): Phaser.Physics.Arcade.Sprite[] {
    return [...this.states.keys()].filter((e) => e.active);
  }

  update(time: number, delta: number): void {
    if (this.disposed) return;
    const dt = Math.min(delta / 1000, 0.05);

    for (const [enemy, state] of this.states) {
      if (!enemy.active || !enemy.body) continue;

      const stats = ENEMY_STATS[state.kind];
      state.moveTimer -= dt * 1000;

      const target = this.target;
      if (target && target.active) {
        const dist = Phaser.Math.Distance.Between(enemy.x, enemy.y, target.x, target.y);
        const aggroRange = state.kind === 'boss' ? 250 : 160;

        if (dist < aggroRange) {
          state.state = 'chase';
          const angle = Phaser.Math.Angle.Between(enemy.x, enemy.y, target.x, target.y);
          enemy.setVelocity(Math.cos(angle) * state.speed, Math.sin(angle) * state.speed);
        } else {
          state.state = 'patrol';
          if (state.moveTimer <= 0) {
            state.dirX = Phaser.Math.Between(-1, 1);
            state.dirY = Phaser.Math.Between(-1, 1);
            state.moveTimer = 800;
          }
          const len = Math.sqrt(state.dirX * state.dirX + state.dirY * state.dirY);
          if (len > 0) {
            enemy.setVelocity(state.dirX / len * state.speed, state.dirY / len * state.speed);
          } else {
            enemy.setVelocity(0, 0);
          }
        }
      } else {
        if (state.moveTimer <= 0) {
          state.dirX = Phaser.Math.Between(-1, 1);
          state.dirY = Phaser.Math.Between(-1, 1);
          state.moveTimer = 1000;
        }
        const len = Math.sqrt(state.dirX * state.dirX + state.dirY * state.dirY);
        if (len > 0) {
          enemy.setVelocity(state.dirX / len * state.speed, state.dirY / len * state.speed);
        }
      }
    }
  }

  destroy(): void {
    if (this.disposed) return;
    this.disposed = true;
    this.states.clear();
    this.group.destroy(true);
  }
}
