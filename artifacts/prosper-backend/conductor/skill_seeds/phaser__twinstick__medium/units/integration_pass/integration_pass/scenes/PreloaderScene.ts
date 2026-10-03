import Phaser from 'phaser';
import { W, H, makeButtonTexture, label } from '../../../ui_system/Ui';
import { PR } from '../../../twinstick_system/Twinstick';

const SOUNDS = ['click_001', 'confirmation_001', 'error_004', 'impactGeneric_light_000', 'impactPlate_light_000', 'impactSoft_heavy_000', 'powerUp3', 'phaserUp1', 'lowDown', 'jingles_HIT03', 'jingles_HIT00'];
export const ENEMY_COLORS = { chaser: 0xe0605a, shooter: 0x5ad1c4, dasher: 0xf2a65a, boss: 0xb05ad1 } as const;
export const ER = { chaser: 12, shooter: 13, dasher: 11, boss: 34 } as const;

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
    (['chaser', 'shooter', 'dasher', 'boss'] as const).forEach((k) => { const r = ER[k], c = ENEMY_COLORS[k];
      make('e_' + k, r * 2 + 6, r * 2 + 6, () => { g.fillStyle(0x000000, 0.25).fillEllipse(r + 3, r * 2 + 1, r * 1.6, 6);
        if (k === 'shooter') { g.fillStyle(c, 1).fillRoundedRect(3, 3, r * 2, r * 2, 6); g.fillStyle(0x0b2a28, 1).fillRect(r + 3, r - 2, r + 2, 5); }
        else if (k === 'dasher') { g.fillStyle(c, 1).fillTriangle(3, 3, r * 2 + 3, r + 3, 3, r * 2 + 3); g.fillStyle(0xfff0d0, 0.8).fillTriangle(8, 8, r * 1.4, r + 3, 8, r * 2 - 2); }
        else { g.fillStyle(c, 1).fillCircle(r + 3, r + 3, r); g.fillStyle(0xffffff, 0.25).fillCircle(r, r, r * 0.45); g.fillStyle(0x1a1020, 1).fillCircle(r + 3 - r * 0.35, r + 1, r * 0.17).fillCircle(r + 3 + r * 0.35, r + 1, r * 0.17);
          if (k === 'boss') { g.lineStyle(4, 0xffffff, 0.8).strokeCircle(r + 3, r + 3, r - 3); } } });
      make('f_' + k, r * 2 + 6, r * 2 + 6, () => { g.fillStyle(0xffffff, 1).fillCircle(r + 3, r + 3, r); }); });
    make('shot', 14, 6, () => { g.fillStyle(0x6be3ff, 1).fillRoundedRect(0, 0, 14, 6, 3); g.fillStyle(0xffffff, 1).fillRoundedRect(5, 1, 8, 4, 2); });
    make('ebolt', 14, 14, () => { g.fillStyle(0xff5a7a, 0.35).fillCircle(7, 7, 7); g.fillStyle(0xff9aa8, 1).fillCircle(7, 7, 4.5); });
    make('shieldfx', 56, 56, () => { g.lineStyle(3, 0x6be3ff, 0.9).strokeCircle(28, 28, 25); g.fillStyle(0x6be3ff, 0.15).fillCircle(28, 28, 25); });
    ([['rapid', 0xffd166], ['spread', 0xff8fa3], ['shield', 0x6be3ff], ['health', 0x7ee081]] as const).forEach(([k, c]) => make('d_' + k, 26, 26, () => { g.fillStyle(c, 1).fillRoundedRect(0, 0, 26, 26, 7); g.lineStyle(2, 0xffffff, 0.9).strokeRoundedRect(1, 1, 24, 24, 7); g.fillStyle(0xffffff, 0.9);
      if (k === 'rapid') { g.fillRect(6, 7, 14, 3).fillRect(6, 12, 14, 3).fillRect(6, 17, 14, 3); } else if (k === 'spread') { g.fillTriangle(13, 5, 5, 21, 21, 21); } else if (k === 'shield') { g.fillTriangle(6, 7, 20, 7, 13, 21); } else { g.fillRect(11, 5, 4, 16).fillRect(5, 11, 16, 4); } }));
    make('spark', 6, 6, () => { g.fillStyle(0xffffff, 1).fillRect(0, 0, 6, 6); });
    g.destroy();
    makeButtonTexture(this, 'btn', 150, 38, 0x1c2540, 0xff6bd6); makeButtonTexture(this, 'btn_big', 260, 56, 0x1c2540, 0xff6bd6);
    this.scene.start('MainMenu');
  }
}
