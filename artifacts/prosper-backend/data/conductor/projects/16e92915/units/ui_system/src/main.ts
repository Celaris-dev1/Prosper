import Phaser from 'phaser';
import { BootScene } from './scenes/BootScene';

/**
 * Configuration for the Phaser game instance.
 */
const gameConfig: Phaser.Types.Core.GameConfig = {
    type: Phaser.AUTO,
    width: 800,
    height: 600,
    parent: 'game-container', // ID of the DOM element to add the game canvas to
    backgroundColor: '#000000',
    scale: {
        mode: Phaser.Scale.FIT, // Scale the game to fit the parent container
        autoCenter: Phaser.Scale.CENTER_BOTH, // Center the game canvas horizontally and vertically
    },
    scene: [
        BootScene,
        // GameScene, // Will be added in a later chunk
        // HUDScene,  // Will be added in a later chunk
        // MenuScene, // Will be added in a later chunk
    ],
    physics: {
        default: 'arcade',
        arcade: {
            debug: false, // Set to true for physics debugging
            gravity: { y: 0 }
        }
    },
    render: {
        pixelArt: true // For retro-style games
    }
};

/**
 * The main game class.
 */
export class Game extends Phaser.Game {
    constructor(config: Phaser.Types.Core.GameConfig) {
        super(config);
    }
}

// Initialize the game when the window loads
window.onload = () => {
    new Game(gameConfig);
};