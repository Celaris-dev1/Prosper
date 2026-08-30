import Phaser from 'phaser';

export default class MenuScene extends Phaser.Scene {
  constructor() {
    super('MenuScene');
  }

  create(): void {
    // Title
    this.add.text(400, 200, 'SNAKE EATER', {
      fontSize: '64px',
      fontFamily: 'Arial, sans-serif',
      color: '#00ff00'
    }).setOrigin(0.5);

    // Start button
    const startButton = this.add.text(400, 320, 'START GAME', {
      fontSize: '32px',
      fontFamily: 'Arial, sans-serif',
      color: '#ffffff',
      backgroundColor: '#333333',
      padding: { x: 20, y: 10 }
    }).setOrigin(0.5).setInteractive({ useHandCursor: true });

    startButton.on('pointerdown', () => {
      this.scene.start('GameScene');
    });

    // Instructions hint
    this.add.text(400, 450, 'Use arrow keys to move', {
      fontSize: '16px',
      fontFamily: 'Arial, sans-serif',
      color: '#aaaaaa'
    }).setOrigin(0.5);
  }
}