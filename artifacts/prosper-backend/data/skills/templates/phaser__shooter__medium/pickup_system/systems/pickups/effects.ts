/**
 * Pickup collection effects: sound, particle burst, and floating text.
 * All effects are best-effort — a missing texture/audio key never throws.
 */
import Phaser from 'phaser';
import { PICKUP } from './constants';

export class PickupEffects {
  constructor(private scene: Phaser.Scene) {}

  /** Play the collection jingle if the audio key exists. */
  playSound(): void {
    try {
      if (this.scene.sound && this.scene.cache.audio.exists(PICKUP.COLLECT_SFX)) {
        this.scene.sound.play(PICKUP.COLLECT_SFX, { volume: 0.6 });
      }
    } catch {
      /* audio unavailable — ignore */
    }
  }

  /** Burst of star particles at the collection point. */
  burst(x: number, y: number): void {
    const fx = Math.max(0, Number(x));
    const fy = Math.max(0, Number(y));
    try {
      if (!this.scene.textures.exists('star_particle')) return;
      const particles = this.scene.add.particles(fx, fy, 'star_particle', {
        speed: { min: 40, max: 140 },
        lifespan: 420,
        scale: { start: 0.5, end: 0 },
        quantity: 8,
        emitting: false,
      });
      particles.setDepth(PICKUP.DEPTH + 1);
      particles.explode(8, fx, fy);
      this.scene.time.delayedCall(600, () => particles.destroy());
    } catch {
      /* particles unavailable — ignore */
    }
  }

  /** Floating "+HP" text that drifts upward and fades. */
  floatText(x: number, y: number, message = '+HP'): void {
    try {
      const text = this.scene.add.text(Math.max(0, Number(x)), Math.max(0, Number(y)), message, {
        fontFamily: 'monospace',
        fontSize: '16px',
        color: '#7CFC00',
        stroke: '#000000',
        strokeThickness: 3,
      });
      text.setOrigin(0.5).setDepth(PICKUP.DEPTH + 2);
      this.scene.tweens.add({
        targets: text,
        y: text.y - 36,
        alpha: 0,
        duration: 700,
        ease: 'Cubic.easeOut',
        onComplete: () => text.destroy(),
      });
    } catch {
      /* text unavailable — ignore */
    }
  }

  /** Full collection effect combo. */
  collect(x: number, y: number, message?: string): void {
    this.playSound();
    this.burst(x, y);
    this.floatText(x, y, message);
  }
}