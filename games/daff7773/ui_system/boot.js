import Phaser from 'phaser';
import { GameScene } from './src/scenes/GameScene.js';
import { UIScene } from './ui_system/UIScene.js';

const config = {
  type: Phaser.AUTO,
  width: 800,
  height: 600,
  parent: 'game-container',
  backgroundColor: '#1d1d1d',
  scale: {
    mode: Phaser.Scale.FIT,
    autoCenter: Phaser.Scale.CENTER_BOTH
  },
  scene: [GameScene, UIScene]
};

new Phaser.Game(config);