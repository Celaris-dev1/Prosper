import Phaser from 'phaser';
import { W, H, makeButtonTexture, label } from '../../../ui_system/Ui';
import { canvasTex, glow, shadow, litFill, outline, rng, silhouette, vignette, lightPool, rgba } from '../../../ui_system/Art';

const SOUNDS = ['click_001', 'confirmation_001', 'error_004', 'impactGeneric_light_000', 'impactPlate_light_000', 'impactSoft_heavy_000', 'powerUp3', 'phaserUp1', 'lowDown', 'jingles_HIT03', 'jingles_HIT00'];
export const ENEMY_COLORS = { chaser: 0xe0605a, shooter: 0x5ad1c4, dasher: 0xf2a65a, boss: 0xb05ad1 } as const;
export const ER = { chaser: 12, shooter: 13, dasher: 11, boss: 34 } as const;
const CYAN = 0x6be3ff, PINK = 0xff6bd6;

// Neon arena floor, painted once: bevelled metal plates on a seam grid, hazard-striped rim, scorch marks, cables,
// barrels and crates. Decoration only, so the baked texture never affects the simulation.
function bakeArena(scene: Phaser.Scene) {
  canvasTex(scene, 'arena', W, H, (c, w, h) => {
    const r = rng(90817), R = (a: number, b: number) => a + (b - a) * r();
    const pick = <T,>(a: T[]) => a[Math.floor(r() * a.length)];
    const base = c.createLinearGradient(0, 0, w, h);
    base.addColorStop(0, '#121a33'); base.addColorStop(1, '#0c1222');
    c.fillStyle = base; c.fillRect(0, 0, w, h);
    // plates: 96px cells with slight tonal variation and a bevel
    const P = 96;
    for (let y = 0; y < h; y += P) for (let x = 0; x < w; x += P) {
      const sh = R(-0.02, 0.025), v = Math.round(0x17 + sh * 255), col = `rgb(${v},${Math.round(v + 10)},${Math.round(v + 34)})`;
      c.fillStyle = col; c.fillRect(x + 3, y + 3, P - 6, P - 6);
      c.fillStyle = 'rgba(255,255,255,0.05)'; c.fillRect(x + 3, y + 3, P - 6, 2); c.fillRect(x + 3, y + 3, 2, P - 6);
      c.fillStyle = 'rgba(0,0,0,0.3)'; c.fillRect(x + 3, y + P - 5, P - 6, 2); c.fillRect(x + P - 5, y + 3, 2, P - 6);
      if (r() < 0.22) { c.strokeStyle = 'rgba(0,0,0,0.35)'; c.lineWidth = 1; c.beginPath(); c.moveTo(x + R(10, 40), y + R(10, 86)); c.lineTo(x + R(50, 86), y + R(10, 86)); c.stroke(); }
      if (r() < 0.12) { c.fillStyle = 'rgba(0,0,0,0.25)'; c.beginPath(); c.arc(x + R(20, 76), y + R(20, 76), R(3, 5), 0, Math.PI * 2); c.fill(); c.strokeStyle = 'rgba(255,255,255,0.08)'; c.stroke(); }
    }
    // neon seams glowing faintly along every 2nd plate line
    for (let x = 0; x <= w; x += P * 2) { c.fillStyle = 'rgba(107,227,255,0.10)'; c.fillRect(x - 1, 0, 2, h); }
    for (let y = 0; y <= h; y += P * 2) { c.fillStyle = 'rgba(107,227,255,0.10)'; c.fillRect(0, y - 1, w, 2); }
    // scorch and light pools
    for (let i = 0; i < 26; i++) glow(c, R(0, w), R(0, h), R(30, 80), pick([0x000000, 0x1a0a22, 0x2a0c1e]), R(0.4, 0.8));
    for (let i = 0; i < 9; i++) glow(c, R(0, w), R(0, h), R(40, 90), pick([PINK, CYAN]), R(0.05, 0.12));
    // hazard-striped rim
    const band = 14;
    c.save(); c.beginPath(); c.rect(0, 0, w, band); c.rect(0, h - band, w, band); c.rect(0, 0, band, h); c.rect(w - band, 0, band, h); c.clip();
    for (let k = -h; k < w + h; k += 26) { c.fillStyle = 'rgba(255,205,70,0.55)'; c.beginPath(); c.moveTo(k, 0); c.lineTo(k + 13, 0); c.lineTo(k + 13 - h, h); c.lineTo(k - h, h); c.closePath(); c.fill(); }
    c.restore();
    c.fillStyle = 'rgba(0,0,0,0.35)'; c.fillRect(band, band, w - band * 2, 2);
    // concentric arena rings with ticks around the centre
    const cx = w / 2, cy = h / 2;
    for (const [rr, a] of [[210, 0.28], [236, 0.16], [120, 0.1]] as const) { c.strokeStyle = rgba(CYAN, a); c.lineWidth = 2; c.beginPath(); c.arc(cx, cy, rr, 0, Math.PI * 2); c.stroke(); }
    for (let i = 0; i < 48; i++) { const a = (i / 48) * Math.PI * 2; c.strokeStyle = rgba(PINK, 0.22); c.lineWidth = 2; c.beginPath(); c.moveTo(cx + Math.cos(a) * 210, cy + Math.sin(a) * 210); c.lineTo(cx + Math.cos(a) * 218, cy + Math.sin(a) * 218); c.stroke(); }
    glow(c, cx, cy, 90, CYAN, 0.06);

    const plate = (x: number, y: number, s: number) => {
      shadow(c, x + 4, y + 5, s * 0.6, s * 0.4, 0.4);
      c.save(); c.translate(x, y); c.rotate(R(-0.4, 0.4));
      c.fillStyle = '#243152'; c.beginPath(); c.moveTo(-s / 2, -s / 2); c.lineTo(s / 2, -s / 2 + 4); c.lineTo(s / 2 - 6, s / 2); c.lineTo(-s / 2 + 3, s / 2 - 5); c.closePath(); c.fill();
      c.strokeStyle = '#0a0f1c'; c.lineWidth = 2; c.stroke();
      c.strokeStyle = rgba(CYAN, 0.35); c.lineWidth = 1; c.beginPath(); c.moveTo(-s / 3, 0); c.lineTo(s / 4, -2); c.stroke();
      c.restore();
    };
    const barrel = (x: number, y: number, s: number) => {
      shadow(c, x + 4, y + 5, s, s * 0.5, 0.45);
      litFill(c, x, y, s, 0x7a5a3a, 0x2c1c10); c.beginPath(); c.arc(x, y, s, 0, Math.PI * 2); c.fill(); outline(c, '#080a12', 2);
      c.strokeStyle = 'rgba(0,0,0,0.5)'; c.lineWidth = 2; c.beginPath(); c.arc(x, y, s * 0.62, 0, Math.PI * 2); c.stroke();
      glow(c, x, y, s * 0.4, PINK, 0.35);
    };
    const crate = (x: number, y: number, s: number) => {
      shadow(c, x + 5, y + 6, s * 0.7, s * 0.36, 0.42);
      c.save(); c.translate(x, y); c.rotate(R(-0.2, 0.2));
      c.fillStyle = '#2e3a5c'; c.fillRect(-s / 2, -s / 2, s, s);
      c.strokeStyle = '#4a5c86'; c.lineWidth = 2; c.strokeRect(-s / 2 + 3, -s / 2 + 3, s - 6, s - 6);
      c.beginPath(); c.moveTo(-s / 2 + 3, -s / 2 + 3); c.lineTo(s / 2 - 3, s / 2 - 3); c.moveTo(s / 2 - 3, -s / 2 + 3); c.lineTo(-s / 2 + 3, s / 2 - 3); c.stroke();
      c.strokeStyle = '#080a12'; c.lineWidth = 2; c.strokeRect(-s / 2, -s / 2, s, s);
      c.restore();
    };
    const cable = (x: number, y: number) => {
      c.strokeStyle = 'rgba(0,0,0,0.5)'; c.lineWidth = 5; c.lineCap = 'round';
      const pts = [0, 1, 2, 3].map(() => [x + R(-60, 60), y + R(-60, 60)] as const);
      c.beginPath(); c.moveTo(x, y); c.bezierCurveTo(pts[0][0], pts[0][1], pts[1][0], pts[1][1], pts[2][0], pts[2][1]); c.stroke();
      c.strokeStyle = rgba(pick([CYAN, PINK]), 0.85); c.lineWidth = 2; c.stroke();
    };
    const spot = () => { let x = R(40, w - 40), y = R(40, h - 40); for (let t = 0; t < 8 && Math.hypot(x - cx, y - cy) < 120; t++) { x = R(40, w - 40); y = R(40, h - 40); } return [x, y] as const; };
    for (let i = 0; i < 22; i++) { const [x, y] = spot(); plate(x, y, R(26, 40)); }
    for (let i = 0; i < 10; i++) { const [x, y] = spot(); barrel(x, y, R(10, 14)); }
    for (let i = 0; i < 8; i++) { const [x, y] = spot(); crate(x, y, R(28, 36)); }
    for (let i = 0; i < 90; i++) { c.fillStyle = rgba(pick([CYAN, PINK, 0xffffff]), R(0.25, 0.7)); c.fillRect(R(0, w), R(0, h), 2, 2); }
  });
}

function drawEnemy(c: CanvasRenderingContext2D, kind: 'chaser' | 'shooter' | 'dasher' | 'boss', r: number) {
  const S = r * 2 + 16, cx = S / 2, cy = S / 2 - 3, col = ENEMY_COLORS[kind];
  const dark = kind === 'chaser' ? 0x6e1430 : kind === 'shooter' ? 0x12504b : kind === 'dasher' ? 0x9a4a1c : 0x3c1a5c;
  const light = kind === 'chaser' ? 0xff9ab0 : kind === 'shooter' ? 0xa8fff0 : kind === 'dasher' ? 0xffd9a0 : 0xe6a8ff;
  shadow(c, cx + 2, cy + r * 0.9, r * 1.0, r * 0.38, 0.4);
  c.beginPath();
  if (kind === 'chaser') {
    // spiked drone: a round core with six glowing spikes
    for (let i = 0; i < 12; i++) { const a = (i / 12) * Math.PI * 2, rr = i % 2 ? r * 0.72 : r * 1.12; c.lineTo(cx + Math.cos(a) * rr, cy + Math.sin(a) * rr); }
    c.closePath(); litFill(c, cx, cy, r, light, dark); c.fill(); outline(c, '#1a0410', 2.5);
  } else if (kind === 'shooter') {
    c.roundRect(cx - r, cy - r, r * 2, r * 2, 5); litFill(c, cx, cy, r, light, dark); c.fill(); outline(c, '#04161a', 2.5);
    c.fillStyle = '#0b2a28'; c.beginPath(); c.roundRect(cx + r * 0.2, cy - r * 0.22, r * 1.25, r * 0.44, 2); c.fill(); outline(c, '#04161a', 1.5);
  } else if (kind === 'dasher') {
    c.moveTo(cx + r * 1.2, cy); c.lineTo(cx - r * 0.9, cy - r * 0.95); c.lineTo(cx - r * 0.5, cy); c.lineTo(cx - r * 0.9, cy + r * 0.95); c.closePath();
    litFill(c, cx, cy, r, light, dark); c.fill(); outline(c, '#2a1206', 2.5);
    c.fillStyle = 'rgba(255,255,255,0.7)'; c.beginPath(); c.moveTo(cx + r * 0.9, cy); c.lineTo(cx, cy - r * 0.35); c.lineTo(cx, cy + r * 0.35); c.closePath(); c.fill();
  } else {
    c.arc(cx, cy, r, 0, Math.PI * 2); litFill(c, cx, cy, r, light, dark); c.fill(); outline(c, '#120818', 3);
    c.strokeStyle = 'rgba(255,255,255,0.45)'; c.lineWidth = 2; c.beginPath(); c.arc(cx, cy, r - 6, 0, Math.PI * 2); c.stroke();
    for (let i = 0; i < 6; i++) { const a = (i / 6) * Math.PI * 2; c.fillStyle = '#2a1238'; c.beginPath(); c.arc(cx + Math.cos(a) * r * 0.82, cy + Math.sin(a) * r * 0.82, 4, 0, Math.PI * 2); c.fill(); outline(c, '#120818', 1.5); }
  }
  // glowing core / eye
  glow(c, cx, cy, r * 0.6, col, 0.6);
  c.fillStyle = kind === 'dasher' ? '#fff3dd' : '#ffffff'; c.beginPath(); c.arc(cx + (kind === 'dasher' ? r * 0.2 : 0), cy, r * (kind === 'boss' ? 0.3 : 0.2), 0, Math.PI * 2); c.fill();
  c.fillStyle = rgba(col, 1); c.beginPath(); c.arc(cx + (kind === 'dasher' ? r * 0.2 : 0), cy, r * (kind === 'boss' ? 0.16 : 0.1), 0, Math.PI * 2); c.fill();
}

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
    bakeArena(this);
    vignette(this, 'vignette', W, H, 0.8);
    lightPool(this, 'lightpool', CYAN);

    // hero: a hover-tank seen from above with twin barrels along +x (the render step rotates it to the aim)
    canvasTex(this, 'hero', 48, 48, (c) => {
      glow(c, 9, 24, 12, PINK, 0.6);
      c.beginPath(); c.moveTo(42, 24); c.lineTo(32, 13); c.lineTo(14, 11); c.lineTo(6, 24); c.lineTo(14, 37); c.lineTo(32, 35); c.closePath();
      litFill(c, 24, 24, 20, 0xc6f6ff, 0x1c6a9e); c.fill(); outline(c, '#04101e', 2.5);
      c.fillStyle = 'rgba(255,255,255,0.22)'; c.beginPath(); c.ellipse(20, 17, 8, 3, -0.3, 0, Math.PI * 2); c.fill();
      c.fillStyle = '#1d2538'; c.beginPath(); c.roundRect(28, 18, 16, 5, 2); c.fill(); c.beginPath(); c.roundRect(28, 25, 16, 5, 2); c.fill(); outline(c, '#04101e', 1.5);
      c.fillStyle = '#0b1d33'; c.beginPath(); c.ellipse(21, 24, 7, 5, 0, 0, Math.PI * 2); c.fill(); outline(c, '#04101e', 1.5);
      glow(c, 21, 23, 7, CYAN, 0.9);
      c.fillStyle = '#ffffff'; c.beginPath(); c.arc(22, 22.5, 2, 0, Math.PI * 2); c.fill();
    });
    canvasTex(this, 'hero_shadow', 48, 24, (c) => shadow(c, 24, 12, 19, 7, 0.45));
    (['chaser', 'shooter', 'dasher', 'boss'] as const).forEach((k) => {
      const r = ER[k], S = r * 2 + 16;
      canvasTex(this, 'e_' + k, S, S, (c) => drawEnemy(c, k, r));
      silhouette(this, 'e_' + k, 'f_' + k);
    });
    canvasTex(this, 'shot', 24, 10, (c) => {
      glow(c, 12, 5, 12, CYAN, 0.7);
      const g = c.createLinearGradient(0, 0, 24, 0); g.addColorStop(0, '#2aa8e0'); g.addColorStop(1, '#eafaff');
      c.fillStyle = g; c.beginPath(); c.roundRect(1, 2, 22, 6, 3); c.fill();
      c.fillStyle = '#ffffff'; c.beginPath(); c.roundRect(11, 3.5, 9, 3, 1.5); c.fill();
    });
    canvasTex(this, 'ebolt', 22, 22, (c) => {
      glow(c, 11, 11, 11, 0xff3a6a, 0.8);
      c.fillStyle = '#ff9aa8'; c.beginPath(); c.arc(11, 11, 5, 0, Math.PI * 2); c.fill();
      c.fillStyle = '#ffffff'; c.beginPath(); c.arc(10, 10, 2, 0, Math.PI * 2); c.fill();
    });
    canvasTex(this, 'shieldfx', 64, 64, (c) => {
      glow(c, 32, 32, 30, CYAN, 0.22);
      c.strokeStyle = rgba(CYAN, 0.95); c.lineWidth = 3; c.beginPath(); c.arc(32, 32, 26, 0, Math.PI * 2); c.stroke();
      c.strokeStyle = 'rgba(255,255,255,0.6)'; c.lineWidth = 1.5; c.beginPath(); c.arc(32, 32, 22, -2.2, -0.9); c.stroke();
    });
    ([['rapid', 0xffd166], ['spread', 0xff8fa3], ['shield', CYAN], ['health', 0x7ee081]] as const).forEach(([k, col]) => canvasTex(this, 'd_' + k, 30, 30, (c) => {
      glow(c, 15, 15, 15, col, 0.55);
      c.fillStyle = rgba(col, 1); c.beginPath(); c.roundRect(3, 3, 24, 24, 7); c.fill(); outline(c, '#0a0f1c', 2);
      c.fillStyle = 'rgba(255,255,255,0.35)'; c.beginPath(); c.roundRect(5, 5, 20, 7, 4); c.fill();
      c.fillStyle = '#ffffff';
      if (k === 'rapid') { c.fillRect(8, 9, 14, 3); c.fillRect(8, 14, 14, 3); c.fillRect(8, 19, 14, 3); }
      else if (k === 'spread') { c.beginPath(); c.moveTo(15, 7); c.lineTo(7, 23); c.lineTo(23, 23); c.closePath(); c.fill(); }
      else if (k === 'shield') { c.beginPath(); c.moveTo(8, 9); c.lineTo(22, 9); c.lineTo(15, 23); c.closePath(); c.fill(); }
      else { c.fillRect(13, 7, 4, 16); c.fillRect(7, 13, 16, 4); }
    }));
    canvasTex(this, 'halo', 64, 64, (c) => glow(c, 32, 32, 32, 0xffffff, 0.9));
    canvasTex(this, 'spark', 16, 16, (c) => glow(c, 8, 8, 8, 0xffffff, 1));
    makeButtonTexture(this, 'btn', 150, 38, 0x1c2540, 0xff6bd6); makeButtonTexture(this, 'btn_big', 260, 56, 0x1c2540, 0xff6bd6);
    this.scene.start('MainMenu');
  }
}
