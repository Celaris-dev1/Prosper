import Phaser from 'phaser';
import gameConfig from './config';
import {
  BootScene,
  GameScene,
  UIScene,
  // Additional scenes from dependency units
  // e.g., MenuScene, PauseScene, etc.
} from './index';

/**
 * Entry point for the Snake Eater Reborn game.
 * Initializes the Phaser game with all integrated scenes.
 */
export function startGame(): Phaser.Game {
  // Register scenes in order
  gameConfig.scene = [BootScene, GameScene, UIScene];

  const game = new Phaser.Game(gameConfig);

  // Global error handling (OWASP: client-side logging)
  window.addEventListener('error', (event) => {
    console.error('Uncaught error:', event.error);
  });

  return game;
}

// Auto-start if running in a browser environment
if (typeof window !== 'undefined') {
  window.addEventListener('DOMContentLoaded', () => {
    startGame();
  });
}