import * as Phaser from 'phaser';

export default class MenuScene extends Phaser.Scene {
  constructor() {
    super('MenuScene');
  }

  preload(): void {
    // Load any assets needed for the menu
    this.load.image('logo', 'assets/logo.png');
    this.load.audio('click', 'assets/click.wav');
  }

  create(): void {
    const { width, height } = this.scale;

    // Background
    this.add.rectangle(width / 2, height / 2, width, height, 0x1a1a2e);

    // Title
    this.add.text(width / 2, height * 0.3, 'Pipeline Phaser Gate Test', {
      fontSize: '48px',
      color: '#e94560',
      fontStyle: 'bold'
    }).setOrigin(0.5);

    // Start button
    const startButton = this.add.text(width / 2, height * 0.6, 'Start Game', {
      fontSize: '32px',
      color: '#0f3460',
      backgroundColor: '#e94560',
      padding: { x: 20, y: 10 }
    }).setOrigin(0.5).setInteractive({ useHandCursor: true });

    startButton.on('pointerdown', () => {
      this.sound.play('click');
      this.scene.start('GameScene');
    });

    // High score button (placeholder)
    const highScoresButton = this.add.text(width / 2, height * 0.75, 'High Scores', {
      fontSize: '24px',
      color: '#e94560',
      backgroundColor: '#16213e',
      padding: { x: 15, y: 8 }
    }).setOrigin(0.5).setInteractive({ useHandCursor: true });

    highScoresButton.on('pointerdown', () => {
      this.scene.start('HighScoresScene');
    });
  }
}