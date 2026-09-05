import Phaser from 'phaser';

/**
 * @enum {string}
 * UI actions that can be triggered from menus.
 */
export const UIAction = Object.freeze({
  START_GAME: 'START_GAME',
  RESTART_GAME: 'RESTART_GAME'
});

/**
 * Simple sanitization to prevent script injection in UI text.
 * Escapes <, >, &, ", and ' characters.
 * @param {string} str
 * @returns {string}
 */
function sanitize(str) {
  const map = {
    '&': '&amp;',
    '<': '&lt;',
    '>': '&gt;',
    '"': '&quot;',
    "'": '&#39;'
  };
  return String(str).replace(/[&<>"']/g, m => map[m]);
}

/**
 * Validates that the provided action is a known UIAction.
 * @param {*} action
 * @returns {boolean}
 */
function isValidAction(action) {
  return Object.values(UIAction).includes(action);
}

/**
 * Main menu scene.
 */
export class MainMenu extends Phaser.Scene {  preload() {
    // Load a fallback texture in case assets are missing.
    this.load.image('placeholder', 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAQAAAC1+jfqAAAAF0lEQVR4AWP8z8DAwMDAwMDAwMDAwMIAAB6hA+KXcZcAAAAASUVORK5CYII=');
  }

  create() {
    const { width, height } = this.scale;

    // Title
    const titleText = sanitize('Phaser Platformer');
    this.add.text(width / 2, height * 0.3, titleText, {
      fontFamily: 'Arial',
      fontSize: '48px',
      color: '#ffffff'
    }).setOrigin(0.5);

    // Start button
    const startLabel = sanitize('Start Game');
    const startBtn = this.add.text(width / 2, height * 0.5, startLabel, {
      fontFamily: 'Arial',
      fontSize: '32px',
      color: '#00ff00',
      backgroundColor: '#000000'
    })
      .setOrigin(0.5)
      .setInteractive({ useHandCursor: true })
      .on('pointerdown', () => this.handleButtonPress(UIAction.START_GAME));

    // Simple hover effect
    startBtn.on('pointerover', () => startBtn.setStyle({ color: '#ff0' }));
    startBtn.on('pointerout', () => startBtn.setStyle({ color: '#00ff00' }));

    // Keyboard shortcuts
    this.spaceKey = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.SPACE);
    this.enterKey = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.ENTER);
  }

  update(_time: number, _delta: number) {
    if (Phaser.Input.Keyboard.JustDown(this.spaceKey) || Phaser.Input.Keyboard.JustDown(this.enterKey)) {
      this.handleButtonPress(UIAction.START_GAME);
    }
  }

  constructor() {
    super({ key: 'MainMenu', active: false });
  }

  

  

  

  /**
   * Validates and processes UI actions from the main menu.
   * @param {string} action
   */
  handleButtonPress(action) {
    if (!isValidAction(action)) {
      console.warn('Invalid UI action in MainMenu:', action);
      return;
    }

    if (action === UIAction.START_GAME) {
      // Reset registry values
      this.registry.set('score', 0);
      this.registry.set('lives', 3);
      // Start the main game scene
      this.scene.start('Game');
    }
  }
}