import Phaser from 'phaser';
import { W, H, label, button, cfgOf, best, sfx } from '../../../ui_system/Ui';

export class MainMenuScene extends Phaser.Scene {
  constructor() { super('MainMenu'); }
  create() {
    const cfg = cfgOf(this);
    this.add.image(0, 0, 'sky').setOrigin(0).setDisplaySize(W, H);
    const far = this.add.tileSprite(0, 0, W, H, 'hills_far').setOrigin(0), near = this.add.tileSprite(0, 0, W, H, 'hills_near').setOrigin(0);
    this.add.tileSprite(0, 430, W, H - 430, 'ground').setOrigin(0);
    const r = this.add.image(220, 430, 'runner').setOrigin(0.5, 1); this.tweens.add({ targets: r, y: { from: 430, to: 330 }, duration: 520, yoyo: true, repeat: -1, ease: 'Sine.easeOut', repeatDelay: 700 });
    this.add.image(560, 430, 'block').setOrigin(0.5, 1).setScale(0.6, 0.7); this.add.image(760, 430, 'spike').setOrigin(0.5, 1).setScale(2, 1);
    this.events.on('update', () => { far.tilePositionX += 0.4; near.tilePositionX += 0.9; });
    label(this, W / 2, 130, cfg.title, 60, cfg.accent).setStroke('#000', 8);
    label(this, W / 2, 190, `Run ${cfg.course} m to the finish. Jump, double jump and slide.`, 17, '#ffffff');
    button(this, W / 2, 300, 'RUN', () => { sfx(this, 'confirmation_001'); this.scene.start('Game'); }, 'btn_big');
    label(this, W / 2, 500, 'SPACE / UP / tap to jump (twice for a double jump) · DOWN / S to slide', 14, '#ffffff');
    const b = best.get('runner'); if (b) label(this, W / 2, 24, 'BEST ' + b, 16, cfg.accent);
    this.input.keyboard?.once('keydown-ENTER', () => this.scene.start('Game')); this.input.keyboard?.once('keydown-SPACE', () => this.scene.start('Game'));
  }
}
