import Phaser from 'phaser';
import { BootScene } from './scenes/BootScene';
import { MainMenuScene } from './scenes/MainMenuScene';
import { GameplayScene } from './scenes/GameplayScene';
import { GameOverScene } from './scenes/GameOverScene';
import { CoreConfig } from './systems/CoreConfig';

const env = import.meta.env;

const width = Number(env.GAME_WIDTH) || CoreConfig.defaultWidth;
const height = Number(env.GAME_HEIGHT) || CoreConfig.defaultHeight;
const backgroundColor = env.GAME_BACKGROUND || CoreConfig.defaultBackground;
const debug = env.DEBUG === 'true';

export const gameConfig: Phaser.Types.Core.GameConfig = {
  type: Phaser.AUTO,
  width,
  height,
  backgroundColor,
  physics: {
    default: 'arcade',
    arcade: {
      gravity: { y: 0 },
      debug
    }
  },
  scene: [BootScene, MainMenuScene, GameplayScene, GameOverScene]
};