import Phaser from 'phaser';

export class UIManager {
    constructor(scene) {
        this.scene = scene;
        this.leftScoreText = null;
        this.rightScoreText = null;
        this.gameOverText = null;
        this.restartText = null;
        this.startText = null;
    }

    createScoreTexts() {
        this.leftScoreText = this.scene.add.text(100, 20, '0', { fontSize: '32px', fill: '#fff' });
        this.rightScoreText = this.scene.add.text(700, 20, '0', { fontSize: '32px', fill: '#fff' });
    }

    updateScore(left, right) {
        if (this.leftScoreText) {
            this.leftScoreText.setText(left);
        }
        if (this.rightScoreText) {
            this.rightScoreText.setText(right);
        }
    }

    showGameOver(winner) {
        this.gameOverText = this.scene.add.text(400, 300, `Player ${winner} wins!`, { fontSize: '48px', fill: '#fff' }).setOrigin(0.5);
        this.restartText = this.scene.add.text(400, 350, 'Press SPACE to restart', { fontSize: '24px', fill: '#fff' }).setOrigin(0.5);
    }

    hideGameOver() {
        if (this.gameOverText) {
            this.gameOverText.destroy();
            this.gameOverText = null;
        }
        if (this.restartText) {
            this.restartText.destroy();
            this.restartText = null;
        }
    }

    showStartMenu() {
        this.startText = this.scene.add.text(400, 300, 'Press SPACE to start', { fontSize: '32px', fill: '#fff' }).setOrigin(0.5);
    }

    hideStartMenu() {
        if (this.startText) {
            this.startText.destroy();
            this.startText = null;
        }
    }
}