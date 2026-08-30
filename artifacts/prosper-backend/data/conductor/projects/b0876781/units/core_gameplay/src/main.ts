import Phaser from 'phaser';
import { PongScene } from './scenes/PongScene.js'; // Note .js extension for browser module loading

const GAME_WIDTH = 800;
const GAME_HEIGHT = 600;

const config: Phaser.Types.Core.GameConfig = {
    type: Phaser.AUTO,
    width: GAME_WIDTH,
    height: GAME_HEIGHT,
    parent: 'game-container', // Attach the game canvas to this div
    physics: {
        default: 'arcade',
        arcade: {
            debug: false // Set to true to see physics bodies and velocities
        }
    },
    scene: [PongScene],
    scale: {
        mode: Phaser.Scale.FIT, // Scale the game to fit the parent container
        autoCenter: Phaser.Scale.CENTER_BOTH // Center the game canvas
    },
    backgroundColor: '#000000' // Black background
};

new Phaser.Game(config);