import Phaser from './phaser-shim';
import { GameScene } from './src/main';

const config = {
  type: Phaser.AUTO,
  width: 800,
  height: 600,
  scene: GameScene,
};

new Phaser.Game(config);