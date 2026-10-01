import Phaser from 'phaser';
import { W, H, label, button, cfgOf, best, sfx } from '../../../ui_system/Ui';

export class GameOverScene extends Phaser.Scene {
  constructor() { super('GameOver'); }
  create(data: { won: boolean; score: number; line: string }) {
    const cfg = cfgOf(this), won = !!data.won;
    this.add.tileSprite(0, 0, W, H, 't0').setOrigin(0).setTileScale(4).setAlpha(0.4); this.add.rectangle(0, 0, W, H, 0x000000, 0.6).setOrigin(0);
    sfx(this, won ? 'jingles_NES05' : 'jingles_NES00');
    label(this, W / 2, 140, won ? 'VICTORY' : 'DEFEAT', 64, won ? cfg.accent : cfg.accent2);
    label(this, W / 2, 215, data.line || '', 20, '#cfd6ff'); label(this, W / 2, 260, 'SCORE ' + data.score, 28);
    const prev = best.get('rpg'); if (data.score > prev) { best.set('rpg', data.score); label(this, W / 2, 300, 'NEW BEST!', 20, cfg.accent); } else label(this, W / 2, 300, 'BEST ' + prev, 16, '#9aa3d6');
    button(this, W / 2 - 150, 400, 'TRY AGAIN', () => this.scene.start('Battle'), 'btn_big'); button(this, W / 2 + 150, 400, 'MENU', () => this.scene.start('MainMenu'), 'btn_big');
    this.input.keyboard?.on('keydown-ENTER', () => this.scene.start('Battle'));
  }
}
