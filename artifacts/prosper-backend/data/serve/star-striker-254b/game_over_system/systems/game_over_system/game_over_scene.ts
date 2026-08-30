import Phaser from 'phaser';
import { RestartHandler } from './restart_handler';
import { ScoreDisplay } from './score_display';

export class GameOverScene extends Phaser.Scene {
    constructor() {
        super('GameOverScene');
    }

    create() {
        this.add.text(this.cameras.main.width / 2, this.cameras.main.height / 2, 'Game Over', { fontSize: '48px' }).setOrigin(0.5);
        ScoreDisplay.display(this);
        RestartHandler.addRestartButton(this);
    }
}