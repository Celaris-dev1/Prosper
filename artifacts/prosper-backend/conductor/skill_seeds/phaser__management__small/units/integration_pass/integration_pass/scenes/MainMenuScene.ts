import Phaser from 'phaser';
import { W, H, label, button, cfgOf, best, sfx } from '../../../ui_system/Ui';

export const SAVE_KEY = 'prosper.tycoon.save';
export const hasSave = () => { try { return !!localStorage.getItem(SAVE_KEY); } catch { return false; } };

export class MainMenuScene extends Phaser.Scene {
  constructor() { super('MainMenu'); }
  create() {
    const cfg = cfgOf(this);
    for (let y = 0; y < H; y += 48) for (let x = 0; x < W; x += 48) this.add.image(x, y, 't' + [0, 0, 0, 1, 2][((x / 48) * 7 + (y / 48) * 3) % 5]).setOrigin(0).setScale(3).setAlpha(0.6);
    this.add.rectangle(0, 0, W, H, 0x000000, 0.35).setOrigin(0);
    label(this, W / 2, 110, cfg.title, 58, cfg.accent).setStroke('#000', 8);
    label(this, W / 2, 170, 'Work the town. Build it up. Wear the crown.', 18, '#e8f5df');
    [3, 16, 5].forEach((t, i) => { const s = this.add.image(W / 2 - 150 + i * 150, 260, 't' + t).setScale(6); this.tweens.add({ targets: s, y: 250, duration: 800 + i * 150, yoyo: true, repeat: -1, ease: 'Sine.easeInOut' }); });
    const resume = hasSave();
    button(this, W / 2, 370, resume ? 'CONTINUE' : 'PLAY', () => this.go(true), 'btn_big');
    if (resume) button(this, W / 2, 440, 'NEW GAME', () => { try { localStorage.removeItem(SAVE_KEY); } catch { /* ignore */ } this.go(false); }, 'btn_big');
    label(this, W / 2, 500, 'click the town to work · keys 1-7 buy · Enter to start', 14, '#cfe5c8');
    const b = best.get('tycoon'); if (b) label(this, W / 2, 25, 'BEST SCORE ' + b, 16, cfg.accent);
    this.input.keyboard?.on('keydown-ENTER', () => this.go(true));
  }
  private started = false;
  private go(load: boolean) { if (this.started) return; this.started = true; sfx(this, 'confirmation_001'); this.scene.start('Town', { load }); }
}
