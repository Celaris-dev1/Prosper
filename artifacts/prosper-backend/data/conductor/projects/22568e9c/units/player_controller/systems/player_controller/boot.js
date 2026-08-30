import Phaser from 'phaser';
import { PlayerController } from './index.js';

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

class GameScene extends Phaser.Scene {
    constructor() {
        super('GameScene');
    }

    create() {
        this.playerController = new PlayerController(this);
    }

    update(time, delta) {
        this.playerController.update(time, delta);
    }
}

const game = new Phaser.Game(config);