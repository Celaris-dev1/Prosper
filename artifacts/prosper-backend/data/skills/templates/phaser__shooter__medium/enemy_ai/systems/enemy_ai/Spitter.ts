import Phaser from 'phaser';
import { EnemyBase, type EnemyArchetype } from './EnemyBase';

export interface SpitterOptions {
  scene: Phaser.Scene;
  x: number;
  y: number;
  bounds: { left: number; top: number; right: number; bottom: number };
  health?: number;
  speedScale?: number;
  /** ms between shots. */
  fireIntervalMs?: number;
  /** Projectile speed in px/s. */
  projectileSpeed?: number;
  /** Called when the spitter fires; receives spawn point and velocity. */
  onSpit?: (x: number, y: number, vx: number, vy: number, source: Spitter) => void;
}

/**
 * Spitter bug: keeps a preferred range from the player, backing off when the
 * player closes in, and periodically fires an enemy projectile.
 */
export class Spitter extends EnemyBase {
  private readonly fireIntervalMs: number;
  private readonly projectileSpeed: number;
  private readonly onSpit?: (x: number, y: number, vx: number, vy: number, source: Spitter) => void;
  private nextShotAt: number;

  constructor(options: SpitterOptions) {
    super({
      scene: options.scene,
      x: options.x,
      y: options.y,
      archetype: 'spitter' as EnemyArchetype,
      bounds: options.bounds,
      health: options.health,
      speedScale: options.speedScale,
    });
    this.fireIntervalMs = Math.max(300, options.fireIntervalMs ?? 1800);
    this.projectileSpeed = Math.max(40, options.projectileSpeed ?? 220);
    this.onSpit = options.onSpit;
    this.nextShotAt = this.elapsed + Phaser.Math.Between(500, this.fireIntervalMs);
  }

  protected steer(dt: number, target: { x: number; y: number } | null): void {
    const body = this.sprite.body as Phaser.Physics.Arcade.Body | null;
    if (!target) {
      if (body) { body.velocity.x = 0; body.velocity.y = 0; }
      return;
    }
    const dx = target.x - this.x;
    const dy = target.y - this.y;
    const distance = Math.hypot(dx, dy);
    const range = this.stats.preferredRange;
    if (distance > range * 1.15) {
      // Too far: close in.
      this.seek(target.x, target.y, dt);
    } else if (distance < range * 0.8) {
      // Too close: back away along the away-vector.
      this.seek(this.x - dx, this.y - dy, dt);
    } else {
      // In the sweet spot: strafe sideways to be a harder target.
      const perpX = -dy / (distance || 1);
      const perpY = dx / (distance || 1);
      const dir = Math.sin(this.elapsed * 1.4 + this.phase) >= 0 ? 1 : -1;
      this.seek(this.x + perpX * 100 * dir, this.y + perpY * 100 * dir, dt);
    }
    // Fire while the target is within a sane engagement window.
    if (this.elapsed >= this.nextShotAt && distance < range * 2) {
      this.fire(target);
      this.nextShotAt = this.elapsed + Math.max(280, this.fireIntervalMs * Phaser.Math.FloatBetween(0.85, 1.15));
    }
  }

  private fire(target: { x: number; y: number }): void {
    if (!this.onSpit) return;
    const angle = Phaser.Math.Angle.Between(this.x, this.y, target.x, target.y);
    const vx = Math.cos(angle) * this.projectileSpeed;
    const vy = Math.sin(angle) * this.projectileSpeed;
    this.onSpit(this.x, this.y, vx, vy, this);
  }
}