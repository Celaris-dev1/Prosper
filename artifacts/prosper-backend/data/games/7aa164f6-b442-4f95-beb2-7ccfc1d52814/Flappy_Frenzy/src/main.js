import Phaser from 'phaser';
import Preload from './scenes/Preload';
import Menu from './scenes/Menu';
import Race from './scenes/Race';
import Results from './scenes/Results';

const config = {
    type: Phaser.AUTO,
    parent: 'game',
    width: 800,
    height: 600,
    scene: [Preload, Menu, Race, Results],
    physics: {
        default: 'arcade',
        arcade: {
            gravity: { y: 1000 },
            debug: false
        }
    },
    scale: {
        mode: Phaser.Scale.FIT,
        autoCenter: Phaser.Scale.CENTER_BOTH
    },
    input: {
        activePointerId: 0
    }
};

const game = new Phaser.Game(config);

export default game;
