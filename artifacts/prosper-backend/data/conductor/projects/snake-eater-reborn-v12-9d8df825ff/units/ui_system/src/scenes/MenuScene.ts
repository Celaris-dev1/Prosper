import Phaser from 'phaser';

export default class MenuScene extends Phaser.Scene {
    constructor() {
        super('MenuScene');
    }

    create(): void {
        const title = this.add.text(this.scale.width / 2, this.scale.height / 2 - 100, 'Snake Eater Reborn', {
            fontSize: '48px',
            color: '#fff'
        }).setOrigin(0.5);

        const startBtn = this.add.text(this.scale.width / 2, this.scale.height / 2, 'Start Game', {
            fontSize: '24px',
            color: '#fff'
        })
            .setOrigin(0.5)
            .setInteractive({ useHandCursor: true })
            .on('pointerdown', () => {
                this.scene.start('GameScene');
                this.scene.launch('UIScene');
            });
    }
}