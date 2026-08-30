import Phaser from 'phaser';
import { GameScene } from './scenes/GameScene.js'; // Note .js for browser module resolution

/**
 * Configuration for the Phaser game instance.
 */
const config: Phaser.Types.Core.GameConfig = {
  type: Phaser.AUTO,
  width: 800,
  height: 600,
  physics: {
    default: 'arcade',
    arcade: {
      gravity: { y: 300 }, // Standard platformer gravity
      debug: false // Set to true to see physics bodies
    }
  },
  scale: {
    mode: Phaser.Scale.FIT, // Scale the game to fit the screen
    autoCenter: Phaser.Scale.CENTER_BOTH // Center the game canvas
  },
  scene: [GameScene] // Register the GameScene
};

// Create a new Phaser game instance
new Phaser.Game(config);

// Ensure API_BASE_URL is set, providing a default if not already defined by index.html
declare global {
  interface Window {
    API_BASE_URL: string;
  }
}
window.API_BASE_URL = window.API_BASE_URL || 'http://localhost:8000';