import Phaser from 'phaser';

/** Archetype identifiers for the three alien bug types. */
export type EnemyArchetype = 'runner' | 'spitter' | 'beetle';

/** Per-archetype tuning stats. */
export interface EnemyStats {
  health: number;
  speed: number;
  damage: number;
  /** Fraction of incoming damage absorbed by armor (beetle shell). */
  damageReduction: number;
  /** Preferred distance to the player (spitters keep range). */
  preferredRange: number;
  texture: string;
}

export const ENEMY_STATS: Record<EnemyArchetype, EnemyStats> = {
  runner: {
    health: 2,
    speed: 170,
    damage: 8,
    damageReduction: 0,
    preferredRange: 0,
    texture: 'enemy_scout',
  },
  spitter: {
    health: 3,
    speed: 80,
    damage: 10,
    damageReduction: 0,
    preferredRange: 260,
    texture: 'enemy_fighter',
  },
  beetle: {
    health: 10,
    speed: 45,
    damage: 15,
    damageReduction: 0.5,
    preferredRange: 0,
    texture: 'enemy_heavy',
  },
};

export interface EnemyBaseOptions {
  scene: Phaser.Scene;
  x: number;
  y: number;
  archetype: EnemyArchetype;
  /** Arena bounds used for out-of-bounds culling. */
  bounds: { left: number; top: number; right: number; bottom: number };
  /** Margin beyond bounds before an enemy is culled. */
  cullMargin?: number;
  health?: number;
  speedScale?: number;
}

/**
 * Base class for all enemy bugs. Owns the physics sprite, health, damage
 * application (with armor reduction), out-of-bounds culling, and a steering
 * hook that subclasses implement per archetype.
 */
export class EnemyBase {
  readonly scene: Phaser.Scene;
  readonly sprite: Phaser.Physics.Arcade.Image;
  readonly archetype: EnemyArchetype;
  readonly stats: EnemyStats;
  protected readonly bounds: { left: number; top: number; right: number; bottom: number };
  protected readonly cullMargin: number;
  protected health: number;
  protected maxHealth: number;
  protected speed: number;
  protected elapsed = 0;
  protected phase: number;
  protected dead = false;

  constructor(options: EnemyBaseOptions) {
    const { scene, x, y, archetype } = options;
    if (!Number.isFinite(x) || !Number.isFinite(y)) {
      throw new RangeError(`EnemyBase requires finite spawn coordinates, got (${x}, ${y}).`);
    }
    if (!options.bounds || !Number.isFinite(options.bounds.left) || !Number.isFinite(options.bounds.top)
      || !Number.isFinite(options.bounds.right) || !Number.isFinite(options.bounds.bottom)
      || options.bounds.right <= options.bounds.left || options.bounds.bottom <= options.bounds.top) {
      throw new RangeError('EnemyBase requires a valid positive-size bounds rectangle.');
    }
    this.scene = scene;
    this.archetype = archetype;
    this.stats = ENEMY_STATS[archetype];
    this.bounds = options.bounds;
    this.cullMargin = Math.max(32, options.cullMargin ?? 96);
    this.maxHealth = Math.max(1, Math.floor(options.health ?? this.stats.health));
    this.health = this.maxHealth;
    this.speed = this.stats.speed * (Number.isFinite(options.speedScale) && (options.speedScale as number) > 0
      ? (options.speedScale as number)
      : 1);
    this.phase = Math.random() * Math.PI * 2;

    const texture = this.stats.texture;
    if (!scene.textures.exists(texture)) {
      throw new Error(`Enemy texture "${texture}" is not loaded.`);
    }
    this.sprite = scene.physics.add.image(x, y, texture) as Phaser.Physics.Arcade.Image;
    this.sprite.setDepth(10);
    this.sprite.setData('enemy', this);
    this.sprite.setData('archetype', archetype);
    this.sprite.setData('health', this.health);
    this.sprite.setData('maxHealth', this.maxHealth);
    this.sprite.setCollideWorldBounds(false);
  }

  get x(): number { return this.sprite.x; }
  get y(): number { return this.sprite.y; }
  get isDead(): boolean { return this.dead; }
  get hp(): number { return this.health; }

  /** Apply damage; returns actual damage taken after armor reduction. */
  applyDamage(amount: number): number {
    if (this.dead || !Number.isFinite(amount) || amount <= 0) return 0;
    const reduced = amount * (1 - this.stats.damageReduction);
    this.health = Math.max(0, this.health - reduced);
    this.sprite.setData('health', this.health);
    if (this.health <= 0) this.kill();
    return reduced;
  }

  kill(): void {
    if (this.dead) return;
    this.dead = true;
    this.sprite.setData('health', 0);
    const body = this.sprite.body as Phaser.Physics.Arcade.Body | null;
    if (body) body.enable = false;
    this.sprite.setActive(false).setVisible(false);
    this.sprite.destroy();
  }

  /** Cull enemies that escaped far outside the arena. */
  protected cullIfOutOfBounds(): boolean {
    const m = this.cullMargin;
    if (this.x < this.bounds.left - m || this.x > this.bounds.right + m
      || this.y < this.bounds.top - m || this.y > this.bounds.bottom + m) {
      this.kill();
      return true;
    }
    return false;
  }

  /** Steer toward a point at this enemy's max speed. */
  protected seek(targetX: number, targetY: number, dt: number): void {
    if (!Number.isFinite(targetX) || !Number.isFinite(targetY)) return;
    const dx = targetX - this.x;
    const dy = targetY - this.y;
    const len = Math.hypot(dx, dy);
    const body = this.sprite.body as Phaser.Physics.Arcade.Body | null;
    if (!body) return;
    if (len < 1) {
      body.velocity.x = 0;
      body.velocity.y = 0;
      return;
    }
    const desired = new Phaser.Math.Vector2(dx / len, dy / len).setLength(this.speed);
    const t = Math.min(1, dt * 6);
    body.velocity.x = Phaser.Math.Linear(body.velocity.x, desired.x, t);
    body.velocity.y = Phaser.Math.Linear(body.velocity.y, desired.y, t);
  }

  /** Per-frame update. Subclasses override `steer`. */
  update(time: number, delta: number, target: { x: number; y: number } | null): void {
    if (this.dead || !this.sprite.active) return;
    const dt = Phaser.Math.Clamp(Number.isFinite(delta) ? delta / 1000 : 0, 0, 0.05);
    this.elapsed += dt;
    if (this.cullIfOutOfBounds()) return;
    this.steer(dt, target);
  }

  /** Archetype-specific movement; default is direct pursuit. */
  protected steer(dt: number, target: { x: number; y: number } | null): void {
    if (!target) {
      const body = this.sprite.body as Phaser.Physics.Arcade.Body | null;
      if (body) { body.velocity.x = 0; body.velocity.y = 0; }
      return;
    }
    this.seek(target.x, target.y, dt);
  }
}