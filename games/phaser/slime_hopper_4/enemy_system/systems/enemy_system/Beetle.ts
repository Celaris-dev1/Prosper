import Phaser from 'phaser';

export interface BeetleConfig {
  x: number;
  y: number;
  minX: number;
  maxX: number;
  speed?: number;
  scale?: number;
}

const DEFAULTS = { speed: 80, scale: 0.8 };

/**
 * A patrolling beetle enemy. Walks between minX/maxX, flips at the edges,
 * and can be stomped (squashed) by the player landing on it from above.
 */
export class Beetle {
  readonly sprite: Phaser.Physics.Arcade.Sprite;
  readonly minX: number;
  readonly maxX: number;
  speed: number;
  squashed = false;

  constructor(scene: Phaser.Scene, cfg: BeetleConfig) {
    const speed = typeof cfg.speed === 'number' && cfg.speed > 0 ? cfg.speed : DEFAULTS.speed;
    const scale = typeof cfg.scale === 'number' && cfg.scale > 0 ? cfg.scale : DEFAULTS.scale;
    this.speed = speed;
    this.minX = Math.min(cfg.minX, cfg.maxX);
    this.maxX = Math.max(cfg.minX, cfg.maxX);

    // Use the real enemy texture; fall back to the flat frame if the walk
    // frame is missing so a bad asset manifest never crashes the scene.
    const key = scene.textures.exists('enemy_walk_a') ? 'enemy_walk_a' : 'enemy_flat';
    this.sprite = scene.physics.add.sprite(cfg.x, cfg.y, key) as Phaser.Physics.Arcade.Sprite;
    this.sprite.setScale(scale).setDepth(8);
    const body = this.sprite.body as Phaser.Physics.Arcade.Body;
    body.setSize(52, 36).setOffset(6, 28);
    body.setVelocityX(-speed);

    if (scene.textures.exists('enemy_walk_a') && scene.textures.exists('enemy_walk_b')) {
      if (!scene.anims.exists('enemy_walk')) {
        scene.anims.create({
          key: 'enemy_walk',
          frames: [
            { key: 'enemy_walk_a' },
            { key: 'enemy_walk_b' },
          ],
          frameRate: 6,
          repeat: -1,
        });
      }
      this.sprite.play('enemy_walk');
    }
  }

  /** Patrol AI: reverse direction at patrol bounds or when blocked by walls. */
  update(): void {
    if (this.squashed || !this.sprite.active) return;
    const body = this.sprite.body as Phaser.Physics.Arcade.Body;
    if (!body.enable) return;
    if (this.sprite.x <= this.minX || body.blocked.left) body.setVelocityX(this.speed);
    else if (this.sprite.x >= this.maxX || body.blocked.right) body.setVelocityX(-this.speed);
    this.sprite.setFlipX(body.velocity.x > 0);
  }

  /** True if the player is landing on this beetle from above (a stomp). */
  isStompedBy(playerBody: Phaser.Physics.Arcade.Body): boolean {
    const eb = this.sprite.body as Phaser.Physics.Arcade.Body;
    return playerBody.velocity.y > 0 && playerBody.bottom - eb.top < 22;
  }

  /** Squash the beetle: disable its body, show the flat frame, fade out. */
  squash(scene: Phaser.Scene): void {
    if (this.squashed) return;
    this.squashed = true;
    const body = this.sprite.body as Phaser.Physics.Arcade.Body;
    body.enable = false;
    this.sprite.anims.stop();
    if (scene.textures.exists('enemy_flat')) this.sprite.setTexture('enemy_flat');
    if (scene.textures.exists('sfx_bump')) scene.sound.play('sfx_bump');
    scene.tweens.add({
      targets: this.sprite,
      alpha: 0,
      delay: 350,
      duration: 300,
      onComplete: () => this.sprite.destroy(),
    });
  }

  destroy(): void {
    if (this.sprite.active) this.sprite.destroy();
  }
}