import { Scene } from 'phaser';
import { config } from '../config';

export class GameOver extends Scene {
  constructor() {
    super('GameOver');
  }

  create() {
    const restartButton = this.add.text(100, 100, 'Restart', {
      fontSize: 24,
      fill: '#ffffff'
    });
    restartButton.setOrigin(0.5, 0.5);
    restartButton.setPosition(400, 300);
    restartButton.setInteractive();

    restartButton.on('pointerdown', () => {
      this.scene.start('Menu');
    });

    this.add.text(10, 10, `Game Over!`, {
      fontSize: 24,
      fill: '#ffffff'
    });

    this.add.text(10, 40, `Score: ${this.score}`, {
      fontSize: 24,
      fill: '#ffffff'
    });

    this.add.text(10, 70, `Lives: ${this.lives}`, {
      fontSize: 24,
      fill: '#ffffff'
    });
  }
}