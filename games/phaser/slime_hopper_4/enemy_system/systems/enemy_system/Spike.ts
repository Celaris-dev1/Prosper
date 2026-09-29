import Phaser from 'phaser';

export interface SpikeConfig {
  x: number;
  y: number;
  scale?: number;
}

/**
 * A static spike hazard tile. Hurts the player on any overlap.
 * Created through the physics static factory so it has a real body.
 */
export class Spike {
  readonly sprite: Phaser.Physics.Arcade.Sprite;

  constructor(scene: Phaser.Scene, cfg: SpikeConfig) {
    const scale = typeof cfg.scale === 'number' && cfg.scale > 0 ? cfg.scale : 1;
    this.sprite = scene.physics.add.staticSprite(cfg.x, cfg.y, 'spikes') as Phaser.Physics.Arcade.Sprite;
    this.sprite.setScale(scale).setDepth(6).refreshBody();
    // Slightly forgiving hitbox: only the upper part of the tile hurts.
    const body = this.sprite.body as Phaser.Physics.Arcade.StaticBody;
    body.setSize(Math.floor(48 * scale), Math.floor(28 * scale));
    body.updateFromGameObject();
  }

  destroy(): void {
    if (this.sprite.active) this.sprite.destroy();
  }
}