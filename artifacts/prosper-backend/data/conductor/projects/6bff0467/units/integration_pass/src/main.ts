import Phaser from 'phaser';
import { GameScene } from './scenes/GameScene';
import { DESIGN_CONSTANTS } from 'design-subagent';

const config: Phaser.Types.Core.GameConfig = {
  type: Phaser.AUTO,
  width: DESIGN_CONSTANTS.GAME_WIDTH,
  height: DESIGN_CONSTANTS.GAME_HEIGHT,
  parent: 'game-container',
  scene: [GameScene],
  physics: {
    default: 'arcade',
    arcade: {
      gravity: { x: 0, y: 0 },
      debug: process.env.PHASER_DEBUG === 'true'
    }
  },
  scale: {
    mode: Phaser.Scale.FIT,
    autoCenter: Phaser.Scale.CENTER_BOTH
  }
};

new Phaser.Game(config);