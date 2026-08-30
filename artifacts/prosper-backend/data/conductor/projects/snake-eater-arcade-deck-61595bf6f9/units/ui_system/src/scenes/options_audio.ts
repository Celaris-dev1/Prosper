import Phaser from 'phaser';

export class OptionsAudioScene extends Phaser.Scene {
    constructor() {
        super('options_audio');
    }

    create() {
        this.add.text(400, 300, 'Options Audio', { fontSize: '32px', color: '#fff' }).setOrigin(0.5);
    }
}