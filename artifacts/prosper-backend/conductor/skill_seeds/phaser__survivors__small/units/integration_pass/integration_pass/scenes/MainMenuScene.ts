import Phaser from 'phaser';
import { W, H, label, button, cfgOf, best, sfx } from '../../../ui_system/Ui';

export class MainMenuScene extends Phaser.Scene {
  constructor() { super('MainMenu'); }
  create() {
    const cfg = cfgOf(this);
    this.add.image(0, 0, 'arena').setOrigin(0);
    this.add.image(0, 0, 'vignette').setOrigin(0).setDepth(1);
    this.add.image(W / 2 + 4, 372, 'hero_shadow').setDepth(4);
    const hero = this.add.image(W / 2, 360, 'hero');
    for (let i = 0; i < 22; i++) { const k = (['grunt', 'fast', 'tank'] as const)[i % 3], a = (i / 22) * Math.PI * 2, e = this.add.image(W / 2 + Math.cos(a) * 340, 360 + Math.sin(a) * 200, 'e_' + k).setAlpha(0.9).setDepth(3);
      this.tweens.add({ targets: e, x: W / 2 + Math.cos(a) * 90, y: 360 + Math.sin(a) * 60, duration: 2400 + i * 70, repeat: -1, ease: 'Sine.easeIn', repeatDelay: 300 }); }
    hero.setDepth(5);
    label(this, W / 2, 110, cfg.title, 64, cfg.accent).setStroke('#000', 8);
    label(this, W / 2, 168, `Survive ${cfg.minutes} minute${cfg.minutes === 1 ? '' : 's'}. You shoot on your own: just move.`, 17, '#cfd8f0');
    button(this, W / 2, 470, 'START', () => { sfx(this, 'confirmation_001'); this.scene.start('Game'); }, 'btn_big');
    label(this, W / 2, 515, 'WASD / arrows or hold the mouse to move · pick upgrades with 1 2 3 or a click', 13, '#9fb0d8');
    const b = best.get('survivors'); if (b) label(this, W / 2, 24, 'BEST ' + b, 16, cfg.accent);
    this.input.keyboard?.once('keydown-ENTER', () => this.scene.start('Game')); this.input.keyboard?.once('keydown-SPACE', () => this.scene.start('Game'));
  }
}
