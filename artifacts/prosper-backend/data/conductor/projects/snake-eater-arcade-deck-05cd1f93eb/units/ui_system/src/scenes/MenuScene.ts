// MenuScene.ts
import Phaser from 'phaser';

export default class MenuScene extends Phaser.Scene {
    constructor() {
        super('MenuScene');
    }

    create() {
        const { width, height } = this.scale;

        // Title
        this.add.text(width / 2, height / 2 - 100, 'SNAKE EATER', {
            fontFamily: 'Arial',
            fontSize: '64px',
            color: '#00ff00',
            fontStyle: 'bold'
        }).setOrigin(0.5);

        // Subtitle
        this.add.text(width / 2, height / 2 - 40, 'Arcade Deck', {
            fontFamily: 'Arial',
            fontSize: '24px',
            color: '#ffffff'
        }).setOrigin(0.5);

        // Start button
        const startButton = this.add.text(width / 2, height / 2 + 50, 'START', {
            fontFamily: 'Arial',
            fontSize: '32px',
            color: '#ffffff',
            backgroundColor: '#00aa00',
            padding: { x: 20, y: 10 }
        }).setOrigin(0.5).setInteractive({ useHandCursor: true });

        startButton.on('pointerdown', () => {
            this.scene.start('GameScene');
            this.scene.launch('HUDScene');
        });

        // Instructions
        this.add.text(width / 2, height / 2 + 150, 'Use arrow keys to move', {
            fontFamily: 'Arial',
            fontSize: '16px',
            color: '#aaaaaa'
        }).setOrigin(0.5);
    }
}