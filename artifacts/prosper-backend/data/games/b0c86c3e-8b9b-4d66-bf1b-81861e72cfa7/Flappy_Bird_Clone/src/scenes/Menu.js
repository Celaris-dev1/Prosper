import { Constants } from '../utils/Constants.js';
import { ScoreManager } from '../managers/ScoreManager.js';

export class Menu extends Phaser.Scene {
    constructor() {
        super({ key: 'Menu' });
    }

    preload() {}

    create() {
        // Background
        this.add.image(Constants.GAME_WIDTH / 2, Constants.GAME_HEIGHT / 2, 'background');
        
        // Title
        const title = this.add.text(
            Constants.GAME_WIDTH / 2, 
            150, 
            'FLAPPY BIRD',
            {
                fontFamily: 'Press Start 2P',
                fontSize: `${Constants.FONT_TITLE}px`,
                color: Constants.PALETTE.text,
                fontStyle: 'bold'
            }
        ).setOrigin(0.5);
        
        // Animated bird
        this.bird = this.physics.add.sprite(Constants.GAME_WIDTH / 2, 300, 'bird');
        this.bird.setTint(Constants.PALETTE.primary);
        this.tweens.add({
            targets: this.bird,
            y: 280,
            duration: 1000,
            yoyo: true,
            repeat: -1,
            ease: 'Sine.easeInOut'
        });
        
        // High score display
        const highScore = ScoreManager.getHighScore();
        this.add.text(
            Constants.GAME_WIDTH / 2, 
            400, 
            `HIGH SCORE: ${highScore}`,
            {
                fontFamily: 'monospace',
                fontSize: `${Constants.FONT_HUD}px`,
                color: Constants.PALETTE.text
            }
        ).setOrigin(0.5);
        
        // Start button
        const startButton = this.add.rectangle(
            Constants.GAME_WIDTH / 2, 
            500, 
            200, 
            50, 
            Constants.PALETTE.secondary
        ).setInteractive();
        
        const buttonText = this.add.text(
            Constants.GAME_WIDTH / 2, 
            500, 
            'START GAME',
            {
                fontFamily: 'monospace',
                fontSize: `${Constants.FONT_HUD}px`,
                color: Constants.PALETTE.surface
            }
        ).setOrigin(0.5);
        
        startButton.on('pointerdown', () => {
            this.scene.start('Play');
        });
        
        // Input handling
        this.input.keyboard.on('keydown-SPACE', () => {
            this.scene.start('Play');
        });
    }

    update() {}
}