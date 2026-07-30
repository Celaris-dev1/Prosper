import { Scene } from 'phaser';
import { config } from '../config';

export class Preload extends Scene {
  constructor() {
    super('Preload');
  }

  preload() {
    this.load.image('starfield', 'assets/starfield.png');
    this.load.image('ship', 'assets/ship.png');
    this.load.image('enemy', 'assets/enemy.png');
    this.load.image('power-up', 'assets/power-up.png');
  }

  create() {
    this.scene.start('Menu');
  }
}