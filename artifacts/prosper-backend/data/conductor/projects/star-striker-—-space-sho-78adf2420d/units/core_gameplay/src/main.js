import Phaser from 'phaser';
import config from './config.js';
import GameScene from './scenes/GameScene.js';

// Add the scene to the config
config.scene = [GameScene];

// Create the game instance
new Phaser.Game(config);