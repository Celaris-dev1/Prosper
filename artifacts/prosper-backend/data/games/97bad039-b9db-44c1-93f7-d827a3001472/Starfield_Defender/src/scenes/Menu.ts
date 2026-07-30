import { Scene } from 'phaser';
import { config } from '../config';

export class Menu extends Scene {
  constructor() {
    super('Menu');
  }

  create() {
    const startButton = this.add.text(100, 100, 'Start', {
      fontSize: 24,
      fill: '#ffffff'
    });
    startButton.setOrigin(0.5, 0.5);
    startButton.setPosition(400, 300);
    startButton.setInteractive();

    startButton.on('pointerdown', () => {
      this.scene.start('Game');
    });
  }
}