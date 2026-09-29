import Phaser from 'phaser';
import type { CollectibleConfig } from './CollectibleManager';

export interface GemOptions {
  scene: Phaser.Scene;
  x: number;
  y: number;
  id: string;
  config: CollectibleConfig;
}

// A single collectible gem (rendered with the 'coin' texture). Owns its
// identifier, bob animation, and collect feedback tween.
export class Gem {
  readonly id: string;
  readonly sprite: Phaser.Physics.Arcade.Sprite;
  collected = false;

  constructor(private opts: GemOptions) {
    const cfg = opts.config;
    this.id = opts.id;
    this.sprite = opts.scene.physics.add.staticImage(opts.x, opts.y, cfg.gem.textureKey) as unknown as Phaser.Physics.Arcade.Sprite;
    this.sprite.setScale(cfg.gem.scale).setDepth(5).refreshBody();
    const body = this.sprite.body as Phaser.Physics.Arcade.StaticBody;
    body.setCircle(cfg.gem.bodyRadius, cfg.gem.bodyOffset, cfg.gem.bodyOffset);
    // Gentle idle bob so gems read as pickups.
    opts.scene.tweens.add({
      targets: this.sprite,
      y: this.sprite.y - cfg.gem.bobDistance,
      duration: cfg.gem.bobDurationMs,
      yoyo: true,
      repeat: -1,
      ease: 'Sine.inOut',
    });
  }

  // Play pickup feedback and destroy the gem. Returns the points awarded.
  collect(): number {
    if (this.collected) return 0;
    this.collected = true;
    const scene = this.opts.scene;
    const cfg = this.opts.config;
    const body = this.sprite.body as Phaser.Physics.Arcade.StaticBody;
    body.enable = false;
    scene.tweens.killTweensOf(this.sprite);
    scene.tweens.add({
      targets: this.sprite,
      y: this.sprite.y - cfg.gem.collectTween.risePixels,
      alpha: 0,
      scale: cfg.gem.collectTween.endScale,
      duration: cfg.gem.collectTween.durationMs,
      onComplete: () => this.sprite.destroy(),
    });
    return cfg.score.gemPoints;
  }

  destroy(): void {
    this.opts.scene.tweens.killTweensOf(this.sprite);
    this.sprite.destroy();
  }
}