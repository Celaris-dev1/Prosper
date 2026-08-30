import Phaser from 'phaser';
import GameScene from './scenes/GameScene';

// Define the game configuration
const gameConfig: Phaser.Types.Core.GameConfig = {
    type: Phaser.AUTO,
    width: 800,
    height: 600,
    backgroundColor: '#000000',
    parent: 'game-container', // ID of the DOM element to add the game canvas to (if not body)
    scene: [GameScene],
    scale: {
        mode: Phaser.Scale.FIT, // Scale the game to fit the parent container
        autoCenter: Phaser.Scale.CENTER_BOTH, // Center the game canvas horizontally and vertically
    },
    physics: {
        default: 'arcade',
        arcade: {
            debug: false, // Set to true for debugging physics bodies
        }
    }
};

// Create a new Phaser Game instance
const game = new Phaser.Game(gameConfig);

// Log the API_BASE_URL for demonstration (can be removed in production)
console.log('API_BASE_URL:', window.API_BASE_URL);