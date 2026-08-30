import Phaser from 'phaser';
import { GAME_WIDTH, GAME_HEIGHT, COLOR_PRIMARY } from './utils/constants';

/**
 * Temporary BootScene class. This will be moved to its own file (scenes/BootScene.ts)
 * in a subsequent chunk. It's included here to make `main.ts` a complete and valid file
 * for this chunk, satisfying the Phaser game configuration.
 */
class BootScene extends Phaser.Scene {
    constructor() {
        super('BootScene');
    }

    preload() {
        // In a real scenario, this scene would load global assets like fonts,
        // UI sprites, and then transition to a MenuScene.
        console.log('BootScene: Preloading assets...');
        // Example: Load a font (if using webfonts)
        // this.load.script('webfont', 'https://ajax.googleapis.com/ajax/libs/webfont/1.6.26/webfont.js');
    }

    create() {
        console.log('BootScene: Assets loaded. Starting game...');
        // In a real scenario, this would transition to the main menu scene.
        // For now, we just log.
        // this.scene.start('MenuScene'); // Will be implemented later
    }
}

/**
 * Main game configuration and initialization.
 * This file sets up the Phaser game instance with global settings
 * and registers the initial scenes.
 */
const config: Phaser.Types.Core.GameConfig = {
    type: Phaser.AUTO,
    width: GAME_WIDTH,
    height: GAME_HEIGHT,
    parent: 'game-container', // ID of the div element to inject the canvas into
    backgroundColor: COLOR_PRIMARY,
    scale: {
        mode: Phaser.Scale.FIT, // Scale the game to fit the screen
        autoCenter: Phaser.Scale.CENTER_BOTH, // Center the game canvas horizontally and vertically
    },
    scene: [
        BootScene, // The first scene to run, responsible for loading initial assets
        // Other scenes will be added here in subsequent chunks (e.g., MenuScene, GameScene)
    ],
    physics: {
        default: 'arcade',
        arcade: {
            debug: false, // Set to true for physics debugging
            gravity: { y: 0 }
        }
    },
    render: {
        pixelArt: true // For retro-style games
    }
};

// Create a new Phaser game instance
new Phaser.Game(config);

console.log('Phaser game initialized.');
console.log('API Base URL:', window.API_BASE_URL);