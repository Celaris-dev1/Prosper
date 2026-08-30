import Phaser from 'phaser';
import { gameConfig } from './config';
import { GameScene } from './scenes/GameScene';

new Phaser.Game({
  ...gameConfig,
  scene: [GameScene]
});