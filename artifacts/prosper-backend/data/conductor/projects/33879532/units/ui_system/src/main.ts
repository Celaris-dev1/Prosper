import Phaser from 'phaser';
import { BootScene } from './scenes/BootScene';

/**
 * Configuration for the Phaser game instance.
 */
const gameConfig: Phaser.Types.Core.GameConfig = {
    type: Phaser.AUTO, // Automatically detect WebGL or Canvas
    width: 800,
    height: 600,
    scale: {
        mode: Phaser.Scale.FIT, // Scale the game to fit the parent container
        autoCenter: Phaser.Scale.CENTER_BOTH // Center the game canvas horizontally and vertically
    },
    backgroundColor: '#4488AA', // A default background color
    scene: [BootScene], // List of scenes in the game, starting with BootScene
    physics: {
        default: 'arcade', // Use Arcade Physics
        arcade: {
            gravity: { y: 0 }, // No global gravity initially
            debug: false // Set to true to see physics bodies
        }
    }
};

/**
 * The main entry point for the Phaser game.
 * Creates a new Phaser game instance with the defined configuration.
 */
const game = new Phaser.Game(gameConfig);

// Expose the game instance globally for debugging purposes (optional)
declare global {
    interface Window {
        game: Phaser.Game;
    }
}
window.game = game;

console.log('Phaser Game initialized.');