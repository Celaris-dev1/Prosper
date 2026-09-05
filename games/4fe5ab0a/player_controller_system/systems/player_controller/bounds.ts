import Phaser from 'phaser';

/**
 * Clamps a sprite's horizontal position within the provided bounds.
 * minX and maxX are inclusive pixel coordinates.
 */
export function clampToBounds(
  sprite: Phaser.GameObjects.Sprite,
  minX: number,
  maxX: number
): void {
  if (!sprite) {
    return;
  }

  if (sprite.x < minX) {
    sprite.x = minX;
    if ((sprite as any).body && (sprite as any).body.setVelocityX) {
      (sprite as any).body.setVelocityX(0);
    }
  } else if (sprite.x > maxX) {
    sprite.x = maxX;
    if ((sprite as any).body && (sprite as any).body.setVelocityX) {
      (sprite as any).body.setVelocityX(0);
    }
  }
}