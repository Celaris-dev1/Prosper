import PlayerController from './player-controller.ts';
import GameScene from './scenes/GameScene.ts';

const config = {
    type: Phaser.CANVAS,
    width: 800,
    height: 600,
    scale: {
        mode: Phaser.Scale.FIT
    },
    scene: [GameScene]
};

const game = new Phaser.Game(config);
new PlayerController(game);