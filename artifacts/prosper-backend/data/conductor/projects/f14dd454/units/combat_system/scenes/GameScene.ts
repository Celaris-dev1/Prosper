import Phaser from 'phaser';

export default class GameScene extends Phaser.Scene {
  constructor() {
    super('GameScene');
  }

  preload() {
    // Load assets here
  }

  create() {
    // Initialize game objects here
    console.log('Game Scene Created');
  }

  update(time, delta) {
    // Game logic updates here
  }
}