import Phaser from 'phaser';

export default class UIScene extends Phaser.Scene {
    private scoreText!: Phaser.GameObjects.Text;
    private livesText!: Phaser.GameObjects.Text;
    private gameOverPanel!: Phaser.GameObjects.Container;
    private score = 0;
    private lives = 3;

    constructor() {
        super('UIScene');
    }

    create(): void {
        // HUD
        this.scoreText = this.add.text(16, 16, 'Score: 0', { fontSize: '20px', color: '#fff' });
        this.livesText = this.add.text(16, 48, 'Lives: 3', { fontSize: '20px', color: '#fff' });

        // Game over panel (hidden initially)
        this.gameOverPanel = this.add.container(this.scale.width / 2, this.scale.height / 2);
        const bg = this.add.rectangle(0, 0, 300, 200, 0x000000, 0.8);
        const title = this.add.text(0, -50, 'Game Over', { fontSize: '32px', color: '#ff0000' }).setOrigin(0.5);
        const restartBtn = this.add.text(0, 20, 'Restart', { fontSize: '20px', color: '#fff' })
            .setOrigin(0.5)
            .setInteractive({ useHandCursor: true })
            .on('pointerdown', () => this.restartGame());
        this.gameOverPanel.add([bg, title, restartBtn]);
        this.gameOverPanel.setVisible(false);

        // Listen to game events
        this.game.events.on('score-updated', this.updateScore, this);
        this.game.events.on('lives-updated', this.updateLives, this);
        this.game.events.on('game-over', this.showGameOver, this);
    }

    updateScore(score: number): void {
        this.score = score;
        this.scoreText.setText(`Score: ${score}`);
    }

    updateLives(lives: number): void {
        this.lives = lives;
        this.livesText.setText(`Lives: ${lives}`);
    }

    showGameOver(): void {
        this.gameOverPanel.setVisible(true);
    }

    restartGame(): void {
        this.gameOverPanel.setVisible(false);
        this.scene.start('GameScene');
    }
}