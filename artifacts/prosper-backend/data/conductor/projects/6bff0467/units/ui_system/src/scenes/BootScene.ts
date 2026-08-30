import Phaser from 'phaser';

/**
 * The BootScene is the first scene loaded by the game.
 * It's responsible for preloading initial assets (like a loading bar or logo)
 * and then transitioning to the main menu or game scene.
 */
export class BootScene extends Phaser.Scene {
    constructor() {
        super('BootScene');
    }

    preload() {
        // Placeholder: Load a simple image to demonstrate asset loading
        // In a real game, this might be a loading bar background, logo, etc.
        // Note: This asset path assumes an 'assets' folder at the root.
        // If the asset is not found, Phaser will log a warning but the game will continue.
        this.load.image('phaserLogo', 'https://raw.githubusercontent.com/photonstorm/phaser3-examples/master/public/assets/sprites/phaser3-logo.png');
    }

    create() {
        // Display a simple loading message
        this.add.text(this.cameras.main.width / 2, this.cameras.main.height / 2 - 50, 'Loading Star Striker...', {
            fontSize: '32px',
            color: '#ffffff'
        }).setOrigin(0.5);

        // Display the loaded logo
        const logo = this.add.image(this.cameras.main.width / 2, this.cameras.main.height / 2 + 50, 'phaserLogo');
        logo.setOrigin(0.5);
        logo.setScale(0.5); // Adjust scale as needed

        // Simulate a short loading time before transitioning
        this.time.delayedCall(2000, () => {
            console.log('BootScene finished. Ready to transition to the next scene (e.g., MainMenuScene).');
            // For this chunk, we'll just stay on the BootScene to show it's working.
            // In subsequent chunks, this would typically start a 'MainMenuScene' or 'GameScene'.
            // Example: this.scene.start('MainMenuScene');
        }, [], this);
    }
}