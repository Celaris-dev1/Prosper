import Phaser from 'phaser';

class UI extends Phaser.Scene {
    constructor(scene) {
        super('UI');
        this.scene = scene;
    }

    create() {
        const livesDisplay = this.scene.add.text(50, 50, 'Lives: 3', {
            font: '20px Orbitron',
            fill: '#00FFFF'
        });
        const score = this.scene.add.text(700, 50, 'Score: 0', {
            font: '20px Orbitron',
            fill: '#00FFFF'
        });
        const waveNumber = this.scene.add.text(400, 50, 'Wave: 1', {
            font: '20px Orbitron',
            fill: '#00FFFF'
        });
        this.livesDisplay = livesDisplay;
        this.score = score;
        this.waveNumber = waveNumber;
    }

    update() {
        this.livesDisplay.setText(`Lives: ${this.scene.lives}`);
        this.score.setText(`Score: ${this.scene.score}`);
        this.waveNumber.setText(`Wave: ${this.scene.wave}`);
    }
}