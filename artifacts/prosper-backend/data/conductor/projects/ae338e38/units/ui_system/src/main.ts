import Phaser from 'phaser';
import { PongScene } from './scenes/PongScene';

/**
 * Main game configuration.
 */
const config: Phaser.Types.Core.GameConfig = {
    type: Phaser.AUTO,
    width: 800,
    height: 600,
    parent: 'game-container', // ID of the DOM element to add the game canvas to
    physics: {
        default: 'arcade',
        arcade: {
            gravity: { y: 0 }, // No gravity for Pong
            debug: false // Set to true for physics debugging
        }
    },
    scale: {
        mode: Phaser.Scale.FIT, // Scale the game to fit the screen
        autoCenter: Phaser.Scale.CENTER_BOTH // Center the game canvas
    },
    scene: [PongScene] // List of scenes in the game
};

/**
 * The main game instance.
 */
const game = new Phaser.Game(config);