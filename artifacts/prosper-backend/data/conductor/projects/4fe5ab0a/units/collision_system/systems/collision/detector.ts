import Phaser from 'phaser';
import { handleCoin, handleBomb, CollisionSystem } from './handlers';

/**
 * Sets up physics overlap detection between the player and falling objects.
 *
 * @param scene      - The Phaser.Scene where the physics lives.
 * @param player     - The player GameObject (must have an Arcade Physics body).
 * @param coinGroup  - Arcade Physics Group containing coin sprites.
 * @param bombGroup  - Arcade Physics Group containing bomb sprites.
 * @param system     - Instance of CollisionSystem providing callbacks.
 */
export function setupCollisions(
  scene: Phaser.Scene,
  player: Phaser.GameObjects.GameObject,
  coinGroup: Phaser.Physics.Arcade.Group,
  bombGroup: Phaser.Physics.Arcade.Group,
  system: CollisionSystem
): void {
  // Coin overlap
  scene.physics.add.overlap(
    player,
    coinGroup,
    (playerObj, coinObj) => {
      handleCoin(system, playerObj, coinObj);
    },
    undefined,
    scene
  );

  // Bomb overlap
  scene.physics.add.overlap(
    player,
    bombGroup,
    (playerObj, bombObj) => {
      handleBomb(system, playerObj, bombObj);
    },
    undefined,
    scene
  );
}