import Phaser from 'phaser';
import { GAME_WIDTH, GAME_HEIGHT } from './config';
import { PongScene } from './scenes/PongScene';
import { COLORS } from './design_subagent';

export function createGame(): Phaser.Game {
  const config: Phaser.Types.Core.GameConfig = {
    type: Phaser.AUTO,
    width: GAME_WIDTH,
    height: GAME_HEIGHT,
    backgroundColor: COLORS.background,
    scene: [PongScene],
    physics: {
      default: 'arcade',
      arcade: {
        gravity: { x: 0, y: 0 },
        debug: false
      }
    }
  };
  return new Phaser.Game(config);
}