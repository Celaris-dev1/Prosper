import Phaser from 'phaser';
import { COLORS, FONT_PRIMARY } from '../utils/Constants.js';

export default class GameOver extends Phaser.Scene {
  constructor() {
    super('GameOver');
  }

  init(data) {
    this.score = data.score || 0;
    this.win = data.win || false;
  }

  create() {
    this.add.image(400, 300, 'starfield').setAlpha(0.5);

    const title = this.win ? 'VICTORY!' : 'GAME OVER';
    this.add.text(400, 200, title, {
      fontFamily: FONT_PRIMARY,
      fontSize: '48px',
      color: this.win ? COLORS.success : COLORS.danger,
      stroke: COLORS.secondary,
      strokeThickness: 4
    }).setOrigin(0.5);

    this.add.text(400, 300, `Final Score: ${this.score}`, {
      fontFamily: FONT_PRIMARY,
      fontSize: '24px',
      color: COLORS.text
    }).setOrigin(0.5);

    const restartButton = this.add.text(400, 400, 'RESTART', {
      fontFamily: FONT_PRIMARY,
      fontSize: '24px',
      color: COLORS.primary,
      backgroundColor: COLORS.surface,
      padding: { x: 20, y: 10 }
    }).setOrigin(0.5).setInteractive({ useHandCursor: true });

    restartButton.on('pointerdown', () => {
      this.scene.start('Game');
    });

    this.tweens.add({
      targets: restartButton,
      scale: 1.1,
      duration: 500,
      yoyo: true,
      repeat: -1
    });
  }
}