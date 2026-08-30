import Phaser from 'phaser';
import GameScene from './scenes/GameScene';

const config = {
    type: Phaser.CANVAS,
    width: 800,
    height: 600,
    scene: [GameScene],
    scale: {
        mode: Phaser.Scale.FIT
    }
};

const game = new Phaser.Game(config);