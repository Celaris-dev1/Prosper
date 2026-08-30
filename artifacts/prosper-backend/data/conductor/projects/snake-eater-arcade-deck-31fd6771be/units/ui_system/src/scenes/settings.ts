import Phaser from 'phaser';

export class SettingsScene extends Phaser.Scene {
    constructor() {
        super('settings');
    }

    create() {
        this.add.text(400, 300, 'Settings', { fontSize: '32px', color: '#fff' }).setOrigin(0.5);
    }
}