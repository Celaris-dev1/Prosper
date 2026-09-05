import Phaser from 'phaser';

/**
 * Heads‑up display showing score and lives.
 */
export class HUD extends Phaser.Scene {  preload() {
    // No assets needed for HUD; placeholder texture for safety.
    this.load.image('placeholder', 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAQAAAC1+jfqAAAAF0lEQVR4AWP8z8DAwMDAwMDAwMDAwMIAAB6hA+KXcZcAAAAASUVORK5CYII=');
  }

  create() {
    const { width } = this.scale;

    // Initialize registry values if they don't exist.
    if (this.registry.get('score') === undefined) this.registry.set('score', 0);
    if (this.registry.get('lives') === undefined) this.registry.set('lives', 3);

    // Score text (top‑left)
    this.scoreText = this.add.text(10, 10, `Score: ${this.registry.get('score')}`, {
      fontFamily: 'Arial',
      fontSize: '20px',
      color: '#ffffff'
    });

    // Lives text (top‑right)
    this.livesText = this.add.text(width - 10, 10, `Lives: ${this.registry.get('lives')}`, {
      fontFamily: 'Arial',
      fontSize: '20px',
      color: '#ffffff'
    }).setOrigin(1, 0);
  }

  update(_time: number, _delta: number) {
    // Refresh displayed values if they changed.
    const currentScore = this.registry.get('score');
    const currentLives = this.registry.get('lives');

    if (this.scoreText.text !== `Score: ${currentScore}`) {
      this.scoreText.setText(`Score: ${currentScore}`);
    }
    if (this.livesText.text !== `Lives: ${currentLives}`) {
      this.livesText.setText(`Lives: ${currentLives}`);
    }
  }

  constructor() {
    super({ key: 'HUD', active: true });
  }

  

  

  
}