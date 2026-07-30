import Phaser from 'phaser';

class GameOver extends Phaser.Scene {
    constructor() {
        super('GameOver');
    }

    preload() {
        this.load.image('gameOver', 'assets/gameOver.png');
    }

    create() {
        const gameOverText = this.add.text(400, 300, 'Game Over', {
            font: '48px Orbitron',
            fill: '#00FFFF'
        });
        const restartButton = this.add.text(400, 500, 'Restart', {
            font: '48px Orbitron',
            fill: '#00FFFF'
        });
        restartButton.setOrigin(0.5, 0.5);
        restartButton.setInteractive();
        restartButton.on('pointerdown', () => {
            this.scene.start('Menu');
        });
    }

    update(time, delta) {
        // Add update method
    }
}