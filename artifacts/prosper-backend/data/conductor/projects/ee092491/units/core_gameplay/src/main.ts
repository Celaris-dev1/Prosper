import Phaser from 'phaser';
import { PongScene } from './scenes/PongScene';

// Define the game configuration
const config: Phaser.Types.Core.GameConfig = {
    type: Phaser.AUTO,
    width: 800,
    height: 600,
    parent: 'game-container', // ID of the DOM element to add the game to
    physics: {
        default: 'arcade',
        arcade: {
            debug: false, // Set to true to see physics bodies
            gravity: { y: 0 }
        }
    },
    scale: {
        mode: Phaser.Scale.FIT,
        autoCenter: Phaser.Scale.CENTER_BOTH
    },
    scene: [PongScene]
};

// Create a new Phaser game instance
const game = new Phaser.Game(config);

// Log API_BASE_URL for demonstration, though not used in this unit
console.log('API Base URL:', window.API_BASE_URL);