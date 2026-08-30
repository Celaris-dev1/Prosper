import Phaser from 'phaser';

const config = {
  type: Phaser.CANVAS,
  width: 800,
  height: 600,
  scale: {
    mode: Phaser.Scale.FIT
  },
  scene: [GameScene]
};

const game = new Phaser.Game(config);

import('./GameScene.ts').then(module => {
  game.scene.add('GameScene', module.GameScene);
});