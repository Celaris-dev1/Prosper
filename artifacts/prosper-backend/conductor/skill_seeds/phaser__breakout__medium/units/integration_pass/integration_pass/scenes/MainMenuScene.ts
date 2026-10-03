import Phaser from 'phaser';
import { W, H, label, button, cfgOf, best, sfx, hex } from '../../../ui_system/Ui';

export class MainMenuScene extends Phaser.Scene {
  constructor() { super('MainMenu'); }
  create() {
    const cfg = cfgOf(this);
    this.add.rectangle(0, 0, W, H, 0x0c1020).setOrigin(0);
    for (let r = 0; r < 4; r++) for (let c = 0; c < 12; c++) { const k = this.add.image(30 + c * 76 + 36, 40 + r * 30, 'brick' + ((r + c) % 3)).setAlpha(0.35); this.tweens.add({ targets: k, y: k.y + 6, duration: 1400 + c * 60, yoyo: true, repeat: -1, ease: 'Sine.easeInOut' }); }
    const ball = this.add.image(W / 2, 330, 'ball'); this.tweens.add({ targets: ball, x: { from: 200, to: 760 }, y: { from: 250, to: 330 }, duration: 1500, yoyo: true, repeat: -1, ease: 'Sine.easeInOut' });
    this.add.image(W / 2, 380, 'paddle').setScale(0.6, 1);
    label(this, W / 2, 170, cfg.title, 60, cfg.accent).setStroke('#000', 8);
    label(this, W / 2, 225, 'Aim with the paddle edges. Catch the capsules.', 17, '#cfd8f0');
    button(this, W / 2, 440, 'PLAY', () => { sfx(this, 'confirmation_001'); this.scene.start('Game'); }, 'btn_big');
    label(this, W / 2, 505, 'mouse / arrows / A D to move · click or SPACE to launch', 14, '#9fb0d8');
    const b = best.get('breakout'); if (b) label(this, W / 2, 24, 'BEST ' + b, 16, cfg.accent);
    this.input.keyboard?.once('keydown-ENTER', () => this.scene.start('Game')); this.input.keyboard?.once('keydown-SPACE', () => this.scene.start('Game'));
    void hex;
  }
}
