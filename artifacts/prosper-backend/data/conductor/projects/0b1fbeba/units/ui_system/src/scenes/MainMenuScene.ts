import Phaser from 'phaser';

export default class MainMenuScene extends Phaser.Scene {
  constructor() {
    super('MainMenu');
  }

  create() {
    // Title
    this.add.text(
      this.scale.width / 2,
      this.scale.height / 2 - 100,
      'Snake Eater Live',
      {
        fontSize: '48px',
        color: '#ffffff',
        fontStyle: 'bold'
      }
    ).setOrigin(0.5);

    // Start button
    const startButton = this.add.text(
      this.scale.width / 2,
      this.scale.height / 2 + 50,
      'Start',
      {
        fontSize: '32px',
        color: '#ffffff',
        backgroundColor: '#00aa00',
        padding: { x: 20, y: 10 }
      }
    ).setOrigin(0.5).setInteractive({ useHandCursor: true });

    startButton.on('pointerdown', () => {
      this.scene.start('Game');
    });
  }
}