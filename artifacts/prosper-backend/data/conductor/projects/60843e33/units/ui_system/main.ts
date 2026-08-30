// main.ts
import Phaser from 'phaser';
import { GameScene } from './scenes/GameScene.js'; // Use .js extension for browser module resolution

// Define the game configuration
const config: Phaser.Types.Core.GameConfig = {
    type: Phaser.AUTO, // Automatically detect WebGL or Canvas
    width: 800,        // Game width
    height: 600,       // Game height
    parent: 'game-container', // ID of the DOM element to add the game canvas to
    physics: {
        default: 'arcade', // Use Arcade Physics
        arcade: {
            gravity: { y: 0 }, // No gravity for a breakout game
            debug: false       // Set to true to show physics bodies for debugging
        }
    },
    scale: {
        mode: Phaser.Scale.FIT,           // Scale the game to fit the parent container
        autoCenter: Phaser.Scale.CENTER_BOTH, // Center the game canvas horizontally and vertically
        parent: 'game-container',         // Ensure parent is set for scaling
        width: 800,                       // Base width for scaling
        height: 600                       // Base height for scaling
    },
    scene: [GameScene] // List of scenes in the game, starting with GameScene
};

// Create a new Phaser game instance
const game = new Phaser.Game(config);

// Log the API Base URL for demonstration purposes, as per prompt requirements.
// In a real application, an 'api.js' module would read this global variable.
console.log('API Base URL:', window.API_BASE_URL || 'http://localhost:8000');