import Phaser from 'phaser';

export class BootScene extends Phaser.Scene {
  preload() {
    this.load.setBaseURL('assets/');
    this.load.image('logo', 'logo.png');
    // Load other essential assets here
  }

  create() {
    this.scene.start('MenuScene');
  }
}