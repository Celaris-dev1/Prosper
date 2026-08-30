import Phaser from 'phaser';

// Event bus singleton
class EventBus extends Phaser.Events.EventEmitter {
    static instance = null;
    static getInstance() {
        if (!EventBus.instance) {
            EventBus.instance = new EventBus();
        }
        return EventBus.instance;
    }
}

// HUD Scene
class HUDScene extends Phaser.Scene {
    constructor() {
        super('HUDScene');
        this.scoreText = null;
        this.livesText = null;
    }

    create() {
        this.scoreText = this.add.text(16, 16, 'Score: 0', { fontSize: '32px', fill: '#fff' });
        this.livesText = this.add.text(16, 56, 'Lives: 3', { fontSize: '32px', fill: '#fff' });

        const bus = EventBus.getInstance();
        bus.on('score-updated', this.updateScore, this);
        bus.on('lives-updated', this.updateLives, this);
        bus.on('game-over', this.showGameOver, this);
    }

    updateScore(score) {
        this.scoreText.setText(`Score: ${score}`);
    }

    updateLives(lives) {
        this.livesText.setText(`Lives: ${lives}`);
    }

    showGameOver() {
        // Optionally show a message, but we have a separate scene
    }
}

// Menu Scene
class MenuScene extends Phaser.Scene {
    constructor() {
        super('MenuScene');
    }

    create() {
        this.add.text(400, 200, 'Snake Eater Reborn', { fontSize: '64px', fill: '#fff' }).setOrigin(0.5);
        const startButton = this.add.text(400, 300, 'Start Game', { fontSize: '32px', fill: '#0f0' }).setOrigin(0.5).setInteractive();
        startButton.on('pointerdown', () => {
            this.scene.start('GameScene');
            this.scene.launch('HUDScene');
        });
    }
}

// Game Over Scene
class GameOverScene extends Phaser.Scene {
    constructor() {
        super('GameOverScene');
    }

    create() {
        this.add.text(400, 200, 'Game Over', { fontSize: '64px', fill: '#f00' }).setOrigin(0.5);
        const restartButton = this.add.text(400, 300, 'Restart', { fontSize: '32px', fill: '#0f0' }).setOrigin(0.5).setInteractive();
        restartButton.on('pointerdown', () => {
            this.scene.stop('HUDScene');
            this.scene.start('GameScene');
            this.scene.launch('HUDScene');
        });
    }
}

export { EventBus, HUDScene, MenuScene, GameOverScene };