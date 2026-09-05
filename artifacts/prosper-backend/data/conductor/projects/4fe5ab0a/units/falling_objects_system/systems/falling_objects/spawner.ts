import Phaser from 'phaser';
import { FallingObjectConfig } from './index.js';

/** Keys for texture names – must match assets loaded elsewhere. */
const COIN_TEXTURE = 'coin';
const BOMB_TEXTURE = 'bomb';

/**
 * Spawns a single falling object (coin or bomb) at a random X position
 * just above the visible area.
 */
export function spawnFallingObject(
  scene: Phaser.Scene,
  group: Phaser.GameObjects.Group,
  config: FallingObjectConfig
): void {
  const textureKey = Math.random() < config.bombProbability ? BOMB_TEXTURE : COIN_TEXTURE;
  const x = Phaser.Math.Between(0, scene.scale.width);
  const y = -50; // start slightly above the viewport

  // Create the image; if the texture hasn't been loaded, fallback to a simple rectangle.
  let obj: Phaser.GameObjects.Image;
  if (scene.textures.exists(textureKey)) {
    obj = scene.add.image(x, y, textureKey);
  } else {
    // Debug placeholder: a white square.
    const gfx = scene.add.graphics();
    gfx.fillStyle(0xffffff, 1);
    gfx.fillRect(0, 0, 24, 24);
    const rt = scene.add.renderTexture(x, y, 24, 24);
    rt.draw(gfx);
    obj = rt as unknown as Phaser.GameObjects.Image;
  }

  // Tag the object for later identification.
  obj.setData('type', textureKey);
  obj.setDepth(1);
  group.add(obj);
}