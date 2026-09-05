import Phaser from 'phaser';

/**
 * Removes objects that have moved below the bottom of the viewport.
 *
 * @param group Group containing falling objects.
 * @param viewportHeight Height of the game canvas.
 */
export function cleanupOffscreenObjects(
  group: Phaser.GameObjects.Group,
  viewportHeight: number
): void {
  group.getChildren().forEach((child) => {
    const img = child as Phaser.GameObjects.Image;
    if (img.y - img.height > viewportHeight) {
      // Destroy the sprite and remove it from the group.
      img.destroy();
      group.remove(img, true, true);
    }
  });
}