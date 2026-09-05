import Phaser from 'phaser';
import { UIAction } from './menu.js';

/**
 * Game Over overlay scene.
 */
export class GameOver extends Phaser.Scene {  preload() {
    // Fallback texture for safety.
    this.load.image('placeholder', 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAQAAAC1+jfqAAAAF0lEQVR4AWP8z8DAwMDAwMDAwMDAwMIAAB6hA+KXcZcAAAAASUVORK5CYII=');
  }

  create() {
    const { width, height } = this.scale;

    // Dark semi‑transparent background
    const bg = this.add.rectangle(0, 0, width, height, 0x000000, 0.6)
      .setOrigin(0);

    const title = this.add.text(width / 2, height * 0.35, 'Game Over', {
      fontFamily: 'Arial',
      fontSize: '48px',
      color: '#ff4444'
    }).setOrigin(0.5);

    const restartBtn = this.add.text(width / 2, height * 0.55, 'Restart', {
      fontFamily: 'Arial',
      fontSize: '32px',
      color: '#00ff00',
      backgroundColor: '#000000'
    })
      .setOrigin(0.5)
      .setInteractive({ useHandCursor: true })
      .on('pointerdown', () => this.handleButtonPress(UIAction.RESTART_GAME));

    restartBtn.on('pointerover', () => restartBtn.setStyle({ color: '#ff0' }));
    restartBtn.on('pointerout', () => restartBtn.setStyle({ color: '#00ff00' }));

    // Keyboard shortcuts
    this.rKey = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.R);
    this.enterKey = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.ENTER);
  }

  update(_time: number, _delta: number) {
    if (Phaser.Input.Keyboard.JustDown(this.rKey) || Phaser.Input.Keyboard.JustDown(this.enterKey)) {
      this.handleButtonPress(UIAction.RESTART_GAME);
    }
  }

  constructor() {
    super({ key: 'GameOver', active: false });
  }

  

  

  

  /**
   * Validates and processes UI actions from the Game Over screen.
   * @param {string} action
   */
  handleButtonPress(action) {
    if (!Object.values(UIAction).includes(action)) {
      console.warn('Invalid UI action in GameOver:', action);
      return;
    }

    if (action === UIAction.RESTART_GAME) {
      // Reset registry values
      this.registry.set('score', 0);
      this.registry.set('lives', 3);
      // Stop GameOver and start the main game scene again
      this.scene.stop('GameOver');
      this.scene.start('Game');
    }
  }
}