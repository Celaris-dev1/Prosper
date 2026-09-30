import Phaser from 'phaser';

export class DeckBuilderScene extends Phaser.Scene {
  constructor() {
    super('deck_builder');
  }

  preload() {}

  create() {
    const { width, height } = this.scale;
    this.cameras.main.setBackgroundColor('#1d2b53');
    this.add.text(width / 2, height / 2 - 60, 'Deck Builder', { fontSize: '40px', color: '#ffffff' }).setOrigin(0.5);
    this.add.text(width / 2, height / 2 + 20, 'Press SPACE or click to play', { fontSize: '20px', color: '#ffec27' }).setOrigin(0.5);
    const go = () => this.scene.start('main_menu');
    this.input.keyboard?.once('keydown-SPACE', go);
    this.input.keyboard?.once('keydown-ENTER', go);
    this.input.once('pointerdown', go);
  }

  update() {}
}
