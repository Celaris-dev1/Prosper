import Phaser from 'phaser';
import { createGameConfig } from './gameConfig';
import { assetManifest } from '../asset_manifest';

/**
 * Entry point for the Snake Eater Reborn game.
 * Initializes the Phaser game with the integrated scenes.
 */
export function startGame(): Phaser.Game {
  const config = createGameConfig();
  const game = new Phaser.Game(config);

  // Store the asset manifest in the game registry for scenes to access
  game.registry.set('assetManifest', assetManifest);

  // Additional global setup can be added here (e.g., event bus, state)

  return game;
}

// Auto-start if this module is the entry point (e.g., when bundled)
if (typeof window !== 'undefined' && window.document) {
  window.addEventListener('DOMContentLoaded', () => {
    startGame();
  });
}

export default startGame;