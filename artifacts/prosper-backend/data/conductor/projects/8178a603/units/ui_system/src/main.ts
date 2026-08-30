import Phaser from 'phaser';
import { BootScene } from './scenes/BootScene';
// Other scenes will be imported here later, e.g., import { GameScene } from './scenes/GameScene';

/**
 * Main game configuration for Phaser.
 */
const config: Phaser.Types.Core.GameConfig = {
    type: Phaser.AUTO,
    width: 800,
    height: 600,
    backgroundColor: '#2d2d2d',
    parent: 'game-container', // ID of the DOM element to add the canvas to
    physics: {
        default: 'arcade',
        arcade: {
            gravity: { y: 0 }, // No gravity by default, specific scenes can override
            debug: false // Set to true for physics debugging
        }
    },
    scale: {
        mode: Phaser.Scale.FIT, // Scale the game to fit the parent container
        autoCenter: Phaser.Scale.CENTER_BOTH, // Center the game canvas horizontally and vertically
        zoom: 1 // No initial zoom
    },
    scene: [
        BootScene,
        // GameScene, // Will be added here in a later chunk
        // ... other scenes
    ]
};

/**
 * The main game instance.
 * This is the entry point for the Phaser game.
 */
export class Game extends Phaser.Game {
    constructor(config: Phaser.Types.Core.GameConfig) {
        super(config);
    }
}

// Initialize the game when the window loads
window.addEventListener('load', () => {
    new Game(config);
});