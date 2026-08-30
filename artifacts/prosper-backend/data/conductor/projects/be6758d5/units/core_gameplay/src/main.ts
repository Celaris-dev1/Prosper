import Phaser from 'phaser';
import { PongScene } from './scenes/PongScene.ts';

/**
 * Main Phaser game configuration.
 * Defines game dimensions, physics, scaling, and the scenes to be used.
 */
const config: Phaser.Types.Core.GameConfig = {
  type: Phaser.AUTO, // Automatically detect WebGL or Canvas
  width: 800,        // Game width in pixels
  height: 600,       // Game height in pixels
  physics: {
    default: 'arcade', // Use Arcade Physics for simple, fast 2D physics
    arcade: {
      debug: false,    // Set to true to show physics bodies and velocity vectors
      gravity: { y: 0 } // No gravity for a Pong game
    }
  },
  scale: {
    mode: Phaser.Scale.FIT,        // Scale the game to fit the parent container
    autoCenter: Phaser.Scale.CENTER_BOTH, // Center the game horizontally and vertically
  },
  scene: [PongScene] // Array of scenes to be included in the game
};

// Instantiate the Phaser game with the defined configuration
new Phaser.Game(config);