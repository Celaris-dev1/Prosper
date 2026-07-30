import Phaser from 'phaser';
import { Constants } from './utils/Constants.js';
import { Preload } from './scenes/Preload.js';
import { Menu } from './scenes/Menu.js';
import { Play } from './scenes/Play.js';
import { UI } from './scenes/UI.js';
import { GameOver } from './scenes/GameOver.js';

const config = {
    type: Phaser.AUTO,
    width: Constants.GAME_WIDTH,
    height: Constants.GAME_HEIGHT,
    parent: 'game-container',
    backgroundColor: Constants.PALETTE.background,
    scale: {
        mode: Phaser.Scale.FIT,
        autoCenter: Phaser.Scale.CENTER_BOTH,
        width: Constants.GAME_WIDTH,
        height: Constants.GAME_HEIGHT
    },
    physics: {
        default: 'arcade',
        arcade: {
            gravity: { y: Constants.GRAVITY },
            debug: false
        }
    },
    scene: [Preload, Menu, Play, UI, GameOver],
    pixelArt: true
};

const game = new Phaser.Game(config);

export { game };