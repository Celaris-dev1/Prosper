import Phaser from 'phaser';
import { GameScene } from './scenes/GameScene.js'; // Assuming transpilation to .js

const config: Phaser.Types.Core.GameConfig = {
    type: Phaser.AUTO,
    width: 800,
    height: 600,
    physics: {
        default: 'arcade',
        arcade: {
            gravity: { y: 800 }, // Standard gravity for a platformer
            debug: false // Set to true for physics debug visuals
        }
    },
    scale: {
        mode: Phaser.Scale.FIT,
        autoCenter: Phaser.Scale.CENTER_BOTH
    },
    scene: [GameScene],
    parent: 'game-container', // ID of the DOM element to add the game canvas to
    backgroundColor: '#1a1a1a'
};

const game = new Phaser.Game(config);

// Expose the game instance globally for debugging purposes (optional)
declare global {
    interface Window {
        game: Phaser.Game;
    }
}
window.game = game;