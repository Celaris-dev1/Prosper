import Phaser from 'phaser';
import PlayerController from './player_controller/PlayerController';

const config = {
  type: Phaser.CANVAS,
  width: 800,
  height: 600,
  scene: [GameScene],
  scale: {
    mode: Phaser.Scale.FIT
  }
};

class GameScene extends Phaser.Scene {
  private playerController: PlayerController;

  preload() {
    this.load.image('ship', 'assets/ship.png'); // Example asset load
    this.playerController = new PlayerController(this); // Initialize with scene context
  }

  create() {
    this.playerController.create(); // Ensure create is called on the controller
    this.cameras.main.startFollow(this.playerController.ship); // Example camera follow
  }

  update(time: number, delta: number) {
    this.playerController.update(time, delta);
  }
}

const game = new Phaser.Game(config);