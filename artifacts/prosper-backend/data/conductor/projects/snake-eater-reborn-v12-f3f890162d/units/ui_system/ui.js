import Phaser from 'phaser';
import { API_BASE_URL } from './api.js';

/**
 * UI Scene - handles HUD, menu, and game-over overlays.
 * Listens to game events emitted on the Phaser game's event emitter.
 */
export class UIScene extends Phaser.Scene {
    constructor() {
        super('UIScene');
    }

    create() {
        // HUD elements
        this.scoreText = this.add.text(16, 16, 'Score: 0', { fontSize: '32px', fill: '#fff' });
        this.livesText = this.add.text(16, 48, 'Lives: 3', { fontSize: '32px', fill: '#fff' });

        // Menu overlay
        this.menuOverlay = this.add.container(0, 0);
        this.menuOverlay.setDepth(100);
        this.menuTitle = this.add.text(this.scale.width / 2, this.scale.height / 2 - 100, 'SNAKE EATER REBORN', { fontSize: '64px', fill: '#fff' }).setOrigin(0.5);
        this.menuStart = this.add.text(this.scale.width / 2, this.scale.height / 2, 'Press SPACE to start', { fontSize: '32px', fill: '#fff' }).setOrigin(0.5);
        this.menuOverlay.add([this.menuTitle, this.menuStart]);

        // Game over overlay
        this.gameOverOverlay = this.add.container(0, 0);
        this.gameOverOverlay.setDepth(100);
        this.gameOverText = this.add.text(this.scale.width / 2, this.scale.height / 2 - 100, 'GAME OVER', { fontSize: '64px', fill: '#f00' }).setOrigin(0.5);
        this.gameOverScore = this.add.text(this.scale.width / 2, this.scale.height / 2, 'Score: 0', { fontSize: '32px', fill: '#fff' }).setOrigin(0.5);
        this.gameOverRestart = this.add.text(this.scale.width / 2, this.scale.height / 2 + 100, 'Press R to restart', { fontSize: '32px', fill: '#fff' }).setOrigin(0.5);
        this.gameOverOverlay.add([this.gameOverText, this.gameOverScore, this.gameOverRestart]);

        // Initially show menu, hide game over
        this.menuOverlay.setVisible(true);
        this.gameOverOverlay.setVisible(false);

        // Listen for game events
        this.game.events.on('score-updated', this.updateScore, this);
        this.game.events.on('lives-updated', this.updateLives, this);
        this.game.events.on('game-over', this.showGameOver, this);
        this.game.events.on('game-started', this.hideMenu, this);
        this.game.events.on('game-restarted', this.hideGameOver, this);

        // Keyboard input
        this.input.keyboard.on('keydown-SPACE', this.startGame, this);
        this.input.keyboard.on('keydown-R', this.restartGame, this);
    }

    updateScore(score) {
        this.scoreText.setText(`Score: ${score}`);
    }

    updateLives(lives) {
        this.livesText.setText(`Lives: ${lives}`);
    }

    showGameOver(finalScore) {
        this.gameOverScore.setText(`Score: ${finalScore}`);
        this.gameOverOverlay.setVisible(true);
        this.menuOverlay.setVisible(false);
    }

    hideMenu() {
        this.menuOverlay.setVisible(false);
    }

    hideGameOver() {
        this.gameOverOverlay.setVisible(false);
    }

    startGame() {
        if (this.menuOverlay.visible) {
            this.game.events.emit('start-game');
        }
    }

    restartGame() {
        if (this.gameOverOverlay.visible) {
            this.game.events.emit('restart-game');
        }
    }
}

/**
 * Dummy core scene for testing the UI in isolation.
 * Simulates game events to verify HUD and overlay behavior.
 */
class DummyCoreScene extends Phaser.Scene {
    constructor() {
        super('DummyCoreScene');
    }

    create() {
        // Simulate game events
        this.time.delayedCall(1000, () => {
            this.game.events.emit('score-updated', 10);
            this.game.events.emit('lives-updated', 2);
        });
        this.time.delayedCall(2000, () => {
            this.game.events.emit('game-over', 10);
        });
    }
}

/**
 * Creates a Phaser game with the UI scene and a dummy core scene.
 * When integrating with the real core gameplay, replace DummyCoreScene
 * with the actual core scene and ensure it emits the expected events.
 */
export function createGame() {
    const config = {
        type: Phaser.AUTO,
        width: 800,
        height: 600,
        backgroundColor: '#000',
        scale: {
            mode: Phaser.Scale.FIT,
            autoCenter: Phaser.Scale.CENTER_BOTH
        },
        scene: [DummyCoreScene, UIScene],
    };
    return new Phaser.Game(config);
}

// Auto-start if this is the entry point
if (typeof window !== 'undefined' && !window.__UI_SYSTEM_LOADED__) {
    window.__UI_SYSTEM_LOADED__ = true;
    createGame();
}