import Phaser from 'phaser';
import { W, H, label, button, cfgOf, best, sfx } from '../../../ui_system/Ui';

export class GameOverScene extends Phaser.Scene {
  constructor() { super('GameOver'); }
  create(data: { won: boolean; score: number; seconds: number; kills: number; level: number }) {
    const cfg = cfgOf(this);
    this.add.rectangle(0, 0, W, H, 0x10172e).setOrigin(0); sfx(this, data.won ? 'jingles_HIT03' : 'jingles_HIT00');
    label(this, W / 2, 120, data.won ? 'YOU SURVIVED' : 'OVERRUN', 54, data.won ? cfg.accent : '#ff7b7b').setStroke('#000', 8);
    const m = Math.floor(data.seconds / 60), s = Math.floor(data.seconds % 60);
    label(this, W / 2, 190, `${m}:${String(s).padStart(2, '0')}   ·   level ${data.level}   ·   ${data.kills} kills`, 20, '#cfd8f0');
    label(this, W / 2, 255, 'SCORE ' + data.score, 34);
    const prev = best.get('survivors');
    if (data.score > prev) { best.set('survivors', data.score); label(this, W / 2, 308, 'NEW BEST!', 20, cfg.accent); } else label(this, W / 2, 308, 'BEST ' + prev, 16, '#9fb0d8');
    button(this, W / 2 - 150, 410, 'TRY AGAIN', () => this.scene.start('Game'), 'btn_big'); button(this, W / 2 + 150, 410, 'MENU', () => this.scene.start('MainMenu'), 'btn_big');
    this.input.keyboard?.once('keydown-ENTER', () => this.scene.start('Game'));
  }
}
