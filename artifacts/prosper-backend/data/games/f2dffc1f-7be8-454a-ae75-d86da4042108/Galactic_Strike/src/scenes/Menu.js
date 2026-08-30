import Phaser from 'phaser';
import { COLORS, FONT_PRIMARY } from '../utils/Constants.js';

export default class Menu extends Phaser.Scene {
  constructor() {
    super('Menu');
  }

  create() {
    this.add.image(400, 300, 'starfield').setAlpha(0.5);

    this.add.text(400, 200, 'GALACTIC STRIKE', {
      fontFamily: FONT_PRIMARY,
      fontSize: '48px',
      color: COLORS.primary,
      stroke: COLORS.secondary,
      strokeThickness: 4
    }).setOrigin(0.5);

    this.add.text(400, 280, 'Arrow Keys: Move\nSpace: Shoot', {
      fontFamily: FONT_PRIMARY,
      fontSize: '16px',
      color: COLORS.text,
      align: 'center'
    }).setOrigin(0.5);

    const startButton = this.add.text(400, 400, 'START', {
      fontFamily: FONT_PRIMARY,
      fontSize: '24px',
      color: COLORS.success,
      backgroundColor: COLORS.surface,
      padding: { x: 20, y: 10 }
    }).setOrigin(0.5).setInteractive({ useHandCursor: true });

    startButton.on('pointerdown', () => {
      this.scene.start('Game');
    });

    this.tweens.add({
      targets: startButton,
      scale: 1.1,
      duration: 500,
      yoyo: true,
      repeat: -1
    });
  }
}