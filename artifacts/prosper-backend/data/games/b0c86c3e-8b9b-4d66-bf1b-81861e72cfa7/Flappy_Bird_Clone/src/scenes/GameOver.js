import { Constants } from '../utils/Constants.js';
import { ScoreManager } from '../managers/ScoreManager.js';

export class GameOver extends Phaser.Scene {
    constructor() {
        super({ key: 'GameOver' });
    }

    preload() {}

    create() {
        // Background
        this.add.image(Constants.GAME_WIDTH / 2, Constants.GAME_HEIGHT / 2, 'background');
        
        // Semi-transparent overlay
        this.overlay = this.add.rectangle(
            Constants.GAME_WIDTH / 2, 
            Constants.GAME_HEIGHT / 2, 
            Constants.GAME_WIDTH, 
            Constants.GAME_HEIGHT, 
            Constants.PALETTE.text,
            0.7
        );
        
        // Game Over text
        const gameOverText = this.add.text(
            Constants.GAME_WIDTH / 2, 
            200, 
            'GAME OVER',
            {
                fontFamily: 'monospace',
                fontSize: `${Constants.FONT_TITLE}px`,
                color: Constants.PALETTE.danger,
                fontStyle: 'bold'
            }
        ).setOrigin(0.5);
        
        // Final score
        const finalScore = ScoreManager.getCurrentScore();
        this.add.text(
            Constants.GAME_WIDTH / 2, 
            300, 
            `SCORE: ${finalScore}`,
            {
                fontFamily: 'monospace',
                fontSize: `${Constants.FONT_SCORE}px`,
                color: Constants.PALETTE.surface
            }
        ).setOrigin(0.5);
        
        // High score comparison
        const highScore = ScoreManager.getHighScore();
        if (finalScore >= highScore) {
            this.add.text(
                Constants.GAME_WIDTH / 2, 
                350, 
                'NEW HIGH SCORE!',
                {
                    fontFamily: 'monospace',
                    fontSize: `${Constants.FONT_HUD}px`,
                    color: Constants.PALETTE.success
                }
            ).setOrigin(0.5);
        }
        
        // Restart button
        const restartButton = this.add.rectangle(
            Constants.GAME_WIDTH / 2, 
            450, 
            200, 
            50, 
            Constants.PALETTE.secondary
        ).setInteractive();
        
        const restartText = this.add.text(
            Constants.GAME_WIDTH / 2, 
            450, 
            'RESTART',
            {
                fontFamily: 'monospace',
                fontSize: `${Constants.FONT_HUD}px`,
                color: Constants.PALETTE.surface
            }
        ).setOrigin(0.5);
        
        restartButton.on('pointerdown', () => {
            ScoreManager.resetScore();
            this.scene.start('Menu');
        });
        
        // Back to menu button
        const menuButton = this.add.rectangle(
            Constants.GAME_WIDTH / 2, 
            520, 
            200, 
            40, 
            Constants.PALETTE.text_muted
        ).setInteractive();
        
        const menuText = this.add.text(
            Constants.GAME_WIDTH / 2, 
            520, 
            'MAIN MENU',
            {
                fontFamily: 'monospace',
                fontSize: `${Constants.FONT_HUD}px`,
                color: Constants.PALETTE.surface
            }
        ).setOrigin(0.5);
        
        menuButton.on('pointerdown', () => {
            this.scene.start('Menu');
        });
    }

    update() {}
}