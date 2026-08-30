/**
 * main.ts
 *
 * This is the main entry point for the Snake Eater Reborn game.
 * It initializes the Phaser game instance and defines the global game configuration,
 * including the scenes from both the UI system and the core gameplay.
 */

import Phaser from 'phaser';
import { BootScene } from './scenes/BootScene.js';
// Assuming core_gameplay unit exports GameScene from its scenes directory.
// The relative path accounts for the unit structure: ui_system/src/main.ts -> core_gameplay/src/scenes/GameScene.ts
import { GameScene } from '../../core_gameplay/src/scenes/GameScene.js';

/**
 * Configuration for the Phaser game instance.
 */
const gameConfig: Phaser.Types.Core.GameConfig = {
    type: Phaser.AUTO, // Automatically detect WebGL or Canvas
    width: 800,        // Game width
    height: 600,       // Game height
    backgroundColor: '#333333', // Dark background for the desert theme
    parent: 'game-container', // ID of the DOM element to add the canvas to (Phaser creates one if not found)
    scale: {
        mode: Phaser.Scale.FIT, // Scale the game to fit the screen
        autoCenter: Phaser.Scale.CENTER_BOTH // Center the game canvas horizontally and vertically
    },
    physics: {
        default: 'arcade', // Use Arcade Physics for simple collision detection
        arcade: {
            debug: false, // Set to true for debugging physics bodies
            gravity: { y: 0 } // No gravity for a top-down snake game
        }
    },
    scene: [
        BootScene, // The initial scene to load assets and transition
        GameScene  // The main game scene from the core_gameplay unit
    ]
};

/**
 * Creates a new Phaser Game instance with the defined configuration.
 * This starts the game engine and loads the initial scene.
 */
new Phaser.Game(gameConfig);