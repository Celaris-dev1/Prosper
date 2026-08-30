import Phaser from './phaser-shim';
import PlayerController from './PlayerController';

const config = {
  type: Phaser.CANVAS,
  width: 800,
  height: 600,
  scale: {
    mode: Phaser.Scale.FIT
  },
  scene: [GameScene]
};

class GameScene extends Phaser.Scene {
  private playerController: PlayerController;

  constructor() {
    super('GameScene');
    this.playerController = new PlayerController(this);
  }

  preload() {
    // Load assets here
  }

  create() {
    this.playerController.init();
  }

  update(time, delta) {
    this.playerController.update(time, delta);
  }
}

const game = new Phaser.Game(config);