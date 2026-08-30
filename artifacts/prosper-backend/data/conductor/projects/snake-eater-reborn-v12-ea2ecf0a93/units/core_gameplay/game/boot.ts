import Phaser from 'phaser';

Phaser.Game({
  type: Phaser.AUTO,
  parent: 'game',
  width: 800,
  height: 600,
  scene: [GameScene],
  scale: {
    mode: Phaser.Scale.FIT
  }
});