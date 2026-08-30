import Phaser from 'phaser';
import PlayerController from './player-controller.ts';

const config = {
    type: Phaser.CANVAS,
    width: 800,
    height: 600,
    scale: {
        mode: Phaser.Scale.FIT
    },
    scene: [GameScene]
};

class GameScene extends Phaser.Scene {
    private playerController: PlayerController;

    constructor() {
        super('GameScene');
        this.playerController = new PlayerController(this);
    }

    create() {
        // Example setup, to be expanded
        this.playerController.setup();
    }

    update(time, delta) {
        this.playerController.update(time, delta);
    }
}

const game = new Phaser.Game(config);