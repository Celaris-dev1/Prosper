import Phaser from 'phaser';
import { FX_DEFAULTS, clampFinite } from './constants';

/**
 * ParticlePool — a fixed-capacity pool of reusable sprite particles.
 * Guarantees a hard cap on live particles even when many explosions
 * fire in the same frame (edge case: simultaneous mass deaths).
 */
export class ParticlePool {
  private readonly scene: Phaser.Scene;
  private readonly members: Phaser.GameObjects.Image[] = [];
  private free: Phaser.GameObjects.Image[] = [];
  private liveCount = 0;

  constructor(scene: Phaser.Scene, textureKey: string, capacity = FX_DEFAULTS.MAX_PARTICLES) {
    this.scene = scene;
    const cap = Math.max(16, Math.floor(capacity));
    for (let i = 0; i < cap; i++) {
      const img = scene.add.image(0, 0, textureKey);
      img.setVisible(false).setActive(false).setDepth(6);
      this.members.push(img);
      this.free.push(img);
    }
  }

  get size(): number {
    return this.members.length;
  }

  get live(): number {
    return this.liveCount;
  }

  /** Acquire a particle, or null when the pool is exhausted (spam-safe). */
  acquire(): Phaser.GameObjects.Image | null {
    const p = this.free.pop() ?? null;
    if (!p) return null;
    p.setActive(true).setVisible(true);
    p.setScale(1).setAlpha(1).setAngle(0);
    this.liveCount++;
    return p;
  }

  /** Return a particle to the pool. Safe to call twice. */
  release(p: Phaser.GameObjects.Image): void {
    if (!p || !this.members.includes(p)) return;
    if (!p.active) return;
    p.setActive(false).setVisible(false);
    p.setPosition(-9999, -9999);
    this.liveCount = Math.max(0, this.liveCount - 1);
    this.free.push(p);
  }

  /** Kill-switch: return everything to the pool (used on scene shutdown). */
  releaseAll(): void {
    for (const p of this.members) {
      if (p.active) {
        p.setActive(false).setVisible(false);
        p.setPosition(-9999, -9999);
      }
    }
    this.free = this.members.slice();
    this.liveCount = 0;
  }

  destroy(): void {
    for (const p of this.members) p.destroy();
    this.members.length = 0;
    this.free.length = 0;
    this.liveCount = 0;
  }
}

/**
 * MuzzleFlashPool — short-lived flash sprites at fire points.
 * Uses the loaded 'laser_hit' texture (never a generated shape).
 */
export class MuzzleFlashPool {
  private readonly scene: Phaser.Scene;
  private readonly pool: ParticlePool;
  private readonly lifetime: number;

  constructor(scene: Phaser.Scene, capacity = 24, lifetime = FX_DEFAULTS.MUZZLE_LIFETIME_MS) {
    this.scene = scene;
    this.pool = new ParticlePool(scene, 'laser_hit', capacity);
    this.lifetime = clampFinite(lifetime, 30, 500);
  }

  /** Spawn a flash at (x, y); silently no-ops when the pool is dry. */
  flash(x: number, y: number, scale = 1): void {
    const p = this.pool.acquire();
    if (!p) return;
    p.setPosition(x, y)
      .setScale(clampFinite(scale, 0.3, 3) * 0.5)
      .setAlpha(0.9)
      .setDepth(7);
    this.scene.time.delayedCall(this.lifetime, () => {
      this.pool.release(p);
    });
  }

  destroy(): void {
    this.pool.destroy();
  }
}