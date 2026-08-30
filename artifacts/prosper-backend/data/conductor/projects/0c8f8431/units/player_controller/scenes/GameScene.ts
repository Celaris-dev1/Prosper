import Phaser from 'phaser';

export default class GameScene extends Phaser.Scene {
  constructor() {
    super('GameScene');
  }

  preload() {
    this.load.image('ship', 'assets/ship.png'); // Example asset path
  }

  create() {
    const ship = this.physics.add.sprite(400, 300, 'ship');
    this.cameras.main.startFollow(ship);
  }

  update(time, delta) {
    // Handle player movement and input here
  }
}