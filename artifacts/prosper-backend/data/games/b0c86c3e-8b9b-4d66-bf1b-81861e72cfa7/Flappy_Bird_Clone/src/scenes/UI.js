import { Constants } from '../utils/Constants.js';

export class UI extends Phaser.Scene {
    constructor() {
        super({ key: 'UI' });
    }

    preload() {}

    create() {
        // HUD Background
        this.hudBg = this.add.rectangle(
            Constants.GAME_WIDTH / 2, 
            30, 
            Constants.GAME_WIDTH, 
            60, 
            Constants.PALETTE.hud_bg
        ).setScrollFactor(0);
        
        // Score display (top right - Design Spec)
        this.scoreText = this.add.text(
            Constants.GAME_WIDTH - 30, 
            30, 
            '0',
            {
                fontFamily: 'monospace',
                fontSize: `${Constants.FONT_HUD}px`,
                color: Constants.PALETTE.hud_text,
                fontStyle: 'bold'
            }
        ).setOrigin(1, 0.5).setScrollFactor(0);
        
        // Level indicator (top center - Design Spec)
        this.levelText = this.add.text(
            Constants.GAME_WIDTH / 2, 
            30, 
            'LEVEL 1',
            {
                fontFamily: 'monospace',
                fontSize: `${Constants.FONT_HUD}px`,
                color: Constants.PALETTE.hud_text
            }
        ).setOrigin(0.5, 0.5).setScrollFactor(0);
        
        // Health bar (top left - Design Spec)
        this.healthBar = this.add.rectangle(
            30, 
            30, 
            60, 
            20, 
            Constants.PALETTE.success
        ).setOrigin(0, 0.5).setScrollFactor(0);
        
        // Subscribe to score changes
        this.events.on('score-changed', (score) => {
            this.updateScore(score);
        });
        
        this.events.on('game-over', () => {
            this.hideHUD();
        });
    }

    updateScore(score) {
        this.scoreText.setText(score.toString());
    }

    hideHUD() {
        this.hudBg.setVisible(false);
        this.scoreText.setVisible(false);
        this.levelText.setVisible(false);
        this.healthBar.setVisible(false);
    }

    showHUD() {
        this.hudBg.setVisible(true);
        this.scoreText.setVisible(true);
        this.levelText.setVisible(true);
        this.healthBar.setVisible(true);
    }

    update() {}
}