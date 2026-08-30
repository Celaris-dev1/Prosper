import Phaser from 'phaser';

enum UIState {
    MENU,
    PLAYING,
    GAME_OVER
}

export default class UIScene extends Phaser.Scene {
    private state: UIState = UIState.MENU;
    private scoreText!: Phaser.GameObjects.Text;
    private livesText!: Phaser.GameObjects.Text;
    private titleText!: Phaser.GameObjects.Text;
    private startButton!: Phaser.GameObjects.Text;
    private gameOverText!: Phaser.GameObjects.Text;
    private finalScoreText!: Phaser.GameObjects.Text;
    private restartButton!: Phaser.GameObjects.Text;
    private hudContainer!: Phaser.GameObjects.Container;

    constructor() {
        super('UIScene');
    }

    create(): void {
        // Set up event listeners for game logic events
        this.game.events.on('score-updated', this.updateScore, this);
        this.game.events.on('lives-updated', this.updateLives, this);
        this.game.events.on('game-over', this.showGameOver, this);
        this.game.events.on('game-start', this.startGame, this);

        // Create UI elements
        this.createMenu();
        this.createHUD();
        this.createGameOver();

        // Start in menu state
        this.showMenu();

        // Keyboard input
        this.input.keyboard?.on('keydown-ENTER', () => {
            if (this.state === UIState.MENU) {
                this.startGame();
            } else if (this.state === UIState.GAME_OVER) {
                this.restartGame();
            }
        });
        this.input.keyboard?.on('keydown-R', () => {
            if (this.state === UIState.GAME_OVER) {
                this.restartGame();
            }
        });
    }

    private createMenu(): void {
        this.titleText = this.add.text(400, 200, 'Fruit Catch', {
            fontSize: '64px',
            color: '#ffffff',
            fontStyle: 'bold'
        }).setOrigin(0.5);

        this.startButton = this.add.text(400, 350, 'Start Game', {
            fontSize: '32px',
            color: '#00ff00',
            backgroundColor: '#000000',
            padding: { x: 20, y: 10 }
        })
        .setOrigin(0.5)
        .setInteractive({ useHandCursor: true })
        .on('pointerdown', () => this.startGame());
    }

    private createHUD(): void {
        this.hudContainer = this.add.container(0, 0);
        this.hudContainer.setDepth(10);

        this.scoreText = this.add.text(20, 20, 'Score: 0', {
            fontSize: '24px',
            color: '#ffffff'
        });
        this.livesText = this.add.text(20, 50, 'Lives: 3', {
            fontSize: '24px',
            color: '#ffffff'
        });

        this.hudContainer.add([this.scoreText, this.livesText]);
        this.hudContainer.setVisible(false);
    }

    private createGameOver(): void {
        this.gameOverText = this.add.text(400, 200, 'Game Over', {
            fontSize: '64px',
            color: '#ff0000',
            fontStyle: 'bold'
        }).setOrigin(0.5);

        this.finalScoreText = this.add.text(400, 300, '', {
            fontSize: '32px',
            color: '#ffffff'
        }).setOrigin(0.5);

        this.restartButton = this.add.text(400, 400, 'Restart', {
            fontSize: '32px',
            color: '#00ff00',
            backgroundColor: '#000000',
            padding: { x: 20, y: 10 }
        })
        .setOrigin(0.5)
        .setInteractive({ useHandCursor: true })
        .on('pointerdown', () => this.restartGame());

        this.gameOverText.setVisible(false);
        this.finalScoreText.setVisible(false);
        this.restartButton.setVisible(false);
    }

    private showMenu(): void {
        this.state = UIState.MENU;
        this.titleText.setVisible(true);
        this.startButton.setVisible(true);
        this.hudContainer.setVisible(false);
        this.gameOverText.setVisible(false);
        this.finalScoreText.setVisible(false);
        this.restartButton.setVisible(false);
    }

    private startGame(): void {
        this.state = UIState.PLAYING;
        this.titleText.setVisible(false);
        this.startButton.setVisible(false);
        this.hudContainer.setVisible(true);
        this.gameOverText.setVisible(false);
        this.finalScoreText.setVisible(false);
        this.restartButton.setVisible(false);

        // Reset UI values
        this.scoreText.setText('Score: 0');
        this.livesText.setText('Lives: 3');

        // Emit event to start the game (listened by game logic scene)
        this.game.events.emit('start-game');
    }

    private showGameOver(finalScore: number): void {
        this.state = UIState.GAME_OVER;
        this.hudContainer.setVisible(false);
        this.gameOverText.setVisible(true);
        this.finalScoreText.setText(`Final Score: ${finalScore}`);
        this.finalScoreText.setVisible(true);
        this.restartButton.setVisible(true);
    }

    private restartGame(): void {
        this.startGame();
    }

    private updateScore(score: number): void {
        if (this.state === UIState.PLAYING) {
            this.scoreText.setText(`Score: ${score}`);
        }
    }

    private updateLives(lives: number): void {
        if (this.state === UIState.PLAYING) {
            this.livesText.setText(`Lives: ${lives}`);
        }
    }
}