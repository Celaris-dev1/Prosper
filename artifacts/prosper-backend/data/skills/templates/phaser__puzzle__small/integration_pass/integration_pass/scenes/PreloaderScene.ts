import Phaser from 'phaser';
import { applyKnobs } from '../glue';

/** Lighten (k > 0) or darken (k < 0) a 0xRRGGBB colour. */
const shade = (c: number, k: number) => {
  const f = (v: number) => Math.round(k >= 0 ? v + (255 - v) * k : v * (1 + k));
  return (f((c >> 16) & 255) << 16) | (f((c >> 8) & 255) << 8) | f(c & 255);
};
type P = { x: number; y: number };
const C = 24;                                            // gem texture centre (texture is 48px)
const ngon = (n: number, r: number, rot: number): P[] => Array.from({ length: n }, (_, i) => {
  const a = rot + (i * 2 * Math.PI) / n;
  return { x: C + r * Math.cos(a), y: C + r * Math.sin(a) };
});
const STAR: P[] = Array.from({ length: 10 }, (_, i) => {
  const a = -Math.PI / 2 + (i * Math.PI) / 5, r = i % 2 ? 10 : 22;
  return { x: C + r * Math.cos(a), y: C + r * Math.sin(a) };
});
const scaled = (pts: P[], k: number): P[] => pts.map(p => ({ x: C + (p.x - C) * k, y: C + (p.y - C) * k }));
/** One distinct gem per colour: colour-blind friendly silhouettes, not just hue. */
const GEMS: Record<string, { pts: P[]; color: number }> = {
  blue: { pts: ngon(4, 22, -Math.PI / 2), color: 0x3fa9ff },               // diamond
  green: { pts: ngon(6, 21, -Math.PI / 2), color: 0x3ddc84 },              // hexagon
  grey: { pts: ngon(32, 20, 0), color: 0xc3cde0 },                         // pearl
  purple: { pts: STAR, color: 0xb36bff },                                  // star
  red: { pts: ngon(8, 21, -Math.PI / 2 + Math.PI / 8), color: 0xff4d6d },  // ruby (octagon)
  yellow: { pts: ngon(3, 23, -Math.PI / 2), color: 0xffd83d },             // topaz (triangle)
};

export class PreloaderScene extends Phaser.Scene {
  constructor() {
    super('preloader');
  }

  preload() {
    this.load.json('config', 'asset_manifest/config.json');
    const { width, height } = this.scale;
    const bar = this.add.rectangle(width / 2 - 150, height / 2, 4, 16, 0xffd83d).setOrigin(0, 0.5);
    this.add.rectangle(width / 2, height / 2, 304, 20).setStrokeStyle(2, 0xffffff);
    this.load.on('progress', (p: number) => { bar.width = 4 + 296 * p; });
    this.load.on('loaderror', (f: any) => console.warn('[preloader] missing asset', f && f.key));
    this.load.image('background', 'asset_manifest/assets/downloaded/background/hud_board_bg.png');
    this.load.image('particle', 'asset_manifest/assets/downloaded/particle/particleStar.png');
    this.load.audio('sfx_match', 'asset_manifest/assets/downloaded/sfx_match/pluck_001.ogg');
    this.load.audio('sfx_drop', 'asset_manifest/assets/downloaded/sfx_drop/drop_001.ogg');
    this.load.audio('sfx_select', 'asset_manifest/assets/downloaded/sfx_select/select_003.ogg');
    this.load.audio('sfx_win', 'asset_manifest/assets/downloaded/sfx_win/confirmation_002.ogg');
    this.load.audio('sfx_lose', 'asset_manifest/assets/downloaded/sfx_lose/error_006.ogg');
  }

  create() {
    applyKnobs(this.cache.json.get('config') || {});
    const g = this.add.graphics();
    const make = (key: string, w: number, h: number, draw: () => void) => { if (this.textures.exists(key)) return; g.clear(); draw(); g.generateTexture(key, w, h); };

    // Gems: a dark rim, a lit body, a faceted core and a specular glint, each colour with its own shape.
    for (const [name, gem] of Object.entries(GEMS)) make('tile_' + name, 48, 48, () => {
      const { pts, color } = gem;
      g.fillStyle(0x000000, 0.35).fillPoints(pts.map(p => ({ x: p.x, y: p.y + 3 })), true);
      g.fillStyle(shade(color, -0.55), 1).fillPoints(pts, true);
      g.fillStyle(color, 1).fillPoints(scaled(pts, 0.86), true);
      g.fillStyle(shade(color, 0.3), 0.9).fillPoints(scaled(pts, 0.5), true);
      g.fillStyle(0xffffff, 0.7).fillEllipse(C - 6, C - 9, 11, 6);
      g.fillStyle(0xffffff, 0.95).fillCircle(C - 8, C - 10, 2);
      g.lineStyle(1.5, shade(color, -0.75), 0.9).strokePoints(pts, true);
    });
    make('select_ring', 56, 56, () => {
      g.lineStyle(9, 0xffffff, 0.14).strokeCircle(28, 28, 22);
      g.lineStyle(2.5, 0xffffff, 0.95).strokeCircle(28, 28, 21);
    });
    make('glow', 64, 64, () => { for (let r = 31; r >= 1; r--) g.fillStyle(0xffffff, 0.05).fillCircle(32, 32, r); });
    // Backdrop: deep teal-to-violet gradient with a soft centre glow and a dot grid.
    make('puz_bg', 960, 540, () => {
      const top = [0x08, 0x12, 0x2e], bot = [0x1d, 0x10, 0x3f];
      for (let y = 0; y < 540; y++) {
        const t = y / 540, c = top.map((v, i) => Math.round(v + (bot[i] - v) * t));
        g.fillStyle((c[0] << 16) | (c[1] << 8) | c[2], 1).fillRect(0, y, 960, 1);
      }
      for (let i = 0; i < 12; i++) g.fillStyle(0x7fd8ff, 0.012).fillCircle(480, 290, 380 - i * 28);
      g.fillStyle(0xffffff, 0.07);
      for (let x = 16; x < 960; x += 32) for (let y = 16; y < 540; y += 32) g.fillCircle(x, y, 1);
    });
    g.destroy();
    this.scene.start('main_menu');
  }

  update() {}
}
