import Phaser from 'phaser';
import { eventBus } from '../main.ts';

export default class MenuScene extends Phaser.Scene {
    constructor() {
        super('MenuScene');
    }

    create() {
        // Title
        this.add.text(400, 200, 'SNAKE EATER REBORN', {
            fontSize: '48px',
            fontFamily: 'Arial',
            color: '#00ff00',
            fontStyle: 'bold'
        }).setOrigin(0.5);

        // Instructions
        this.add.text(400, 300, 'Use arrow keys to move', {
            fontSize: '20px',
            fontFamily: 'Arial',
            color: '#ffffff'
        }).setOrigin(0.5);

        // Start button
        const startButton = this.add.text(400, 400, 'PRESS ENTER TO START', {
            fontSize: '24px',
            fontFamily: 'Arial',
            color: '#ffff00'
        }).setOrigin(0.5);

        // Keyboard input
        this.input.keyboard.on('keydown-ENTER', () => {
            eventBus.emit('start-game');
            this.scene.start('GameScene');
        });

        // Also allow click/tap
        startButton.setInteractive({ useHandCursor: true });
        startButton.on('pointerdown', () => {
            eventBus.emit('start-game');
            this.scene.start('GameScene');
        });
    }
}