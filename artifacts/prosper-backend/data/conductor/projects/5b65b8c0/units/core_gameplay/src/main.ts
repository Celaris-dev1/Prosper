import Phaser from 'phaser';
import GameScene from './scenes/GameScene';

const config: Phaser.Types.Core.GameConfig = {
    type: Phaser.AUTO,
    width: 800,
    height: 450,
    parent: 'game-container',
    physics: {
        default: 'arcade',
        arcade: {
            gravity: { y: 1000 },
            debug: false
        }
    },
    scale: {
        mode: Phaser.Scale.FIT,
        autoCenter: Phaser.Scale.CENTER_BOTH,
        zoom: 1
    },
    scene: [GameScene]
};

const game = new Phaser.Game(config);

// Expose API_BASE_URL for potential future use, though not directly used in this unit.
declare global {
    interface Window {
        API_BASE_URL: string;
    }
}

console.log('Phaser game initialized.');
console.log('API_BASE_URL from window:', window.API_BASE_URL);