import Phaser from 'phaser';

export class MainMenuScene extends Phaser.Scene {
  constructor() {
    super('main_menu');
  }

  preload() {}

  create() {
    const { width, height } = this.scale;
    this.cameras.main.setBackgroundColor('#0a0a1a');
    const bg = this.add.tileSprite(0, 0, width, height, 'background').setOrigin(0, 0).setDepth(-5);
    bg.setTintFill(0x0a0a1a, 0x0a0a1a, 0x0f0f2a, 0x0f0f2a);
    this.tweens.add({ targets: bg, tilePositionY: -512, duration: 40000, repeat: -1 });

    // Decorative gem row, centred between the rules line and the start prompt
    const keys = ['tile_blue', 'tile_green', 'tile_grey', 'tile_purple', 'tile_red', 'tile_yellow'];
    keys.forEach((key, i) => {
      const img = this.add.image(width / 2 + (i - (keys.length - 1) / 2) * 64, height * 0.6, key).setScale(1.1);
      this.tweens.add({ targets: img, y: img.y - 8, duration: 700, delay: i * 110, yoyo: true, repeat: -1, ease: 'Sine.inOut' });
    });

    this.add.text(width / 2, height * 0.26, ((this.cache.json.get('config') || {}).title || 'GEM CASCADE'), {
      fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '64px', color: '#ffd83d', stroke: '#0a0a1a', strokeThickness: 10,
    }).setOrigin(0.5);
    this.add.text(width / 2, height * 0.38, 'Swap adjacent gems to clear lines of three', {
      fontFamily: 'Arial, sans-serif', fontSize: '22px', color: '#ffffff', stroke: '#0a0a1a', strokeThickness: 4,
    }).setOrigin(0.5);
    this.add.text(width / 2, height * 0.44, '4 in a row = blaster   L/T shape = colour bomb   5 in a row = line bomb', {
      fontFamily: 'Arial, sans-serif', fontSize: '16px', color: '#d4b86a', stroke: '#0a0a1a', strokeThickness: 3,
    }).setOrigin(0.5);

    const prompt = this.add.text(width / 2, height * 0.76, 'CLICK OR PRESS SPACE / ENTER TO START', {
      fontFamily: 'Arial, sans-serif', fontSize: '24px', color: '#7fd8ff', stroke: '#0a0a1a', strokeThickness: 5,
    }).setOrigin(0.5);
    this.tweens.add({ targets: prompt, alpha: 0.35, duration: 600, yoyo: true, repeat: -1 });
    this.add.text(width / 2, height - 16, 'Mouse or touch to drag swaps   -   Click gems to swap with neighbour', {
      fontFamily: 'Arial, sans-serif', fontSize: '14px', color: '#8a94b8', stroke: '#0a0a1a', strokeThickness: 3,
    }).setOrigin(0.5, 1);

    let started = false;
    const go = () => {
      if (started) return;
      started = true;
      if (this.cache.audio.exists('sfx_select')) this.sound.play('sfx_select', { volume: 0.5 });
      this.cameras.main.fadeOut(250);
      this.cameras.main.once('camerafadeoutcomplete', () => this.scene.start('game'));
    };
    this.input.keyboard?.once('keydown-SPACE', go);
    this.input.keyboard?.once('keydown-ENTER', go);
    this.input.once('pointerdown', go);
  }

  update() {}
}
