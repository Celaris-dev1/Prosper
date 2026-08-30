import Phaser from 'phaser-shim';
import PlayerController from './PlayerController.ts';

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
        // TO DO: Initialize game scene with player
        console.log('Game Scene Created');
        this.playerController.initPlayer();
    }
}

const game = new Phaser.Game(config);