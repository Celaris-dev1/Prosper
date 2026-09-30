import Phaser from 'phaser';
import { EnemyBase, type EnemyArchetype } from './EnemyBase';

export interface RunnerOptions {
  scene: Phaser.Scene;
  x: number;
  y: number;
  bounds: { left: number; top: number; right: number; bottom: number };
  health?: number;
  speedScale?: number;
  /** Lateral zigzag amplitude in pixels. */
  zigzagAmplitude?: number;
  /** Zigzag frequency in radians/second. */
  zigzagFrequency?: number;
}

/**
 * Fast runner bug: pursues the player directly with a lateral zigzag so it is
 * harder to hit. Low health, high speed.
 */
export class Runner extends EnemyBase {
  private readonly zigzagAmplitude: number;
  private readonly zigzagFrequency: number;

  constructor(options: RunnerOptions) {
    super({
      scene: options.scene,
      x: options.x,
      y: options.y,
      archetype: 'runner' as EnemyArchetype,
      bounds: options.bounds,
      health: options.health,
      speedScale: options.speedScale,
    });
    this.zigzagAmplitude = Math.max(0, options.zigzagAmplitude ?? 60);
    this.zigzagFrequency = Math.max(0.1, options.zigzagFrequency ?? 6);
  }

  protected steer(dt: number, target: { x: number; y: number } | null): void {
    if (!target) {
      const body = this.sprite.body as Phaser.Physics.Arcade.Body | null;
      if (body) { body.velocity.x = 0; body.velocity.y = 0; }
      return;
    }
    // Direct pursuit with a perpendicular zigzag offset applied to the goal.
    const dx = target.x - this.x;
    const dy = target.y - this.y;
    const len = Math.hypot(dx, dy) || 1;
    const perpX = -dy / len;
    const perpY = dx / len;
    const wobble = Math.sin(this.elapsed * this.zigzagFrequency + this.phase) * this.zigzagAmplitude;
    this.seek(target.x + perpX * wobble, target.y + perpY * wobble, dt);
    // Face roughly along travel direction.
    this.sprite.setRotation(Phaser.Math.Angle.Between(0, 0, this.sprite.body.velocity.x, this.sprite.body.velocity.y));
  }
}