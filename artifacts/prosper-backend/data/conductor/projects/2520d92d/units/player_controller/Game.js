import Phaser from 'phaser';

export class Game extends Phaser.Game {
  constructor() {
    super({
      type: Phaser.CANVAS,
      parent: 'game',
      width: 800,
      height: 600,
      scene: [GameScene],
      scale: {
        mode: Phaser.Scale.FIT
      }
    });
  }
}

class GameScene extends Phaser.Scene {
  constructor() {
    super('GameScene');
  }

  preload() {
    // Load assets here
  }

  create() {
    // Initialize game logic here
  }

  update(time, delta) {
    // Update game state here
  }
}