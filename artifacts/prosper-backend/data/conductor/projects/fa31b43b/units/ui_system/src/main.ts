// src/main.ts
// Main entry point for the Phaser game.

import Phaser from 'phaser';
import { BootScene } from './scenes/BootScene';

/**
 * Configuration interface for the Phaser game.
 */
interface GameConfig extends Phaser.Types.Core.GameConfig {
    // Add any custom properties if needed, otherwise Phaser.Types.Core.GameConfig is sufficient.
}

/**
 * The main game configuration object.
 */
const config: GameConfig = {
    type: Phaser.AUTO, // Use WebGL if available, otherwise Canvas
    width: 800,        // Game width in pixels
    height: 600,       // Game height in pixels
    backgroundColor: '#2d2d2d', // Dark background
    pixelArt: true,    // For retro-style games
    scale: {
        mode: Phaser.Scale.FIT, // Scale the game to fit the screen
        autoCenter: Phaser.Scale.CENTER_BOTH // Center the game horizontally and vertically
    },
    scene: [
        BootScene // The initial scene to load
    ],
    physics: {
        default: 'arcade', // Use Arcade Physics
        arcade: {
            debug: false, // Set to true for physics debugging
            gravity: { y: 0 } // No gravity for a top-down game
        }
    }
};

/**
 * The Phaser game instance.
 */
export const game = new Phaser.Game(config);

// Log a message to the console when the game starts
console.log('Phaser game initialized:', game);