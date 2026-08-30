import { GameOverScene } from './game_over_scene';
import { RestartHandler } from './restart_handler';
import { ScoreDisplay } from './score_display';

const config = {
    type: Phaser.CANVAS,
    width: 800,
    height: 600,
    scale: {
        mode: Phaser.Scale.FIT
    },
    scene: [GameOverScene]
};

const game = new Phaser.Game(config);

RestartHandler.init(game);
ScoreDisplay.init(game);