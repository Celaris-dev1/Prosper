import Phaser from 'phaser';
import { W, H, makeButtonTexture, label } from '../../../ui_system/Ui';
import { PR } from '../../../survivors_system/Survivors';

const SOUNDS = ['click_001', 'confirmation_001', 'error_004', 'impactGeneric_light_000', 'impactPlate_light_000', 'impactSoft_heavy_000', 'powerUp3', 'phaserUp1', 'lowDown', 'jingles_HIT03', 'jingles_HIT00'];
export const ENEMY_COLORS = { grunt: 0xe0605a, fast: 0xf2a65a, tank: 0x8e5ad1 } as const;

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
    make('floor', 64, 64, () => { g.fillStyle(0x141a2b, 1).fillRect(0, 0, 64, 64); g.fillStyle(0x1b2338, 1).fillRect(0, 0, 32, 32).fillRect(32, 32, 32, 32); g.lineStyle(1, 0x273250, 1).strokeRect(0.5, 0.5, 63, 63); });
    make('hero', 40, 40, () => { g.fillStyle(0x000000, 0.25).fillEllipse(20, 30, 28, 10); g.fillStyle(0xffd166, 1).fillCircle(20, 18, PR + 2); g.fillStyle(0xfff0c0, 1).fillCircle(16, 14, 4); g.fillStyle(0x2a2a40, 1).fillRect(20, 15, 18, 6); });
    (['grunt', 'fast', 'tank'] as const).forEach((k) => { const r = k === 'tank' ? 19 : k === 'fast' ? 9 : 12, c = ENEMY_COLORS[k];
      make('e_' + k, r * 2 + 6, r * 2 + 6, () => { g.fillStyle(0x000000, 0.25).fillEllipse(r + 3, r * 2 + 1, r * 1.6, 6); g.fillStyle(c, 1).fillCircle(r + 3, r + 3, r); g.fillStyle(0xffffff, 0.25).fillCircle(r, r, r * 0.45); g.fillStyle(0x1a1020, 1).fillCircle(r + 3 - r * 0.35, r + 1, r * 0.17).fillCircle(r + 3 + r * 0.35, r + 1, r * 0.17); });
      make('f_' + k, r * 2 + 6, r * 2 + 6, () => { g.fillStyle(0xffffff, 1).fillCircle(r + 3, r + 3, r); }); });
    make('shot', 14, 6, () => { g.fillStyle(0xfff3b0, 1).fillRoundedRect(0, 0, 14, 6, 3); g.fillStyle(0xffffff, 1).fillRoundedRect(5, 1, 8, 4, 2); });
    make('gem', 14, 14, () => { g.fillStyle(0x6be3ff, 1).fillTriangle(7, 0, 14, 7, 7, 14).fillTriangle(7, 0, 0, 7, 7, 14); g.fillStyle(0xffffff, 0.7).fillTriangle(7, 1, 11, 6, 7, 7); });
    make('spark', 6, 6, () => { g.fillStyle(0xffffff, 1).fillRect(0, 0, 6, 6); });
    g.destroy();
    makeButtonTexture(this, 'btn', 150, 38, 0x1c2540, 0xffd166); makeButtonTexture(this, 'btn_big', 260, 56, 0x1c2540, 0xffd166); makeButtonTexture(this, 'card', 250, 170, 0x1c2540, 0xffd166);
    this.scene.start('MainMenu');
  }
}
