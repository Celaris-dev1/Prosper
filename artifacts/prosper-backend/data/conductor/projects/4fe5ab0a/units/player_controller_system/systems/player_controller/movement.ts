import Phaser from 'phaser';

/**
 * Applies horizontal movement to a sprite based on direction.
 * Direction should be -1 (left), 0 (none), or 1 (right).
 * Speed is in pixels per second.
 * Delta is the frame delta in milliseconds.
 */
export function applyMovement(
  sprite: Phaser.GameObjects.Sprite,
  direction: number,
  speed: number,
  delta: number
): void {
  if (!sprite || typeof direction !== 'number') {
    return;
  }

  // Convert delta to seconds for speed calculation
  const deltaSec = delta / 1000;
  const velocityX = direction * speed;

  // If the sprite has a physics body, set its velocity; otherwise adjust position directly.
  if ((sprite as any).body && (sprite as any).body.setVelocityX) {
    (sprite as any).body.setVelocityX(velocityX);
  } else {
    sprite.x += velocityX * deltaSec;
  }
}