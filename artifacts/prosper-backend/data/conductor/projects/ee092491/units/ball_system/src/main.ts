import Phaser from 'phaser';
import { PongScene } from './scenes/PongScene';

const config: Phaser.Types.Core.GameConfig = {
    type: Phaser.AUTO,
    width: 800,
    height: 600,
    backgroundColor: '#000000',
    parent: 'game-container', // Or leave empty if Phaser creates its own canvas
    scene: [PongScene],
    scale: {
        mode: Phaser.Scale.FIT,
        autoCenter: Phaser.Scale.CENTER_BOTH,
    },
    physics: {
        default: 'arcade',
        arcade: {
            debug: false
        }
    }
};

// window.API_BASE_URL is set in index.html
const API_BASE_URL = window.API_BASE_URL || 'http://localhost:8000';
console.log('API Base URL:', API_BASE_URL);

const game = new Phaser.Game(config);