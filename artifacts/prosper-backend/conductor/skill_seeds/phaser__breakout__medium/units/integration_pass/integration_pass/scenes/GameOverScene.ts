import Phaser from 'phaser';
import { W, H, label, button, cfgOf, best, sfx } from '../../../ui_system/Ui';

export class GameOverScene extends Phaser.Scene {
  constructor() { super('GameOver'); }
  create(data: { won: boolean; score: number; level: number }) {
    const cfg = cfgOf(this);
    this.add.rectangle(0, 0, W, H, 0x0c1020).setOrigin(0); sfx(this, data.won ? 'jingles_HIT03' : 'jingles_HIT00');
    label(this, W / 2, 130, data.won ? 'ALL BRICKS BROKEN' : 'GAME OVER', 50, data.won ? cfg.accent : '#ff7b7b').setStroke('#000', 8);
    label(this, W / 2, 200, data.won ? 'every level cleared' : `you reached level ${data.level}`, 18, '#cfd8f0');
    label(this, W / 2, 260, 'SCORE ' + data.score, 32);
    const prev = best.get('breakout');
    if (data.score > prev) { best.set('breakout', data.score); label(this, W / 2, 310, 'NEW BEST!', 20, cfg.accent); } else label(this, W / 2, 310, 'BEST ' + prev, 16, '#9fb0d8');
    button(this, W / 2 - 150, 410, 'PLAY AGAIN', () => this.scene.start('Game'), 'btn_big'); button(this, W / 2 + 150, 410, 'MENU', () => this.scene.start('MainMenu'), 'btn_big');
    this.input.keyboard?.once('keydown-ENTER', () => this.scene.start('Game'));
  }
}
