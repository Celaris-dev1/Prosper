import Phaser from 'phaser';
import GameScene from './scenes/GameScene';

// Define the game configuration
const config: Phaser.Types.Core.GameConfig = {
    type: Phaser.AUTO,
    width: 800,
    height: 600,
    parent: 'game-container', // ID of the DOM element to add the game canvas to
    physics: {
        default: 'arcade',
        arcade: {
            gravity: { y: 300 },
            debug: false
        }
    },
    scene: [GameScene], // List of scenes in the game
    scale: {
        mode: Phaser.Scale.FIT, // Scale the game to fit the screen
        autoCenter: Phaser.Scale.CENTER_BOTH // Center the game canvas
    },
    backgroundColor: '#1a1a1a'
};

// Create a new Phaser Game instance
new Phaser.Game(config);

// Example of how API_BASE_URL might be used (not directly in this unit, but for context)
// console.log("API Base URL:", window.API_BASE_URL);