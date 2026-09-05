import Phaser from 'phaser';
import { ASSET_KEYS, ASSET_PATHS } from './constants.js';
import { handleLoadError, createPlaceholder } from './error_handlers.js';

/**
 * Loads all critical game assets with error handling.
 * Returns a promise that resolves when loading completes.
 */
export function loadGameAssets(scene: Phaser.Scene): Promise<void> {
  return new Promise((resolve) => {
    const loader = scene.load;

    // Global load error handling
    loader.on('loaderror', (file: Phaser.Loader.File) => {
      handleLoadError(file.key, file.error);
      createPlaceholder(scene, file.key);
    });

    // Queue assets
    loader.image(ASSET_KEYS.PLAYER, ASSET_PATHS.PLAYER);
    loader.image(ASSET_KEYS.COIN, ASSET_PATHS.COIN);
    loader.image(ASSET_KEYS.BOMB, ASSET_PATHS.BOMB);

    // When all assets are processed
    loader.once('complete', () => {
      // Verify critical assets are present
      const missing = [ASSET_KEYS.PLAYER, ASSET_KEYS.COIN, ASSET_KEYS.BOMB].filter(
        (key) => !scene.textures.exists(key)
      );
      if (missing.length) {
        throw new Error(`Critical assets missing after load: ${missing.join(', ')}`);
      }
      resolve();
    });

    loader.start();
  });
}