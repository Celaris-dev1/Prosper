import Phaser from '../phaser-shim';
import PlayerController from '../player_controller/PlayerController';

export default class GameScene extends Phaser.Scene {
  private playerController: PlayerController;

  preload() {
    this.load.image('ship', 'assets/ship.png'); // Example asset load
    this.playerController = new PlayerController(this); // Initialize with scene context
  }

  create() {
    const ship = this.add.sprite(400, 300, 'ship');
    this.playerController.setupInput(ship); // Setup player control
  }

  update(time: number, delta: number) {
    this.playerController.update(time, delta); // Update player controller
  }
}