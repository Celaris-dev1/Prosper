import { Scene } from 'phaser';

export default class HUDScene extends Scene {
    private scoreText!: Phaser.GameObjects.Text;
    private livesText!: Phaser.GameObjects.Text;

    constructor() {
        super('HUDScene');
    }

    create() {
        this.scoreText = this.add.text(10, 10, 'Score: 0', {
            fontSize: '20px',
            color: '#ffffff'
        });
        this.livesText = this.add.text(10, 40, 'Lives: 3', {
            fontSize: '20px',
            color: '#ffffff'
        });

        // Listen to registry changes
        this.registry.events.on('changedata', this.onRegistryChange, this);
        // Initialize from registry
        this.updateScore(this.registry.get('score') || 0);
        this.updateLives(this.registry.get('lives') || 3);
    }

    onRegistryChange(parent: any, key: string, value: any) {
        if (key === 'score') {
            this.updateScore(value);
        } else if (key === 'lives') {
            this.updateLives(value);
        }
    }

    updateScore(score: number) {
        this.scoreText.setText(`Score: ${score}`);
    }

    updateLives(lives: number) {
        this.livesText.setText(`Lives: ${lives}`);
    }
}