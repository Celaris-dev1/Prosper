import Phaser from 'phaser';

/**
 * ScreenShake: camera shake on enemy attacks, with accessibility support —
 * reduced-motion mode disables all shake (calls become no-ops).
 */
export class ScreenShake {
  private scene: Phaser.Scene;
  private reducedMotion: boolean;
  private baseDuration = 220;
  private baseIntensity = 0.008;

  constructor(scene: Phaser.Scene, reducedMotion = false) {
    this.scene = scene;
    this.reducedMotion = reducedMotion;
  }

  setReducedMotion(reduced: boolean): void {
    this.reducedMotion = reduced;
    if (reduced) this.stop();
  }

  isReducedMotion(): boolean { return this.reducedMotion; }

  /**
   * Trigger a shake scaled by intensity (1 = normal enemy attack).
   * No-op when reduced motion is enabled or the camera is missing.
   */
  kick(intensity = 1): void {
    if (this.reducedMotion) return;
    const cam = this.scene.cameras.main;
    if (!cam) return;
    const i = Phaser.Math.Clamp(intensity, 0, 4);
    cam.shake(
      this.baseDuration * (0.6 + 0.4 * i),
      this.baseIntensity * i,
      true,
    );
  }

  /** Heavy shake, e.g. boss attacks. */
  kickHeavy(): void { this.kick(2); }

  /** Light nudge, e.g. card impacts. */
  kickLight(): void { this.kick(0.4); }

  stop(): void {
    this.scene.cameras.main?.shakeEffect.reset();
  }
}