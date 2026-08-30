import Phaser from 'phaser';
import { GameScene } from './scenes/GameScene.js'; // Note: .js extension for browser module resolution

/**
 * Configuration for the Phaser game instance.
 */
const gameConfig: Phaser.Types.Core.GameConfig = {
    type: Phaser.AUTO, // Automatically detect WebGL or Canvas
    width: 800,
    height: 600,
    scale: {
        mode: Phaser.Scale.FIT, // Scale the game to fit the screen
        autoCenter: Phaser.Scale.CENTER_BOTH, // Center the game canvas horizontally and vertically
        parent: 'game-container', // ID of the DOM element to add the game canvas to (optional, Phaser creates one if not found)
    },
    backgroundColor: '#333333', // Dark background for the game
    scene: [GameScene], // Array of scenes to be included in the game
    physics: {
        default: 'arcade', // Use Arcade Physics for simple collision detection
        arcade: {
            debug: false, // Set to true to show physics bodies
            gravity: { y: 0 } // No gravity for a top-down snake game
        }
    }
};

/**
 * The main game instance.
 * This will initialize Phaser and start the game with the defined configuration.
 */
const game = new Phaser.Game(gameConfig);

// Expose the game instance globally for debugging purposes (optional)
declare global {
    interface Window {
        game: Phaser.Game;
    }
}
window.game = game;