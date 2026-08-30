import Phaser from 'phaser';
import MenuScene from './scenes/MenuScene.js';
import UIScene from './scenes/UIScene.js';
// Import GameScene from core_gameplay (assumed path)
import GameScene from '../core_gameplay/src/scenes/GameScene.js';

const config: Phaser.Types.Core.GameConfig = {
    type: Phaser.AUTO,
    width: 800,
    height: 600,
    parent: 'game-container',
    scale: {
        mode: Phaser.Scale.FIT,
        autoCenter: Phaser.Scale.CENTER_BOTH
    },
    scene: [MenuScene, GameScene, UIScene],
    physics: {
        default: 'arcade',
        arcade: {
            debug: false
        }
    }
};

new Phaser.Game(config);