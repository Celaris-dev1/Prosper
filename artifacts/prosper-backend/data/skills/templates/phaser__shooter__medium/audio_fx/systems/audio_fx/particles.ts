import Phaser from 'phaser';
import { FX_DEFAULTS, clampFinite } from './constants';
import { ParticlePool } from './pools';

export interface BurstOptions {
  x: number;
  y: number;
  count?: number;
  speedMin?: number;
  speedMax?: number;
  scale?: number;
  lifespanMs?: number;
  tint?: number;
}

/**
 * ParticleFX — particle bursts and death explosions built on a capped
 * ParticlePool. Uses the loaded 'explosion' and 'star_particle' textures;
 * silently no-ops if textures are missing (never generates stand-ins).
 */
export class ParticleFX {
  private readonly scene: Phaser.Scene;
  private readonly explosionPool: ParticlePool;
  private readonly sparkPool: ParticlePool;
  private readonly defaultLifespan: number;

  constructor(scene: Phaser.Scene, capacity = FX_DEFAULTS.MAX_PARTICLES) {
    this.scene = scene;
    const cap = Math.max(32, Math.floor(capacity));
    this.explosionPool = new ParticlePool(scene, 'explosion', Math.floor(cap * 0.6));
    this.sparkPool = new ParticlePool(scene, 'star_particle', Math.floor(cap * 0.4));
    this.defaultLifespan = 450;
  }

  get liveParticles(): number {
    return this.explosionPool.live + this.sparkPool.live;
  }

  /** Generic radial burst. Pool-capped: extra requests are dropped safely. */
  burst(opts: BurstOptions): void {
    const x = Number(opts.x);
    const y = Number(opts.y);
    if (!Number.isFinite(x) || !Number.isFinite(y)) return;
    const count = clampFinite(opts.count ?? 10, 1, 60);
    const speedMin = clampFinite(opts.speedMin ?? 40, 0, 800);
    const speedMax = clampFinite(opts.speedMax ?? 180, speedMin, 900);
    const scale = clampFinite(opts.scale ?? 0.6, 0.1, 4);
    const lifespan = clampFinite(opts.lifespanMs ?? this.defaultLifespan, 60, 2000);

    for (let i = 0; i < count; i++) {
      const p = this.sparkPool.acquire();
      if (!p) return; // pool exhausted — drop the rest (spam-safe)
      const angle = Math.random() * Math.PI * 2;
      const speed = speedMin + Math.random() * (speedMax - speedMin);
      p.setPosition(x, y)
        .setScale(scale * (0.5 + Math.random() * 0.7))
        .setAlpha(1)
        .setTint(opts.tint ?? 0xffffff)
        .setDepth(6);
      this.scene.tweens.add({
        targets: p,
        x: x + Math.cos(angle) * speed * (lifespan / 1000),
        y: y + Math.sin(angle) * speed * (lifespan / 1000),
        alpha: 0,
        angle: Math.random() * 360,
        duration: lifespan * (0.7 + Math.random() * 0.6),
        ease: 'Quad.easeOut',
        onComplete: () => this.sparkPool.release(p),
      });
    }
  }

  /** Death explosion: expanding puff + sparks. */
  explode(x: number, y: number, big = false): void {
    const px = Number(x);
    const py = Number(y);
    if (!Number.isFinite(px) || !Number.isFinite(py)) return;
    const puffs = big ? FX_DEFAULTS.BIG_EXPLOSION_PARTICLES : FX_DEFAULTS.EXPLOSION_PARTICLES;

    for (let i = 0; i < puffs; i++) {
      const p = this.explosionPool.acquire();
      if (!p) break; // cap reached — remaining puffs dropped
      const angle = Math.random() * Math.PI * 2;
      const dist = (big ? 34 : 16) + Math.random() * (big ? 46 : 22);
      const startScale = (big ? 1.4 : 0.8) * (0.6 + Math.random() * 0.6);
      p.setPosition(px, py)
        .setScale(startScale * 0.4)
        .setAlpha(1)
        .setTint(0xffffff)
        .setDepth(6)
        .setAngle(Math.random() * 360);
      this.scene.tweens.add({
        targets: p,
        x: px + Math.cos(angle) * dist,
        y: py + Math.sin(angle) * dist,
        scale: startScale,
        alpha: 0,
        duration: 320 + Math.random() * 260,
        ease: 'Cubic.easeOut',
        onComplete: () => this.explosionPool.release(p),
      });
    }
    this.burst({
      x: px,
      y: py,
      count: big ? 16 : 8,
      speedMin: 60,
      speedMax: big ? 260 : 180,
      scale: 0.5,
      lifespanMs: 500,
    });
  }

  /** Small impact spark where a shot lands. */
  impact(x: number, y: number): void {
    this.burst({ x, y, count: 5, speedMin: 30, speedMax: 110, scale: 0.4, lifespanMs: 260 });
  }

  /** Pickup sparkle trail. */
  sparkle(x: number, y: number, tint = 0xffd700): void {
    this.burst({ x, y, count: 8, speedMin: 20, speedMax: 90, scale: 0.45, lifespanMs: 420, tint });
  }

  /** Return every particle to the pools (scene shutdown / pause cleanup). */
  clear(): void {
    this.explosionPool.releaseAll();
    this.sparkPool.releaseAll();
  }

  destroy(): void {
    this.explosionPool.destroy();
    this.sparkPool.destroy();
  }
}