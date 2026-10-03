import Phaser from 'phaser';
import { W, H, label, button, cfgOf, best, sfx } from '../../../ui_system/Ui';
import { SAVE_KEY } from './MainMenuScene';

const TIER_COLOR = { gold: '#ffd23f', silver: '#cfd8f0', bronze: '#d99a5b', bad: '#ff7b7b' } as const;

export class GameOverScene extends Phaser.Scene {
  constructor() { super('GameOver'); }
  create(data: { title: string; verdict: string; text: string; tier: keyof typeof TIER_COLOR; score: number; stats: { trust: number; nerve: number; clues: number }; steps: number }) {
    const cfg = cfgOf(this);
    this.add.rectangle(0, 0, W, H, 0x0a1020).setOrigin(0); sfx(this, data.tier === 'bad' ? 'error_004' : 'jingles_NES05');
    label(this, W / 2, 80, data.title, 44, TIER_COLOR[data.tier]).setStroke('#000', 7);
    label(this, W / 2, 130, data.verdict, 18, '#cfd8f0');
    this.add.text(W / 2, 200, data.text, { fontFamily: 'monospace', fontSize: '15px', color: '#e8eefc', wordWrap: { width: 700 }, align: 'center' }).setOrigin(0.5, 0);
    label(this, W / 2, 330, `TRUST ${data.stats.trust}   NERVE ${data.stats.nerve}   CLUES ${data.stats.clues}   ·   ${data.steps} scenes`, 15, cfg.accent2);
    label(this, W / 2, 370, 'SCORE ' + data.score, 30);
    const prev = best.get('lighthouse');
    if (data.score > prev) { best.set('lighthouse', data.score); label(this, W / 2, 408, 'NEW BEST!', 18, cfg.accent); } else label(this, W / 2, 408, 'BEST ' + prev, 15, '#9fb0d8');
    try { localStorage.removeItem(SAVE_KEY); } catch { /* ignore */ }
    button(this, W / 2 - 150, 470, 'TRY AGAIN', () => this.scene.start('Story', { load: false }), 'btn_big'); button(this, W / 2 + 150, 470, 'MENU', () => this.scene.start('MainMenu'), 'btn_big');
  }
}
