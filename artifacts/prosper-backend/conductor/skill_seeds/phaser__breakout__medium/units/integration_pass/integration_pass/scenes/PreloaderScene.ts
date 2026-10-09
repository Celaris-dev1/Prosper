import Phaser from 'phaser';
import { W, H, makeButtonTexture, label, shade } from '../../../ui_system/Ui';
import { BRICK_W, BRICK_H, BALL_R, PADDLE_H } from '../../../breakout_system/Breakout';

const SOUNDS = ['click_001', 'confirmation_001', 'error_004', 'impactGeneric_light_000', 'impactPlate_light_000', 'impactSoft_heavy_000', 'powerUp3', 'phaserUp1', 'lowDown', 'jingles_HIT03', 'jingles_HIT00'];
export const BRICK_COLORS = [0x5ad1ff, 0x7ee081, 0xffd166, 0xff8fa3];      // 1, 2, 3 hit points, power-up brick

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

    // Backdrop: a night gradient with soft nebula glows and a faint grid.
    make('bg_breakout', W, H, () => {
      const top = [0x07, 0x0b, 0x1f], bot = [0x1d, 0x12, 0x42];
      for (let y = 0; y < H; y++) {
        const t = y / H, c = top.map((v, i) => Math.round(v + (bot[i] - v) * t));
        g.fillStyle((c[0] << 16) | (c[1] << 8) | c[2], 1).fillRect(0, y, W, 1);
      }
      for (let i = 0; i < 14; i++) g.fillStyle(0x5ad1ff, 0.012).fillCircle(W * 0.18, H * 0.16, 360 - i * 24);
      for (let i = 0; i < 14; i++) g.fillStyle(0xb36bff, 0.014).fillCircle(W * 0.86, H * 0.92, 420 - i * 28);
      g.lineStyle(1, 0x7d8fff, 0.05);
      for (let x = 0; x <= W; x += 48) g.lineBetween(x, 0, x, H);
      for (let y = 0; y <= H; y += 48) g.lineBetween(0, y, W, y);
    });
    // Starfield layers (tiled and scrolled in the game scene for parallax).
    const stars = (key: string, n: number, maxR: number, alpha: number) => make(key, W, H, () => {
      let s = key.length * 9973 + n;
      const rnd = () => { s = (Math.imul(s, 1664525) + 1013904223) >>> 0; return s / 4294967296; };
      for (let i = 0; i < n; i++) g.fillStyle(0xffffff, alpha * (0.4 + rnd() * 0.6)).fillCircle(rnd() * W, rnd() * H, 0.5 + rnd() * maxR);
    });
    stars('stars_far', 150, 0.9, 0.55);
    stars('stars_near', 40, 1.8, 0.9);

    BRICK_COLORS.forEach((c, i) => make('brick' + i, BRICK_W, BRICK_H, () => {
      const r = 5, dark = shade(c, -0.45), light = shade(c, 0.45);
      g.fillStyle(0x000000, 0.45).fillRoundedRect(1, 3, BRICK_W - 2, BRICK_H - 2, r);     // drop shadow
      g.fillStyle(dark, 1).fillRoundedRect(0, 0, BRICK_W, BRICK_H - 2, r);               // lower bevel
      g.fillStyle(c, 1).fillRoundedRect(1, 1, BRICK_W - 2, BRICK_H - 5, r - 1);          // body
      g.fillStyle(shade(c, -0.12), 0.8).fillRoundedRect(2, BRICK_H / 2, BRICK_W - 4, BRICK_H / 2 - 5, 3);
      g.fillStyle(light, 1).fillRoundedRect(3, 3, BRICK_W - 6, 5, 2);                    // top light
      g.fillStyle(0xffffff, 0.7).fillRoundedRect(6, 4, BRICK_W * 0.42, 2, 1);            // gloss streak
      g.lineStyle(1, 0x000000, 0.35).strokeRoundedRect(0.5, 0.5, BRICK_W - 1, BRICK_H - 2, r);
      if (i === 3) {                                                                      // power-up brick: a gem emblem
        const cx = BRICK_W / 2, cy = (BRICK_H - 2) / 2;
        g.fillStyle(0xffffff, 0.95).fillPoints([{ x: cx, y: cy - 6 }, { x: cx + 6, y: cy }, { x: cx, y: cy + 6 }, { x: cx - 6, y: cy }], true);
        g.fillStyle(0xff3b6b, 0.9).fillPoints([{ x: cx, y: cy - 3 }, { x: cx + 3, y: cy }, { x: cx, y: cy + 3 }, { x: cx - 3, y: cy }], true);
      }
    }));
    make('crack', BRICK_W, BRICK_H, () => {
      g.lineStyle(1.5, 0x000000, 0.55).beginPath().moveTo(22, 0).lineTo(29, 9).lineTo(24, 15).lineTo(34, BRICK_H).strokePath();
      g.lineStyle(1, 0x000000, 0.45).beginPath().moveTo(50, 0).lineTo(45, 10).lineTo(55, 16).lineTo(51, BRICK_H).strokePath();
    });
    make('paddle', 200, PADDLE_H + 10, () => {
      const h = PADDLE_H + 10;
      g.fillStyle(0xffb347, 0.25).fillRoundedRect(-2, 0, 204, h, 10);
      g.fillStyle(0xe8eefc, 1).fillRoundedRect(0, 2, 200, PADDLE_H + 4, 8);
      g.fillStyle(0x9aa6c8, 1).fillRoundedRect(0, 2 + (PADDLE_H + 4) * 0.55, 200, (PADDLE_H + 4) * 0.45, 7);
      g.fillStyle(0xffb347, 1).fillRoundedRect(0, 2, 18, PADDLE_H + 4, 8).fillRoundedRect(182, 2, 18, PADDLE_H + 4, 8);
      g.fillStyle(0xffffff, 0.85).fillRoundedRect(22, 4, 156, 3, 2);
    });
    // The ball: a bright core with a soft blue halo.
    make('ball', 40, 40, () => {
      for (let r = 19; r >= 10; r--) g.fillStyle(0x7fe0ff, 0.035 + (19 - r) * 0.03).fillCircle(20, 20, r);
      g.fillStyle(0xaee9ff, 1).fillCircle(20, 20, BALL_R + 1);
      g.fillStyle(0xffffff, 1).fillCircle(20, 20, BALL_R - 1);
      g.fillStyle(0xffffff, 1).fillCircle(18, 17, 2.5);
    });
    make('glow', 64, 64, () => { for (let r = 31; r >= 1; r--) g.fillStyle(0xffffff, 0.05).fillCircle(32, 32, r); });
    make('shard', 8, 4, () => { g.fillStyle(0xffffff, 1).fillRoundedRect(0, 0, 8, 4, 1); });
    ([['wide', 0x5ad1ff], ['multi', 0xff8fa3], ['slow', 0xffd166], ['life', 0x7ee081]] as const).forEach(([k, c]) => make('cap_' + k, 34, 20, () => {
      g.fillStyle(shade(c, -0.4), 1).fillRoundedRect(0, 2, 34, 18, 9);
      g.fillStyle(c, 1).fillRoundedRect(1, 1, 32, 16, 8);
      g.fillStyle(0xffffff, 0.6).fillRoundedRect(4, 3, 26, 4, 2);
      g.lineStyle(1.5, 0xffffff, 0.9).strokeRoundedRect(1, 1, 32, 16, 8);
    }));
    g.destroy();
    makeButtonTexture(this, 'btn', 150, 38, 0x1c2540, 0xffb347); makeButtonTexture(this, 'btn_big', 260, 56, 0x1c2540, 0xffb347);
    this.scene.start('MainMenu');
  }
}
