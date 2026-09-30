import Phaser from 'phaser';
import { EnemyBase, type EnemyArchetype } from './EnemyBase';

export interface BeetleOptions {
  scene: Phaser.Scene;
  x: number;
  y: number;
  bounds: { left: number; top: number; right: number; bottom: number };
  health?: number;
  speedScale?: number;
  /** Damage fraction absorbed by the shell (0..0.9). */
  shellArmor?: number;
}

/**
 * Armored beetle: slow, tanky, and its shell halves incoming damage while it
 * is above the shell-break threshold; below the threshold the shell cracks
 * (armor drops) and it speeds up slightly as a trade-off.
 */
export class Beetle extends EnemyBase {
  private shellIntact = true;
  private readonly shellBreakFraction = 0.4;

  constructor(options: BeetleOptions) {
    super({
      scene: options.scene,
      x: options.x,
      y: options.y,
      archetype: 'beetle' as EnemyArchetype,
      bounds: options.bounds,
      health: options.health,
      speedScale: options.speedScale,
    });
    const armor = Phaser.Math.Clamp(options.shellArmor ?? this.stats.damageReduction, 0, 0.9);
    (this.stats as { damageReduction: number }).damageReduction = armor;
    this.sprite.setData('shellIntact', true);
  }

  applyDamage(amount: number): number {
    const taken = super.applyDamage(amount);
    // Shell cracks once health drops below the break threshold.
    if (this.shellIntact && this.health > 0
      && this.health <= this.maxHealth * this.shellBreakFraction) {
      this.shellIntact = false;
      (this.stats as { damageReduction: number }).damageReduction = 0;
      this.speed *= 1.35; // exposed beetle scuttles faster
      this.sprite.setData('shellIntact', false);
      this.sprite.setTint(0xbbbbbb); // visual crack cue
    }
    return taken;
  }

  protected steer(dt: number, target: { x: number; y: number } | null): void {
    if (!target) {
      const body = this.sprite.body as Phaser.Physics.Arcade.Body | null;
      if (body) { body.velocity.x = 0; body.velocity.y = 0; }
      return;
    }
    // Relentless straight-line advance; no fancy footwork for a tank.
    this.seek(target.x, target.y, dt);
  }
}