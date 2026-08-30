import Phaser from 'phaser';

/**
 * The BootScene is responsible for initial setup,
 * such as loading essential assets (like a loading bar background)
 * and transitioning to the next scene (e.g., a PreloadScene or MenuScene).
 */
export class BootScene extends Phaser.Scene {

    constructor() {
        super('BootScene');
    }

    /**
     * Preload method is called first. Use it to load assets.
     * For this initial boot scene, we might not load much,
     * or just a loading bar background if we had one.
     */
    preload(): void {
        console.log('BootScene: Preloading assets...');
        // Example: Load a simple image if needed for a loading screen
        // this.load.image('loading_bg', 'assets/images/loading_bg.png');
    }

    /**
     * Create method is called once preload is complete.
     * Here, we typically set up initial game objects or transition to the next scene.
     */
    create(): void {
        console.log('BootScene: Create method called. Game is ready to transition.');

        // In a real game, you might transition to a PreloadScene here
        // to load all game assets, or directly to a MenuScene.
        // For now, we'll just log and indicate readiness.
        this.add.text(this.cameras.main.width / 2, this.cameras.main.height / 2, 'Loading...', {
            fontSize: '32px',
            color: '#ffffff'
        }).setOrigin(0.5);

        // Simulate a short delay before transitioning (e.g., to show a splash screen)
        this.time.delayedCall(1000, () => {
            console.log('BootScene: Transitioning to the next scene (e.g., MenuScene).');
            // Placeholder for future scene transition.
            // For now, we'll just log. The next chunk will likely introduce MenuScene.
            // this.scene.start('MenuScene');
        }, [], this);
    }
}