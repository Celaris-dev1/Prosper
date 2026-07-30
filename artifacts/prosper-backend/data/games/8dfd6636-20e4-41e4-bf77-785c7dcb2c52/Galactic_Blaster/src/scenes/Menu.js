import Phaser from 'phaser';

class Menu extends Phaser.Scene {
    constructor() {
        super('Menu');
    }

    preload() {
        this.load.image('background', 'assets/background.png');
    }

    create() {
        const background = this.add.image(400, 300, 'background');
        const startButton = this.add.text(400, 500, 'Start', {
            font: '48px Orbitron',
            fill: '#00FFFF'
        });
        startButton.setOrigin(0.5, 0.5);
        startButton.setInteractive();
        startButton.on('pointerdown', () => {
            this.scene.start('Game');
        });
    }

    update(time, delta) {
        // Add update method
    }
}