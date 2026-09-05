import Phaser from 'phaser';

/**
 * Moves every object in the group downward based on the configured speed.
 *
 * @param group Phaser group containing falling objects.
 * @param speed Pixels per second each object should fall.
 * @param delta Time elapsed since last frame (ms).
 */
export function applyFallMotion(
  group: Phaser.GameObjects.Group,
  speed: number,
  delta: number
): void {
  const distance = (speed * delta) / 1000; // convert ms to seconds
  group.getChildren().forEach((child) => {
    const img = child as Phaser.GameObjects.Image;
    img.y += distance;
  });
}