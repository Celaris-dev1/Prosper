import Phaser from 'phaser';
import { W, H, label, button, cfgOf, hex, best, sfx } from '../../../ui_system/Ui';
import { HEROES } from '../../../rpg_system/Data';

export class MainMenuScene extends Phaser.Scene {
  constructor() { super('MainMenu'); }
  create() {
    const cfg = cfgOf(this);
    this.add.tileSprite(0, 0, W, H, 't0').setOrigin(0).setTileScale(4).setAlpha(0.5);
    this.add.rectangle(0, 0, W, H, 0x000000, 0.45).setOrigin(0);
    label(this, W / 2, 120, cfg.title, 56, cfg.accent).setStroke('#000', 8);
    label(this, W / 2, 180, 'Three heroes. Eight fights. One demon.', 18, '#cfd6ff');
    HEROES.forEach((h, i) => { const s = this.add.image(W / 2 - 150 + i * 150, 290, 't' + h.tile).setScale(6); this.tweens.add({ targets: s, y: 280, duration: 700 + i * 120, yoyo: true, repeat: -1, ease: 'Sine.easeInOut' }); });
    button(this, W / 2, 400, 'PLAY', () => this.play(), 'btn_big');
    label(this, W / 2, 450, 'click a command, then click an enemy · keys 1-4 · Enter to start', 14, '#9aa3d6');
    const b = best.get('rpg'); if (b) label(this, W / 2, 485, 'BEST SCORE ' + b, 16, cfg.accent);
    this.input.keyboard?.on('keydown-ENTER', () => this.play()); this.input.keyboard?.on('keydown-SPACE', () => this.play());
  }
  private started = false;
  private play() { if (this.started) return; this.started = true; sfx(this, 'confirmation_001'); this.scene.start('Battle'); }
}
