import Phaser from 'phaser';
import { BootScene } from './scenes/BootScene.js'; // Note the .js extension for browser module resolution

/**
 * Defines the main configuration for the Phaser game.
 */
const gameConfig: Phaser.Types.Core.GameConfig = {
    type: Phaser.AUTO, // Automatically choose WebGL or Canvas
    width: 800,        // Game width in pixels
    height: 600,       // Game height in pixels
    backgroundColor: '#1a1a1a', // Dark background for space theme
    parent: 'game-container', // ID of the DOM element to add the game canvas to
    physics: {
        default: 'arcade', // Use Arcade Physics for simple, fast collision detection
        arcade: {
            debug: false // Set to true to see physics bodies and collision lines
        }
    },
    scale: {
        mode: Phaser.Scale.FIT, // Scale the game to fit the parent container
        autoCenter: Phaser.Scale.CENTER_BOTH, // Center the game canvas horizontally and vertically
        parent: 'game-container' // Ensure scaling applies to the game-container
    },
    scene: [BootScene] // List of all scenes in the game, starting with BootScene
};

/**
 * Creates and initializes the Phaser game instance.
 */
const game = new Phaser.Game(gameConfig);

// Expose game and Phaser globally for easier debugging in the browser console (optional)
declare global {
    interface Window {
        game: Phaser.Game;
        Phaser: typeof Phaser;
        API_BASE_URL: string; // Declare API_BASE_URL for global access
    }
}
window.game = game;
window.Phaser = Phaser;

console.log('Phaser game initialized successfully.');
console.log('API Base URL:', window.API_BASE_URL);