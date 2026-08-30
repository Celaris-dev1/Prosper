import './phaser-shim.js';
import { Game } from './Game.js';

window.addEventListener('load', () => {
    const config = {
        type: Phaser.CANVAS,
        width: 800,
        height: 600,
        scene: [Game],
        scale: {
            mode: Phaser.Scale.FIT
        }
    };
    new Phaser.Game(config);
});