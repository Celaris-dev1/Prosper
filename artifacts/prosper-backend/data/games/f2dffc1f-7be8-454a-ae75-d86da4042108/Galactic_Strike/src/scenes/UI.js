import Phaser from 'phaser';
import { COLORS, FONT_PRIMARY } from '../utils/Constants.js';

export default class UI extends Phaser.Scene {
  constructor() {
    super('UI');
  }

  create() {
    this.livesText = this.add.text(10, 10, 'Lives: 3', {
      fontFamily: FONT_PRIMARY,
      fontSize: '20px',
      color: COLORS.hudText,
      backgroundColor: COLORS.hudBg,
      padding: { x: 10, y: 5 }
    });

    this.scoreText = this.add.text(790, 10, 'Score: 0', {
      fontFamily: FONT_PRIMARY,
      fontSize: '20px',
      color: COLORS.hudText,
      backgroundColor: COLORS.hudBg,
      padding: { x: 10, y: 5 }
    }).setOrigin(1, 0);

    this.waveText = this.add.text(400, 10, 'Wave: 1', {
      fontFamily: FONT_PRIMARY,
      fontSize: '20px',
      color: COLORS.hudText,
      backgroundColor: COLORS.hudBg,
      padding: { x: 10, y: 5 }
    }).setOrigin(0.5, 0);

    // Listen to Game scene events
    this.scene.get('Game').events.on('updateHUD', this.updateHUD, this);
  }

  updateHUD(data) {
    if (data.lives !== undefined) {
      this.livesText.setText(`Lives: ${data.lives}`);
    }
    if (data.score !== undefined) {
      this.scoreText.setText(`Score: ${data.score}`);
    }
    if (data.wave !== undefined) {
      this.waveText.setText(`Wave: ${data.wave}`);
    }
  }
}