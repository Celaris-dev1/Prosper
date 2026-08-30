import Phaser from 'phaser';
import { GAME_WIDTH, GAME_HEIGHT, GAME_TITLE } from './constants';
import { MainScene } from './scene';

const config: Phaser.Types.Core.GameConfig = {
    type: Phaser.AUTO,
    width: GAME_WIDTH,
    height: GAME_HEIGHT,
    title: GAME_TITLE,
    scene: [MainScene],
    scale: {
        mode: Phaser.Scale.FIT,
        autoCenter: Phaser.Scale.CENTER_BOTH
    }
};

// Initialize the game
const game = new Phaser.Game(config);
game.start('MainScene');

export default game;