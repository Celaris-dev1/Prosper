// src/scenes/BootScene.ts
// A simple scene to handle initial asset loading and game setup.

import Phaser from 'phaser';

/**
 * The BootScene is responsible for loading initial assets (like a loading bar,
 * background, or basic UI elements) and transitioning to the main menu or game scene.
 */
export class BootScene extends Phaser.Scene {
    constructor() {
        super({ key: 'BootScene' });
    }

    /**
     * Preload method for loading assets.
     * In this scene, we might load a loading bar or a splash screen image.
     */
    preload(): void {
        console.log('BootScene: Preloading assets...');
        // Example: Load a simple image for a splash screen or loading bar background
        // this.load.image('splash', 'assets/splash.png');

        // For now, just simulate a delay or show a simple text
        const loadingText = this.add.text(
            this.cameras.main.width / 2,
            this.cameras.main.height / 2,
            'Loading...',
            { font: '32px Arial', fill: '#ffffff' }
        );
        loadingText.setOrigin(0.5);
    }

    /**
     * Create method, called once all assets in preload are loaded.
     */
    create(): void {
        console.log('BootScene: Assets loaded. Transitioning to next scene...');

        // Example: Fade out loading text and transition to a MenuScene or GameScene
        // For this initial chunk, we'll just log and indicate readiness.
        // In future chunks, this would transition to a MenuScene or directly to GameScene.
        this.add.text(
            this.cameras.main.width / 2,
            this.cameras.main.height / 2 + 50,
            'Game Ready!',
            { font: '24px Arial', fill: '#00ff00' }
        ).setOrigin(0.5);

        // Simulate a short delay before transitioning (e.g., to a MenuScene)
        this.time.delayedCall(2000, () => {
            console.log('BootScene: Transition complete. Next scene would load here.');
            // Example: this.scene.start('MenuScene');
            // For now, we'll just leave it on the "Game Ready!" screen.
        }, [], this);
    }
}