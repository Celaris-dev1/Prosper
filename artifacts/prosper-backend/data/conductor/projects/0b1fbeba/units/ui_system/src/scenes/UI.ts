import Phaser from 'phaser';

export class MenuScene extends Phaser.Scene {
    constructor() {
        super('MenuScene');
    }

    create(): void {
        const { width, height } = this.scale;
        this.add.text(width / 2, height / 2 - 100, 'Snake Eater Live', {
            fontSize: '48px',
            color: '#ffffff',
            fontStyle: 'bold'
        }).setOrigin(0.5);

        const startButton = this.add.text(width / 2, height / 2 + 50, 'Start', {
            fontSize: '32px',
            color: '#ffffff',
            backgroundColor: '#00aa00',
            padding: { x: 20, y: 10 }
        }).setOrigin(0.5).setInteractive({ useHandCursor: true });

        startButton.on('pointerdown', () => {
            this.scene.start('GameScene');
        });
    }
}

export class GameOverScene extends Phaser.Scene {
    private score: number = 0;

    constructor() {
        super('GameOverScene');
    }

    init(data: { score: number }): void {
        this.score = data.score || 0;
    }

    create(): void {
        const { width, height } = this.scale;
        this.add.text(width / 2, height / 2 - 100, 'Game Over', {
            fontSize: '48px',
            color: '#ff0000',
            fontStyle: 'bold'
        }).setOrigin(0.5);

        this.add.text(width / 2, height / 2, `Score: ${this.score}`, {
            fontSize: '32px',
            color: '#ffffff'
        }).setOrigin(0.5);

        const restartButton = this.add.text(width / 2, height / 2 + 100, 'Restart', {
            fontSize: '32px',
            color: '#ffffff',
            backgroundColor: '#00aa00',
            padding: { x: 20, y: 10 }
        }).setOrigin(0.5).setInteractive({ useHandCursor: true });

        restartButton.on('pointerdown', () => {
            this.scene.start('GameScene');
        });
    }
}