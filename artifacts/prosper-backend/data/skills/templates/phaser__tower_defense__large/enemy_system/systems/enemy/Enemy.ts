import Phaser from 'phaser';
import { EnemyHealth } from './health';

/** Slow effects stack multiplicatively but the total slow factor is capped. */
export const MAX_SLOW_FACTOR = 0.75; // enemy never loses more than 75% speed
export const SLOW_DURATION_MS = 1500;

export type EnemyKind = 'goblin' | 'wolf' | 'ogre' | 'boss';

export interface EnemyDefinition {
  kind: EnemyKind;
  textureKey: string;
  maxHealth: number;
  armor: number;
  speed: number; // px per second along the path
  bounty: number;
  scale?: number;
  livesCost: number; // lives lost when it breaches the keep
}

export const ENEMY_DEFINITIONS: Record<EnemyKind, EnemyDefinition> = {
  goblin: { kind: 'goblin', textureKey: 'enemy_green', maxHealth: 40, armor: 0, speed: 70, bounty: 8, scale: 0.9, livesCost: 1 },
  wolf: { kind: 'wolf', textureKey: 'enemy_grey', maxHealth: 30, armor: 0, speed: 130, bounty: 10, scale: 0.85, livesCost: 1 },
  ogre: { kind: 'ogre', textureKey: 'enemy_tank_green', maxHealth: 160, armor: 4, speed: 45, bounty: 22, scale: 1.2, livesCost: 2 },
  boss: { kind: 'boss', textureKey: 'enemy_boss', maxHealth: 900, armor: 8, speed: 32, bounty: 120, scale: 2.0, livesCost: 5 },
};

export interface EnemyEvents {
  onDeath?: (enemy: Enemy, bounty: number) => void;
  onBreach?: (enemy: Enemy, livesCost: number) => void;
}

/**
 * A single marching enemy. Owns its sprite, path progress, health and slow
 * effects. The spawner creates these; the gameplay scene ticks them.
 */
export class Enemy {
  readonly kind: EnemyKind;
  readonly def: EnemyDefinition;
  readonly sprite: Phaser.Physics.Arcade.Image;
  readonly health: EnemyHealth;

  /** Index of the waypoint this enemy is currently heading toward. */
  private targetIndex: number;
  private waypoints: Phaser.Math.Vector2[];
  private baseSpeed: number;
  private slowFactor = 0; // 0 = no slow, capped at MAX_SLOW_FACTOR
  private slowTimer = 0;
  private dead = false;
  private breached = false;
  private events: EnemyEvents;

  constructor(
    scene: Phaser.Scene,
    waypoints: Phaser.Math.Vector2[],
    def: EnemyDefinition,
    events: EnemyEvents = {},
    startOffsetPx = 0,
  ) {
    this.def = def;
    this.kind = def.kind;
    this.waypoints = waypoints.length >= 2 ? waypoints : [new Phaser.Math.Vector2(0, 0), new Phaser.Math.Vector2(100, 0)];
    this.events = events;
    this.baseSpeed = def.speed;
    this.targetIndex = 1;
    this.health = new EnemyHealth(def.maxHealth, def.armor);

    const start = this.waypoints[0];
    this.sprite = scene.physics.add.image(start.x, start.y, def.textureKey) as Phaser.Physics.Arcade.Image;
    this.sprite.setScale(def.scale ?? 1);
    this.sprite.setDepth(15);
    this.sprite.setData('enemy', this);
    this.sprite.setData('kind', def.kind);
    const body = this.sprite.body as Phaser.Physics.Arcade.Body;
    body.setSize(this.sprite.width * 0.5, this.sprite.height * 0.5, true);

    // Enemies spawned the same frame stack slightly apart along the path.
    if (startOffsetPx > 0) this.advanceAlongPath(startOffsetPx);
  }

  get isDead(): boolean { return this.dead; }
  get hasBreached(): boolean { return this.breached; }
  get x(): number { return this.sprite.x; }
  get y(): number { return this.sprite.y; }

  /** Apply a slow effect. Stacking is capped at MAX_SLOW_FACTOR total. */
  applySlow(factor: number, durationMs = SLOW_DURATION_MS): void {
    if (this.dead) return;
    const f = Phaser.Math.Clamp(factor, 0, 1);
    this.slowFactor = Math.min(this.slowFactor + f, MAX_SLOW_FACTOR);
    this.slowTimer = Math.max(this.slowTimer, durationMs);
    this.sprite.setTint(0x88ccff);
  }

  /** External damage entry point (towers call this). Returns true if killed. */
  takeDamage(amount: number): boolean {
    if (this.dead || this.breached) return false;
    const died = !this.health.applyDamage(amount);
    if (died) this.kill();
    return died;
  }

  kill(): void {
    if (this.dead) return;
    this.dead = true;
    this.sprite.setActive(false).setVisible(false);
    this.sprite.destroy();
    this.events.onDeath?.(this, this.def.bounty);
  }

  /** Frame tick. Returns 'moving' | 'breached' | 'dead'. */
  update(deltaMs: number): 'moving' | 'breached' | 'dead' {
    if (this.dead) return 'dead';
    if (this.breached) return 'breached';

    // Slow effect countdown.
    if (this.slowTimer > 0) {
      this.slowTimer -= deltaMs;
      if (this.slowTimer <= 0) {
        this.slowFactor = 0;
        this.sprite.clearTint();
      }
    }

    const speed = this.baseSpeed * (1 - this.slowFactor);
    const step = (speed * deltaMs) / 1000;
    this.advanceAlongPath(step);

    // Reached the final waypoint -> breach the keep.
    if (this.targetIndex >= this.waypoints.length) {
      this.breached = true;
      this.sprite.setActive(false).setVisible(false);
      this.sprite.destroy();
      this.events.onBreach?.(this, this.def.livesCost);
      return 'breached';
    }
    return 'moving';
  }

  /** Move up to `distance` px along the polyline path. */
  private advanceAlongPath(distance: number): void {
    let remaining = distance;
    while (remaining > 0 && this.targetIndex < this.waypoints.length) {
      const target = this.waypoints[this.targetIndex];
      const pos = new Phaser.Math.Vector2(this.sprite.x, this.sprite.y);
      const toTarget = target.clone().subtract(pos);
      const dist = toTarget.length();
      if (dist <= remaining || dist === 0) {
        this.sprite.setPosition(target.x, target.y);
        remaining -= dist;
        this.targetIndex += 1;
      } else {
        toTarget.normalize();
        this.sprite.setPosition(pos.x + toTarget.x * remaining, pos.y + toTarget.y * remaining);
        remaining = 0;
      }
    }
  }
}