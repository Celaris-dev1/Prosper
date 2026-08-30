import Phaser from 'phaser';

export default class UIScene extends Phaser.Scene {
    private scoreText!: Phaser.GameObjects.Text;
    private livesText!: Phaser.GameObjects.Text;
    private levelText!: Phaser.GameObjects.Text;
    private menuContainer!: Phaser.GameObjects.Container;
    private gameOverContainer!: Phaser.GameObjects.Container;
    private hudContainer!: Phaser.GameObjects.Container;

    constructor() {
        super('UIScene');
    }

    create(): void {
        // Set up HUD elements
        this.hudContainer = this.add.container(0, 0);
        this.scoreText = this.add.text(16, 16, 'Score: 0', {
            fontFamily: 'Arial',
            fontSize: '20px',
            color: '#ffffff'
        });
        this.livesText = this.add.text(16, 48, 'Lives: 3', {
            fontFamily: 'Arial',
            fontSize: '20px',
            color: '#ffffff'
        });
        this.levelText = this.add.text(16, 80, 'Level: 1', {
            fontFamily: 'Arial',
            fontSize: '20px',
            color: '#ffffff'
        });
        this.hudContainer.add([this.scoreText, this.livesText, this.levelText]);

        // Set up main menu
        this.menuContainer = this.add.container(400, 300);
        const title = this.add.text(0, -100, 'SNAKE EATER ARCADE', {
            fontFamily: 'Arial',
            fontSize: '48px',
            color: '#00ff00'
        }).setOrigin(0.5);
        const startButton = this.add.text(0, 0, 'START', {
            fontFamily: 'Arial',
            fontSize: '32px',
            color: '#ffffff',
            backgroundColor: '#0000ff',
            padding: { x: 20, y: 10 }
        }).setOrigin(0.5).setInteractive({ useHandCursor: true });
        startButton.on('pointerdown', () => {
            this.scene.start('GameScene');
            this.scene.launch('UIScene');
            this.showHUD();
        });
        this.menuContainer.add([title, startButton]);

        // Set up game over screen
        this.gameOverContainer = this.add.container(400, 300);
        const gameOverTitle = this.add.text(0, -100, 'GAME OVER', {
            fontFamily: 'Arial',
            fontSize: '48px',
            color: '#ff0000'
        }).setOrigin(0.5);
        const restartButton = this.add.text(0, 0, 'RESTART', {
            fontFamily: 'Arial',
            fontSize: '32px',
            color: '#ffffff',
            backgroundColor: '#0000ff',
            padding: { x: 20, y: 10 }
        }).setOrigin(0.5).setInteractive({ useHandCursor: true });
        restartButton.on('pointerdown', () => {
            this.scene.start('GameScene');
            this.scene.launch('UIScene');
            this.showHUD();
        });
        this.gameOverContainer.add([gameOverTitle, restartButton]);

        // Initially show menu, hide HUD and game over
        this.showMenu();

        // Listen to game events
        this.game.events.on('score-updated', this.updateScore, this);
        this.game.events.on('lives-updated', this.updateLives, this);
        this.game.events.on('level-updated', this.updateLevel, this);
        this.game.events.on('game-over', this.showGameOver, this);
    }

    private showMenu(): void {
        this.menuContainer.setVisible(true);
        this.gameOverContainer.setVisible(false);
        this.hudContainer.setVisible(false);
    }

    private showHUD(): void {
        this.menuContainer.setVisible(false);
        this.gameOverContainer.setVisible(false);
        this.hudContainer.setVisible(true);
    }

    private showGameOver(): void {
        this.menuContainer.setVisible(false);
        this.hudContainer.setVisible(false);
        this.gameOverContainer.setVisible(true);
    }

    private updateScore(score: number): void {
        this.scoreText.setText(`Score: ${score}`);
    }

    private updateLives(lives: number): void {
        this.livesText.setText(`Lives: ${lives}`);
    }

    private updateLevel(level: number): void {
        this.levelText.setText(`Level: ${level}`);
    }
}