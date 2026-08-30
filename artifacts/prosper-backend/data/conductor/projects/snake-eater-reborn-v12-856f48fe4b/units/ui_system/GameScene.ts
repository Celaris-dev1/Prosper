import Phaser from 'phaser';

export interface GameState {
    score: number;
    lives: number;
    gameOver: boolean;
    paused: boolean;
}

export default class GameScene extends Phaser.Scene {
    private scoreText!: Phaser.GameObjects.Text;
    private gameOverText!: Phaser.GameObjects.Text;
    private menuText!: Phaser.GameObjects.Text;
    private state: GameState = { score: 0, lives: 3, gameOver: false, paused: false };

    constructor() {
        super('GameScene');
    }

    create() {
        // Set up HUD
        this.scoreText = this.add.text(16, 16, 'Score: 0', { fontSize: '32px', color: '#fff' });
        this.gameOverText = this.add.text(400, 300, 'GAME OVER', { fontSize: '64px', color: '#ff0000' }).setOrigin(0.5).setVisible(false);
        this.menuText = this.add.text(400, 300, 'SNAKE EATER REBORN\nPress SPACE to start', { fontSize: '32px', color: '#fff', align: 'center' }).setOrigin(0.5);

        // Input
        this.input.keyboard?.on('keydown-SPACE', () => {
            if (this.state.gameOver) {
                this.restartGame();
            } else if (this.state.paused) {
                this.resumeGame();
            } else {
                this.startGame();
            }
        });

        // Simulate game events (for demo)
        this.time.addEvent({
            delay: 1000,
            callback: () => {
                if (!this.state.gameOver && !this.state.paused) {
                    this.state.score += 10;
                    this.updateScore();
                }
            },
            loop: true
        });
    }

    private startGame() {
        this.menuText.setVisible(false);
        this.state.paused = false;
        this.state.gameOver = false;
        this.state.score = 0;
        this.updateScore();
    }

    private restartGame() {
        this.gameOverText.setVisible(false);
        this.startGame();
    }

    private resumeGame() {
        this.state.paused = false;
        this.menuText.setVisible(false);
    }

    private updateScore() {
        this.scoreText.setText(`Score: ${this.state.score}`);
    }

    // Public method for core_gameplay to call
    public setGameState(state: Partial<GameState>) {
        Object.assign(this.state, state);
        this.updateScore();
        if (this.state.gameOver) {
            this.gameOverText.setVisible(true);
        }
    }
}