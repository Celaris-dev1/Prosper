import Phaser from 'phaser';
import Preload from './scenes/Preload';
import Menu from './scenes/Menu';
import Game from './scenes/Game';
import GameOver from './scenes/GameOver';
import UI from './scenes/UI';
import Player from './entities/Player';
import Enemy from './entities/Enemy';
import Constants from './utils/Constants';

const config = {
    type: Phaser.AUTO,
    parent: 'game',
    width: 800,
    height: 600,
    scale: {
        mode: Phaser.Scale.FIT,
        autoCenter: Phaser.Scale.CENTER_BOTH
    },
    scene: [Preload, Menu, Game, GameOver, UI],
    physics: {
        default: 'arcade',
        arcade: {
            gravity: { y: 0 },
            debug: false
        }
    },
    input: {
        keyboard: true,
        mouse: true,
        touch: true
    },
    audio: {
        disableWebAudio: false
    },
    loader: {
        maxSize: 1048576
    }
};

const game = new Phaser.Game(config);

export default game;