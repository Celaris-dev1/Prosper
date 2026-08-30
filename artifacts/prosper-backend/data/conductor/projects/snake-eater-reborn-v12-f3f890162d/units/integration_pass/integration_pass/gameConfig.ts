import Phaser from 'phaser';
import { GameScene } from '../core_gameplay';
import { UIScene } from '../ui_system';
import { assetManifest } from '../asset_manifest';

/**
 * Builds the Phaser game configuration.
 * Reads environment variables for optional overrides (width, height, debug).
 */
export function createGameConfig(): Phaser.Types.Core.GameConfig {
  const width = parseInt(process.env.GAME_WIDTH || '800', 10);
  const height = parseInt(process.env.GAME_HEIGHT || '600', 10);
  const debug = process.env.GAME_DEBUG === 'true';

  if (isNaN(width) || width <= 0) {
    throw new Error('GAME_WIDTH must be a positive integer');
  }
  if (isNaN(height) || height <= 0) {
    throw new Error('GAME_HEIGHT must be a positive integer');
  }

  return {
    type: Phaser.AUTO,
    width,
    height,
    parent: 'game-container',
    backgroundColor: '#1a1a2e',
    scene: [GameScene, UIScene],
    loader: {
      // Use the asset manifest to preload all assets
      // The manifest is an array of {key, url, type} objects
      // Phaser's loader can accept this via a custom loader or we can
      // preload in the BootScene. For simplicity, we rely on the
      // GameScene's preload to use the manifest.
      // We pass it via a global or a plugin; here we just reference it.
      // In a real integration, the manifest would be consumed by a BootScene.
      // We'll attach it to the game config as a custom property.
      // (Not used directly by Phaser, but available for scenes.)
    },
    render: {
      pixelArt: true,
      antialias: false,
    },
    physics: {
      default: 'arcade',
      arcade: {
        gravity: { y: 0 },
        debug,
      },
    },
    // Custom property to pass the asset manifest to scenes
    // This is not a standard Phaser config, but we can extend it.
    // We'll use a global or a registry instead.
    // For now, we store it in the game registry via a plugin.
    // We'll set it in main.ts after creation.
  };
}

export { assetManifest };