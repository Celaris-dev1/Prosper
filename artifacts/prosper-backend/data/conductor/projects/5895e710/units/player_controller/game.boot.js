import { GameScene } from './scenes/GameScene.js';
import { PlayerController } from './PlayerController.js';

// Phaser Game Configuration
const config = {
    type: Phaser.CANVAS,
    width: 800,
    height: 600,
    scale: {
        mode: Phaser.Scale.FIT
    },
    scene: [GameScene]
};

// Create the game
const game = new Phaser.Game(config);

// Initialize Player Controller (Placeholder, integrate with GameScene)
const playerController = new PlayerController(game);