import Phaser from 'phaser';
import { GameScene } from './scenes/GameScene';
import { gameConfig } from './config';

// Merge scene into config
const config: Phaser.Types.Core.GameConfig = {
  ...gameConfig,
  scene: [GameScene],
};

new Phaser.Game(config);