import { Game } from 'phaser';
import { GameScene } from './scenes/GameScene';

const config: any = {
  type: Phaser.AUTO,
  parent: 'phaser-example',
  width: 800,
  height: 600,
  scene: [GameScene],
};

new Game(config);