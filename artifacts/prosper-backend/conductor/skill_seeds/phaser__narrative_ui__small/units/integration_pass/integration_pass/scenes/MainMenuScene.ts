import Phaser from 'phaser';
import { W, H, label, button, cfgOf, best, sfx } from '../../../ui_system/Ui';

export const SAVE_KEY = 'prosper.lighthouse.save';
export const hasSave = () => { try { return !!localStorage.getItem(SAVE_KEY); } catch { return false; } };

export class MainMenuScene extends Phaser.Scene {
  constructor() { super('MainMenu'); }
  create() {
    const cfg = cfgOf(this);
    this.add.rectangle(0, 0, W, H, 0x0a1020).setOrigin(0);
    const lx = W - 150, ly = 250;
    const beam = this.add.graphics(); beam.fillStyle(0xf2c46d, 0.16).fillTriangle(lx, ly, 40, ly - 70, 40, ly + 90);
    this.tweens.add({ targets: beam, alpha: { from: 0.35, to: 1 }, duration: 1600, yoyo: true, repeat: -1, ease: 'Sine.easeInOut' });
    this.add.rectangle(lx, ly + 14, 44, 270, 0xd9d4c4).setOrigin(0.5, 0); this.add.rectangle(lx, ly + 14, 62, 12, 0x3a2f2f);
    this.add.rectangle(lx, ly, 52, 28, 0xf2c46d);
    this.add.rectangle(W / 2, 530, W, 24, 0x1c2433).setOrigin(0.5, 0.5);
    label(this, W / 2 - 100, 80, cfg.title, 52, cfg.accent).setStroke('#000', 8);
    label(this, W / 2 - 100, 128, 'A keeper is missing. The light is dark. You have one night.', 16, '#cfd8f0');
    const resume = hasSave();
    button(this, 230, 380, resume ? 'CONTINUE' : 'BEGIN', () => this.go(true), 'btn_big');
    if (resume) button(this, 230, 450, 'NEW CASE', () => { try { localStorage.removeItem(SAVE_KEY); } catch { /* ignore */ } this.go(false); }, 'btn_big');
    label(this, 270, 510, 'click or press 1-4 to choose · space skips the typing', 13, '#9fb0d8');
    const b = best.get('lighthouse'); if (b) label(this, W / 2, 24, 'BEST SCORE ' + b, 15, cfg.accent);
    this.input.keyboard?.on('keydown-ENTER', () => this.go(true));
  }
  private started = false;
  private go(load: boolean) { if (this.started) return; this.started = true; sfx(this, 'confirmation_001'); this.scene.start('Story', { load }); }
}
