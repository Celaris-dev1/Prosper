import Phaser from 'phaser';
import { W, H, makeButtonTexture, label } from '../../../ui_system/Ui';
import { PW, PH, GROUND } from '../../../runner_system/Runner';

const SOUNDS = ['click_001', 'confirmation_001', 'error_004', 'impactGeneric_light_000', 'impactPlate_light_000', 'impactSoft_heavy_000', 'powerUp3', 'phaserUp1', 'lowDown', 'jingles_HIT03', 'jingles_HIT00'];

export class PreloaderScene extends Phaser.Scene {
  constructor() { super('Preloader'); }
  preload() {
    const t = label(this, W / 2, H / 2, 'loading…', 18);
    this.load.on('progress', (f: number) => t.setText('loading ' + Math.round(f * 100) + '%'));
    this.load.json('config', 'asset_manifest/config.json');
    for (const s of SOUNDS) this.load.audio(s, 'asset_manifest/assets/' + s + '.ogg');
    this.load.on('loaderror', () => { /* a missing sound must not stop the game */ });
  }
  create() {
    const g = this.add.graphics();
    const make = (key: string, w: number, h: number, draw: () => void) => { if (this.textures.exists(key)) return; g.clear(); draw(); g.generateTexture(key, w, h); };
    // sky: vertical gradient in bands; two hill layers for parallax; a ground tile
    make('sky', 8, H, () => { for (let i = 0; i < 27; i++) { const t = i / 26; g.fillStyle(Phaser.Display.Color.GetColor(Math.round(40 + 190 * t), Math.round(70 + 110 * t), Math.round(150 + 40 * t)), 1).fillRect(0, i * 20, 8, 21); } });
    const hills = (key: string, color: number, base: number, amp: number, period: number) => make(key, 960, H, () => {
      g.fillStyle(color, 1); g.beginPath(); g.moveTo(0, H);
      for (let x = 0; x <= 960; x += 12) g.lineTo(x, base + Math.sin((x / 960) * Math.PI * 2 * period) * amp + Math.sin((x / 960) * Math.PI * 2 * period * 2) * amp * 0.35);
      g.lineTo(960, H); g.closePath(); g.fillPath();
    });
    hills('hills_far', 0x4a5f9c, 300, 40, 2); hills('hills_near', 0x2f4478, 360, 30, 3);
    make('ground', 64, H - GROUND, () => { g.fillStyle(0x3f2f2a, 1).fillRect(0, 0, 64, H - GROUND); g.fillStyle(0x6bbf59, 1).fillRect(0, 0, 64, 12); g.fillStyle(0x8fd873, 1).fillRect(0, 0, 64, 4); g.fillStyle(0x2a1f1b, 1).fillRect(8, 30, 14, 6).fillRect(40, 55, 14, 6); });
    make('block', 80, 70, () => { g.fillStyle(0x8a6a4a, 1).fillRoundedRect(0, 0, 80, 70, 6); g.lineStyle(3, 0x4a3524, 1).strokeRoundedRect(1.5, 1.5, 77, 67, 6); g.lineStyle(2, 0x4a3524, 0.6).lineBetween(0, 35, 80, 35).lineBetween(40, 0, 40, 35).lineBetween(20, 35, 20, 70).lineBetween(60, 35, 60, 70); });
    make('spike', 30, 28, () => { g.fillStyle(0xdfe6f5, 1).fillTriangle(0, 28, 15, 0, 30, 28); g.fillStyle(0x8fa0c8, 1).fillTriangle(15, 0, 30, 28, 15, 28); });
    make('bar', 40, 42, () => { g.fillStyle(0xd94f5c, 1).fillRoundedRect(0, 0, 40, 42, 6); g.fillStyle(0xffffff, 0.8); for (let i = -1; i < 4; i++) g.fillTriangle(i * 14, 42, i * 14 + 14, 0, i * 14 + 28, 0); g.lineStyle(3, 0x6e1f27, 1).strokeRoundedRect(1.5, 1.5, 37, 39, 6); });
    make('runner', PW + 14, PH + 8, () => {
      g.fillStyle(0x000000, 0.0).fillRect(0, 0, 1, 1);
      g.fillStyle(0xffb347, 1).fillRoundedRect(7, 4, PW, PH - 6, 12); g.fillStyle(0xffd9a0, 1).fillRoundedRect(11, 8, PW - 8, 18, 8);
      g.fillStyle(0x1a1a2e, 1).fillCircle(PW - 2, 18, 3.2); g.fillStyle(0xffffff, 1).fillCircle(PW - 1, 17, 1.2);
      g.fillStyle(0x3a2a6e, 1).fillRoundedRect(9, PH - 16, 12, 14, 5).fillRoundedRect(PW - 5, PH - 16, 12, 14, 5);
    });
    make('coin', 24, 24, () => { g.fillStyle(0xffd166, 1).fillCircle(12, 12, 11); g.lineStyle(2, 0xb8860b, 1).strokeCircle(12, 12, 10); g.fillStyle(0xfff2b3, 1).fillCircle(9, 9, 3); });
    make('shield', 34, 34, () => { g.fillStyle(0x5ad1ff, 0.25).fillCircle(17, 17, 16); g.lineStyle(3, 0x5ad1ff, 1).strokeCircle(17, 17, 15); g.fillStyle(0xe8f8ff, 1).fillTriangle(9, 11, 25, 11, 17, 26); });
    make('aura', 80, 80, () => { g.lineStyle(4, 0x5ad1ff, 0.9).strokeCircle(40, 40, 36); g.fillStyle(0x5ad1ff, 0.18).fillCircle(40, 40, 36); });
    make('spark', 6, 6, () => { g.fillStyle(0xffffff, 1).fillRect(0, 0, 6, 6); });
    g.destroy();
    makeButtonTexture(this, 'btn', 150, 38, 0x1c2540, 0xffb347); makeButtonTexture(this, 'btn_big', 260, 56, 0x1c2540, 0xffb347);
    this.scene.start('MainMenu');
  }
}
