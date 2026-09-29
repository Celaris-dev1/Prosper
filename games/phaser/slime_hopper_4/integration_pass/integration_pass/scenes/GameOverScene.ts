import Phaser from 'phaser';

export class GameOverScene extends Phaser.Scene {
  constructor() {
    super('game_over');
  }

  preload() {}

  create(data: { score?: number; won?: boolean; message?: string } = {}) {
    const { width, height } = this.scale;
    this.cameras.main.setBackgroundColor('#000000');
    const head = data.message || (data.won ? 'You Win!' : 'Game Over');
    this.add.text(width / 2, height / 2 - 60, head, { fontSize: '40px', color: '#ffffff' }).setOrigin(0.5);
    this.add.text(width / 2, height / 2, 'Score: ' + (data.score ?? 0), { fontSize: '24px', color: '#ffec27' }).setOrigin(0.5);
    this.add.text(width / 2, height / 2 + 50, 'Press SPACE or click to continue', { fontSize: '18px', color: '#c2c3c7' }).setOrigin(0.5);
    const go = () => this.scene.start('main_menu');
    this.input.keyboard?.once('keydown-SPACE', go);
    this.input.once('pointerdown', go);
  }

  update() {}
}
