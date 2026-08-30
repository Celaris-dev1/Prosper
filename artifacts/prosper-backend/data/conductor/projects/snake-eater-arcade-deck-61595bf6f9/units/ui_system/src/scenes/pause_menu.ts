import Phaser from 'phaser';

export class PauseMenuScene extends Phaser.Scene {
    constructor() {
        super('pause_menu');
    }

    create() {
        this.add.text(400, 300, 'Pause Menu', { fontSize: '32px', color: '#fff' }).setOrigin(0.5);
    }
}