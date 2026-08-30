import Phaser from 'phaser';
import { GameConfig } from './index';

/**
 * Central game configuration.
 * Reads environment variables for optional settings.
 */
export const gameConfig: Phaser.Types.Core.GameConfig = {
  type: Phaser.AUTO,
  parent: 'game-container',
  width: Number(process.env.GAME_WIDTH || 800),
  height: Number(process.env.GAME_HEIGHT || 600),
  backgroundColor: process.env.BG_COLOR || '#1a1a2e',
  scale: {
    mode: Phaser.Scale.FIT,
    autoCenter: Phaser.Scale.CENTER_BOTH,
  },
  physics: {
    default: 'arcade',
    arcade: {
      gravity: { x: 0, y: 0 },
      debug: process.env.DEBUG === 'true',
    },
  },
  scene: [],
};

export default gameConfig;