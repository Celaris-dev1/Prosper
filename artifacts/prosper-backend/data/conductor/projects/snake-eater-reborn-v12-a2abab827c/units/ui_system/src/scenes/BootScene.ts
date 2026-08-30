/**
 * src/scenes/BootScene.ts
 *
 * The BootScene is the first scene loaded when the game starts.
 * Its primary responsibility is to load initial assets (like loading bar graphics,
 * global UI elements, or fonts) and then transition to the main game scene.
 */

import Phaser from 'phaser';

export class BootScene extends Phaser.Scene {
    constructor() {
        super('BootScene');
    }

    /**
     * Preload method for loading assets required by this scene or subsequent scenes.
     * In this initial setup, it's kept minimal.
     */
    preload(): void {
        console.log('BootScene: Preloading assets...');
        // Example: Load a placeholder image or font if needed for a loading screen
        // this.load.image('logo', 'assets/logo.png');
        // this.load.bitmapFont('font', 'assets/fonts/font.png', 'assets/fonts/font.xml');
    }

    /**
     * Create method, called once all assets in preload have been loaded.
     * This is where the scene transitions to the main game scene.
     */
    create(): void {
        console.log('BootScene: Assets loaded. Starting GameScene...');
        // Transition to the main game scene provided by the core_gameplay unit.
        // 'GameScene' is the key defined in src/main.ts for the GameScene class.
        this.scene.start('GameScene');
    }
}