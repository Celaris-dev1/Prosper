import Phaser from 'phaser';

export class GameOverScreen extends Phaser.Scene {  preload() {
    this.load.image('hint_wall_tile', 'assets/downloaded/hint_wall_tile/walls_x.png');
    this.load.image('hint_floor_tile', 'assets/downloaded/hint_floor_tile/Tiled%20Floor%20Texture_0.png');
    this.load.image('hint_exit_door', 'assets/downloaded/hint_exit_door/exit_1.png');
  }

  create() {
    const { width, height } = this.scale;

    // Dark overlay
    this.add.rectangle(width / 2, height / 2, width, height, 0x000000, 0.7);

    // Game Over text
    this.add.text(width / 2, height / 2 - 50, 'Game Over', {
      fontSize: '32px',
      color: '#ff0000'
    }).setOrigin(0.5);

    // Restart button
    this.add.text(width / 2, height / 2 + 20, 'Restart', {
      fontSize: '24px',
      color: '#00ff00'
    })
      .setOrigin(0.5)
      .setInteractive({ useHandCursor: true })
      .on('pointerdown', () => {
        this.scene.stop('GameOverScreen');
        this.scene.start('GameScene');
      });
  }

  update(_time: number, _delta: number) {
    // Deterministic scaffold (v1.txt §1.2). Replace with per-frame logic.
    // The body MUST do real work — input polling, movement, collision, scoring,
    // or wired helper calls. An empty body is rejected at merge as a dead stub.
  }

  constructor() {
    super({ key: 'GameOverScreen' });
  }

  
}