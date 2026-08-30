import Phaser from 'phaser';

/**
 * The main game scene where the snake gameplay and UI elements will reside.
 * For this initial chunk, it simply displays a welcome message.
 */
export class GameScene extends Phaser.Scene {
    constructor() {
        super('GameScene');
    }

    preload(): void {
        // Preload any assets needed for this scene.
        // For now, we'll just display text, so no assets are strictly needed.
    }

    create(): void {
        // Add a simple text message to indicate the scene is active.
        this.add.text(this.cameras.main.width / 2, this.cameras.main.height / 2, 'Hello Snake Eater!', {
            fontSize: '32px',
            color: '#ffffff',
            backgroundColor: '#00000080', // Semi-transparent black background for readability
            padding: { x: 20, y: 10 }
        }).setOrigin(0.5); // Center the text origin
    }

    update(time: number, delta: number): void {
        // Game logic that runs every frame.
        // For now, nothing specific to update.
    }
}