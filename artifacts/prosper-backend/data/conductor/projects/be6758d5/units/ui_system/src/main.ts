import Phaser from 'phaser';
import { PongScene } from './scenes/PongScene'; // Assuming PongScene is provided by core_gameplay unit
import { UIScene } from './scenes/UIScene';

const config: Phaser.Types.Core.GameConfig = {
    type: Phaser.AUTO,
    width: 800,
    height: 600,
    parent: 'game-container',
    backgroundColor: '#000000',
    physics: {
        default: 'arcade',
        arcade: {
            debug: false
        }
    },
    scale: {
        mode: Phaser.Scale.FIT,
        autoCenter: Phaser.Scale.CENTER_BOTH
    },
    scene: [PongScene, UIScene] // PongScene runs first, UIScene overlays it
};

// Ensure window.API_BASE_URL is set before game creation, though it's primarily for backend interaction
// and not directly used by this UI unit.
console.log('API Base URL:', window.API_BASE_URL);

new Phaser.Game(config);