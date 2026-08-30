import Phaser from 'phaser';
import { GameScene } from './scenes/GameScene';

// Define the main game configuration
const config: Phaser.Types.Core.GameConfig = {
    type: Phaser.AUTO,
    width: 800,
    height: 600,
    physics: {
        default: 'arcade',
        arcade: {
            gravity: { y: 600 },
            debug: false // Set to true for collision debugging
        }
    },
    scale: {
        mode: Phaser.Scale.FIT,
        autoCenter: Phaser.Scale.CENTER_BOTH,
        parent: 'game-container' // Optional: if you have a specific div for the game
    },
    scene: [GameScene]
};

// Create a new Phaser game instance
new Phaser.Game(config);