import Phaser from 'phaser';
import { GameScene } from './scenes/GameScene';
import { DESIGN_CONFIG } from './integrations';

const config: Phaser.Types.Core.GameConfig = {
  type: Phaser.AUTO,
  width: DESIGN_CONFIG.width || 800,
  height: DESIGN_CONFIG.height || 600,
  physics: {
    default: 'arcade',
    arcade: {
      gravity: { y: 0 },
      debug: false,
    },
  },
  scene: [GameScene],
};

new Phaser.Game(config);