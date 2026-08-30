import { Game } from './scenes/GameScene.js';

document.addEventListener('DOMContentLoaded', () => {
    const config = {
        type: Phaser.CANVAS,
        width: 800,
        height: 600,
        scale: {
            mode: Phaser.Scale.FIT
        },
        scene: [Game]
    };

    new Phaser.Game(config);
});