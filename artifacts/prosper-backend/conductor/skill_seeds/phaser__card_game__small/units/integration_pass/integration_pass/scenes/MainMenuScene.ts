import Phaser from 'phaser';

export class MainMenuScene extends Phaser.Scene {
  constructor() {
    super('main_menu');
  }

  preload() {}

  create() {
    const { width, height } = this.scale;
    this.cameras.main.setBackgroundColor('#0a1a0a');
    this.add.rectangle(0, 0, width, height, 0x2a4a2a).setOrigin(0);

    this.add.text(width / 2, height * 0.24, ((this.cache.json.get('config') || {}).title || 'BLADE & DECK'), {
      fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '60px', color: '#7fd8ff', stroke: '#0b0820', strokeThickness: 10,
    }).setOrigin(0.5);
    this.add.text(width / 2, height * 0.36, 'A card battler where suits are your weapons', {
      fontFamily: 'Arial, sans-serif', fontSize: '18px', color: '#ffffff', stroke: '#0b0820', strokeThickness: 4,
    }).setOrigin(0.5);
    this.add.text(width / 2, height * 0.42, 'Spades = Attack  |  Clubs = Heavy  |  Hearts = Heal  |  Diamonds = Block', {
      fontFamily: 'Arial, sans-serif', fontSize: '15px', color: '#c9d6e8', stroke: '#0b0820', strokeThickness: 3,
    }).setOrigin(0.5);
    const prompt = this.add.text(width / 2, height * 0.48, 'PRESS SPACE OR CLICK TO START', {
      fontFamily: 'Arial, sans-serif', fontSize: '24px', color: '#ffe47a', stroke: '#0b0820', strokeThickness: 5,
    }).setOrigin(0.5);
    this.tweens.add({ targets: prompt, alpha: 0.35, duration: 600, yoyo: true, repeat: -1 });
    this.add.text(width / 2, height * 0.56, 'Click a card or press 1-5 to play. End Turn with mouse or E key.', {
      fontFamily: 'Arial, sans-serif', fontSize: '14px', color: '#c9d6e8', stroke: '#0b0820', strokeThickness: 3,
    }).setOrigin(0.5);
    let best = 0;
    try { best = Number(localStorage.getItem('blade_deck_best')) || 0; } catch { /* storage blocked */ }
    this.add.text(width / 2, height - 36, 'BEST ' + best, {
      fontFamily: 'Arial, sans-serif', fontSize: '14px', color: '#c9d6e8', stroke: '#0b0820', strokeThickness: 3,
    }).setOrigin(0.5, 1);
    this.add.text(width / 2, height - 12, 'Slay the boss die to win!', {
      fontFamily: 'Arial, sans-serif', fontSize: '14px', color: '#c9d6e8', stroke: '#0b0820', strokeThickness: 3,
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
