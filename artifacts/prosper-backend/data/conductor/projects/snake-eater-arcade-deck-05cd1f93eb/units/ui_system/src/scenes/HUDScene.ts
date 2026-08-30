// HUDScene.ts
import Phaser from 'phaser';

export default class HUDScene extends Phaser.Scene {
    private scoreText!: Phaser.GameObjects.Text;
    private levelText!: Phaser.GameObjects.Text;
    private livesText!: Phaser.GameObjects.Text;

    constructor() {
        super('HUDScene');
    }

    create() {
        // Create HUD elements
        this.scoreText = this.add.text(10, 10, 'Score: 0', {
            fontFamily: 'Arial',
            fontSize: '20px',
            color: '#ffffff'
        });

        this.levelText = this.add.text(10, 40, 'Level: 1', {
            fontFamily: 'Arial',
            fontSize: '20px',
            color: '#ffffff'
        });

        this.livesText = this.add.text(10, 70, 'Lives: 3', {
            fontFamily: 'Arial',
            fontSize: '20px',
            color: '#ffffff'
        });

        // Listen for game events
        const gameScene = this.scene.get('GameScene') as Phaser.Scene & {
            events: Phaser.Events.EventEmitter;
        };
        if (gameScene) {
            gameScene.events.on('score-updated', this.updateScore, this);
            gameScene.events.on('level-updated', this.updateLevel, this);
            gameScene.events.on('lives-updated', this.updateLives, this);
            gameScene.events.on('game-over', this.onGameOver, this);
        }
    }

    private updateScore(score: number) {
        this.scoreText.setText(`Score: ${score}`);
    }

    private updateLevel(level: number) {
        this.levelText.setText(`Level: ${level}`);
    }

    private updateLives(lives: number) {
        this.livesText.setText(`Lives: ${lives}`);
    }

    private onGameOver() {
        // Stop HUD and start GameOverScene
        this.scene.stop('HUDScene');
        this.scene.start('GameOverScene');
    }
}