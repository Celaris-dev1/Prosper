import Phaser from 'phaser';
import { FX_DEFAULTS, clampFinite } from './constants';

export interface ShakeOptions {
  intensity?: number;
  durationMs?: number;
}

/**
 * ScreenShake — wraps Phaser camera shake with queue coalescing so that
 * many simultaneous explosions produce one bounded shake, not a stack
 * of ever-growing offsets. Muted while the game is paused.
 */
export class ScreenShake {
  private readonly scene: Phaser.Scene;
  private paused = false;
  private pending: ShakeOptions | null = null;
  private lastShakeAt = -Infinity;
  private readonly minGapMs: number;

  constructor(scene: Phaser.Scene, minGapMs = 60) {
    this.scene = scene;
    this.minGapMs = clampFinite(minGapMs, 0, 1000);
  }

  setPaused(paused: boolean): void {
    this.paused = !!paused;
  }

  isPaused(): boolean {
    return this.paused;
  }

  /**
   * Request a shake. If a shake happened very recently, coalesce into it
   * (take the stronger intensity) instead of stacking camera effects.
   */
  shake(opts: ShakeOptions = {}): void {
    if (this.paused || !this.scene.cameras?.main) return;
    const intensity = clampFinite(
      opts.intensity ?? FX_DEFAULTS.SHAKE_INTENSITY,
      0,
      0.05,
    );
    const duration = clampFinite(
      opts.durationMs ?? FX_DEFAULTS.SHAKE_DURATION_MS,
      0,
      600,
    );
    if (intensity <= 0 || duration <= 0) return;

    const now = this.scene.time.now;
    if (now - this.lastShakeAt < this.minGapMs) {
      // Coalesce: keep the strongest request for the next window.
      const pending = this.pending;
      this.pending = {
        intensity: Math.max(intensity, pending?.intensity ?? 0),
        durationMs: Math.max(duration, pending?.durationMs ?? 0),
      };
      return;
    }
    this.lastShakeAt = now;
    this.scene.cameras.main.shake(duration, intensity);
  }

  /** Called every frame to flush a coalesced shake once the gap elapses. */
  update(): void {
    if (this.paused || !this.pending) return;
    const now = this.scene.time.now;
    if (now - this.lastShakeAt < this.minGapMs) return;
    const { intensity, durationMs } = this.pending;
    this.pending = null;
    this.lastShakeAt = now;
    if (this.scene.cameras?.main && intensity > 0 && durationMs > 0) {
      this.scene.cameras.main.shake(durationMs, intensity);
    }
  }

  destroy(): void {
    this.pending = null;
  }
}