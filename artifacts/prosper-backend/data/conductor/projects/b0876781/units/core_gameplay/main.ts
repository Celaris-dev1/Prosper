import Phaser from 'phaser';
import { PongScene } from './src/scenes/PongScene.js'; // .js extension for browser module resolution

const config: Phaser.Types.Core.GameConfig = {
    type: Phaser.AUTO,
    width: 800,
    height: 600,
    parent: 'game-container',
    physics: {
        default: 'arcade',
        arcade: {
            debug: false
        }
    },
    scale: {
        mode: Phaser.Scale.FIT,
        autoCenter: Phaser.Scale.CENTER_BOTH
    },
    scene: [PongScene]
};

const game = new Phaser.Game(config);