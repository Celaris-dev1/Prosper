import Phaser from 'phaser';
import { GameScene } from './GameScene';

const config: Phaser.Types.Core.GameConfig = {
    type: Phaser.AUTO,
    width: 800,
    height: 600,
    physics: {
        default: 'arcade',
        arcade: {
            gravity: { y: 800 }, // Standard platformer gravity
            debug: false // Set to true to see physics bodies
        }
    },
    scale: {
        mode: Phaser.Scale.FIT,
        autoCenter: Phaser.Scale.CENTER_BOTH
    },
    scene: [GameScene],
    parent: 'game-container', // ID of the DOM element to add the game canvas to (optional)
    backgroundColor: '#1a1a1a'
};

// Initialize the Phaser game
const game = new Phaser.Game(config);

// Expose API_BASE_URL for potential future use in other modules
declare global {
    interface Window {
        API_BASE_URL: string;
    }
}

// Example of how to access API_BASE_URL (not strictly needed for this unit, but good practice)
// const apiBaseUrl = window.API_BASE_URL || 'http://localhost:8000';
// console.log('API Base URL:', apiBaseUrl);