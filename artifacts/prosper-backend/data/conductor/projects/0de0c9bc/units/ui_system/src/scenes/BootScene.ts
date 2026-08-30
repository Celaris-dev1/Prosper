import Phaser from 'phaser';

/**
 * The BootScene is responsible for preloading initial assets
 * and transitioning to the main game scene.
 */
export class BootScene extends Phaser.Scene {
    constructor() {
        super('BootScene');
    }

    preload(): void {
        console.log('BootScene: Preloading assets...');
        // In a real game, you would load assets here, e.g.:
        // this.load.image('background', 'assets/images/background.png');
        // this.load.spritesheet('snake', 'assets/sprites/snake.png', { frameWidth: 16, frameHeight: 16 });
    }

    create(): void {
        console.log('BootScene: Assets loaded. Starting GameScene...');
        // For now, we'll just log and then transition to a placeholder GameScene.
        // The actual GameScene will be implemented in a later chunk.
        this.scene.start('GameScene'); // 'GameScene' will be defined later
    }
}