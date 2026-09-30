import Phaser from 'phaser';

export class MainMenuScene extends Phaser.Scene {
  constructor() {
    super('main_menu');
  }

  preload() {}

  create() {
    const { width, height } = this.scale;
    this.cameras.main.setBackgroundColor('#1d2b53');
    this.add.text(width / 2, height / 2 - 60, 'Grave Hand', { fontSize: '40px', color: '#ffffff' }).setOrigin(0.5);
    this.add.text(width / 2, height / 2 + 20, 'Press SPACE or click to play', { fontSize: '20px', color: '#ffec27' }).setOrigin(0.5);
    const go = () => this.scene.start('battle_field');
    this.input.keyboard?.once('keydown-SPACE', go);
    this.input.keyboard?.once('keydown-ENTER', go);
    this.input.once('pointerdown', go);
    this.input.keyboard?.on('keydown-1', () => this.scene.start('deck_builder'));
  }

  update() {}
}
