import Phaser from 'phaser';
import { W, H, label, button, cfgOf, best, sfx } from '../../../ui_system/Ui';
import { SAVE_KEY } from './MainMenuScene';

export class GameOverScene extends Phaser.Scene {
  constructor() { super('GameOver'); }
  create(data: { score: number; minutes: number; total: string; clicks: number }) {
    const cfg = cfgOf(this);
    this.add.rectangle(0, 0, W, H, 0x16261b).setOrigin(0); sfx(this, 'jingles_NES05');
    label(this, W / 2, 120, 'THE VALLEY IS YOURS', 48, cfg.accent);
    label(this, W / 2, 190, `${data.total} coins earned in ${data.minutes} min · ${data.clicks} clicks`, 18, '#e8f5df');
    label(this, W / 2, 245, 'SCORE ' + data.score, 30);
    const prev = best.get('tycoon'); if (data.score > prev) { best.set('tycoon', data.score); label(this, W / 2, 290, 'NEW BEST!', 20, cfg.accent); } else label(this, W / 2, 290, 'BEST ' + prev, 16, '#9fc79a');
    try { localStorage.removeItem(SAVE_KEY); } catch { /* ignore */ }
    button(this, W / 2 - 150, 400, 'PLAY AGAIN', () => this.scene.start('Town', { load: false }), 'btn_big'); button(this, W / 2 + 150, 400, 'MENU', () => this.scene.start('MainMenu'), 'btn_big');
  }
}
