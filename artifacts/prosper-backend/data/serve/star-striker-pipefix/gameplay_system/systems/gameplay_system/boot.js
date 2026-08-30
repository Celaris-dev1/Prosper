import Phaser from 'phaser';
import GameScene from './GameScene.js';

const config = {
    type: Phaser.CANVAS,
    parent: 'game',
    width: 800,
    height: 600,
    scale: {
        mode: Phaser.Scale.FIT
    },
    scene: [GameScene]
};

new Phaser.Game(config);