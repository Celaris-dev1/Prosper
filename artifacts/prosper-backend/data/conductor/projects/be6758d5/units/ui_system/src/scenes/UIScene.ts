import Phaser from 'phaser';

/**
 * Interface representing the expected public API of PongScene for UIScene to consume.
 * This allows UIScene to interact with PongScene's state without direct coupling
 * to its internal implementation details, assuming PongScene adheres to this contract.
 * This interface is defined locally as no formal contract was provided for PongScene.
 */
interface IPongScene extends Phaser.Scene {
    player1Score: number;
    player2Score: number;
    gameOver: boolean;
    resetGame(): void;
}

export class UIScene extends Phaser.Scene {  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'assets/player.png');
  }

  create() {
        // Player 1 Score
        this.player1ScoreText = this.add.text(50, 50, 'Player 1: 0', {
            fontSize: '32px',
            color: '#ffffff'
        }).setOrigin(0, 0.5);

        // Player 2 Score
        this.player2ScoreText = this.add.text(this.game.config.width as number - 50, 50, 'Player 2: 0', {
            fontSize: '32px',
            color: '#ffffff'
        }).setOrigin(1, 0.5);

        // Game Over Text
        this.gameOverText = this.add.text(this.game.config.width as number / 2, this.game.config.height as number / 2 - 50, 'GAME OVER', {
            fontSize: '64px',
            color: '#ff0000',
            stroke: '#ffffff',
            strokeThickness: 8
        }).setOrigin(0.5).setVisible(false);

        // Restart Text
        this.restartText = this.add.text(this.game.config.width as number / 2, this.game.config.height as number / 2 + 20, 'Press R to Restart', {
            fontSize: '32px',
            color: '#ffffff'
        }).setOrigin(0.5).setVisible(false);

        // Input for restarting the game
        this.input.keyboard?.on('keydown-R', () => {
            const pongScene = this.scene.get('PongScene') as IPongScene;
            if (pongScene && pongScene.gameOver) {
                pongScene.resetGame();
                this.gameOverText.setVisible(false);
                this.restartText.setVisible(false);
            }
        });
    }

  update(_time: number, _delta: number) {
        // Get a reference to the PongScene to read its state
        const pongScene = this.scene.get('PongScene') as IPongScene;

        if (pongScene) {
            // Update scores
            this.player1ScoreText.setText(`Player 1: ${pongScene.player1Score}`);
            this.player2ScoreText.setText(`Player 2: ${pongScene.player2Score}`);

            // Show/hide game over message
            if (pongScene.gameOver && !this.gameOverText.visible) {
                this.gameOverText.setVisible(true);
                this.restartText.setVisible(true);
            } else if (!pongScene.gameOver && this.gameOverText.visible) {
                this.gameOverText.setVisible(false);
                this.restartText.setVisible(false);
            }
        }
    }

    private player1ScoreText!: Phaser.GameObjects.Text;
    private player2ScoreText!: Phaser.GameObjects.Text;
    private gameOverText!: Phaser.GameObjects.Text;
    private restartText!: Phaser.GameObjects.Text;

    constructor() {
        super('UIScene');
    }

    

    

    
}