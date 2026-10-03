import Phaser from 'phaser';

export class MainMenuScene extends Phaser.Scene {
  constructor() {
    super('main_menu');
  }

  preload() {}

  create() {
    const { width, height } = this.scale;
    this.cameras.main.setBackgroundColor('#1a120d');

    // Dungeon background
    const bg = this.add.tileSprite(0, 0, width, height, 'floor_floor').setOrigin(0).setDepth(-1);
    bg.setScale(48 / 16);

    this.add.text(width / 2, height * 0.22, ((this.cache.json.get('config') || {}).title || 'DUNGEON DELVE'), {
      fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '60px', color: '#8bc34a', stroke: '#1a120d', strokeThickness: 10,
    }).setOrigin(0.5);

    this.add.text(width / 2, height * 0.34, 'Delve through 3 dungeon floors', {
      fontFamily: 'Arial, sans-serif', fontSize: '18px', color: '#ffffff', stroke: '#1a120d', strokeThickness: 4,
    }).setOrigin(0.5);
    this.add.text(width / 2, height * 0.39, 'Defeat the boss to escape', {
      fontFamily: 'Arial, sans-serif', fontSize: '18px', color: '#ffffff', stroke: '#1a120d', strokeThickness: 4,
    }).setOrigin(0.5);

    const prompt = this.add.text(width / 2, height * 0.52, 'PRESS SPACE OR CLICK TO START', {
      fontFamily: 'Arial, sans-serif', fontSize: '24px', color: '#ffe47a', stroke: '#1a120d', strokeThickness: 5,
    }).setOrigin(0.5);
    this.tweens.add({ targets: prompt, alpha: 0.35, duration: 600, yoyo: true, repeat: -1 });

    this.add.text(width / 2, height - 12, 'WASD / Arrows to move   -   Space to attack   -   Find key + open door', {
      fontFamily: 'Arial, sans-serif', fontSize: '14px', color: '#c9d6e8', stroke: '#1a120d', strokeThickness: 3,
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
