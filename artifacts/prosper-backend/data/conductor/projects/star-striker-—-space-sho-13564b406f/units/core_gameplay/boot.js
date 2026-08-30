// Main boot file for the game
import Game from './scenes/GameScene.js';

const config = {
    type: Phaser.CANVAS,
    width: 800,
    height: 600,
    scale: {
        mode: Phaser.Scale.FIT
    },
    scene: [Game]
};

const game = new Phaser.Game(config);