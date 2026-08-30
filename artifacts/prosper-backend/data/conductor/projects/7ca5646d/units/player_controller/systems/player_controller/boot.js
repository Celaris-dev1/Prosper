import Phaser from 'phaser';
import { PlayerController } from './index.js';

document.addEventListener('DOMContentLoaded', () => {
    const config = {
        type: Phaser.CANVAS,
        width: 800,
        height: 600,
        scale: {
            mode: Phaser.Scale.FIT
        },
        scene: [GameScene]
    };

    class GameScene extends Phaser.Scene {
        constructor() {
            super('GameScene');
        }

        create() {
            this.playerController = new PlayerController(this);
            // Further scene setup will be added in later chunks
        }
    }

    const game = new Phaser.Game(config);
});