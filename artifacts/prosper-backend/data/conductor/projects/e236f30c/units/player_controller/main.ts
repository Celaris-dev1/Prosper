import Phaser from 'phaser';
import PlayerController from './player-controller/PlayerController';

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
        this.playerController.create();
    }

    update(time, delta) {
        this.playerController.update(time, delta);
    }
}

const game = new Phaser.Game(config);