import { Scene } from 'phaser';

export default class MenuScene extends Scene {
    constructor() {
        super('MenuScene');
    }

    create() {
        this.add.text(this.scale.width / 2, this.scale.height / 2 - 100, 'STAR STRIKER', {
            fontSize: '48px',
            color: '#ffffff',
            fontStyle: 'bold'
        }).setOrigin(0.5);

        const startButton = this.add.text(this.scale.width / 2, this.scale.height / 2 + 50, 'START GAME', {
            fontSize: '24px',
            color: '#ffffff',
            backgroundColor: '#0000ff',
            padding: { x: 20, y: 10 }
        }).setOrigin(0.5).setInteractive({ useHandCursor: true });

        startButton.on('pointerdown', () => {
            this.scene.start('GameScene');
        });
    }
}