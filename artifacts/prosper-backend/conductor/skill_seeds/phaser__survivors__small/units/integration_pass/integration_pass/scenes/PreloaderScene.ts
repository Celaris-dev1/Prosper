import Phaser from 'phaser';
import { W, H, makeButtonTexture, label } from '../../../ui_system/Ui';
import { canvasTex, glow, shadow, litFill, outline, rng, silhouette, vignette, lightPool, rgba } from '../../../ui_system/Art';

const SOUNDS = ['click_001', 'confirmation_001', 'error_004', 'impactGeneric_light_000', 'impactPlate_light_000', 'impactSoft_heavy_000', 'powerUp3', 'phaserUp1', 'lowDown', 'jingles_HIT03', 'jingles_HIT00'];
export const ENEMY_COLORS = { grunt: 0xe0605a, fast: 0xf2a65a, tank: 0x8e5ad1 } as const;
const GEM = 0x6be3ff;

// The whole arena floor is painted once: grass and dirt patches, a worn stone ring, tufts, cracks and scattered props.
// Props are decoration only (no collision), so the baked texture never affects the simulation.
function bakeArena(scene: Phaser.Scene) {
  canvasTex(scene, 'arena', W, H, (c, w, h) => {
    const r = rng(20240611), R = (a: number, b: number) => a + (b - a) * r();
    const pick = <T,>(a: T[]) => a[Math.floor(r() * a.length)];
    const base = c.createLinearGradient(0, 0, w * 0.3, h);
    base.addColorStop(0, '#2d4029'); base.addColorStop(1, '#1d2a1c');
    c.fillStyle = base; c.fillRect(0, 0, w, h);
    // mottled ground: broad soft patches of moss, grass and bare dirt
    for (let i = 0; i < 90; i++) glow(c, R(0, w), R(0, h), R(50, 150), pick([0x3f5d35, 0x36502e, 0x243a20, 0x4b4029, 0x56493a]), R(0.3, 0.6));
    // dirt speckle and pebbles
    for (let i = 0; i < 1400; i++) { c.fillStyle = rgba(pick([0x0f1a0e, 0x6d6446, 0x8a9a6a, 0x3c321f]), R(0.25, 0.6)); c.fillRect(R(0, w), R(0, h), R(1, 3), R(1, 3)); }
    // worn stone ring with flagstones around the centre
    const cx = w / 2, cy = h / 2, ring = 236;
    for (let i = 0; i < 46; i++) {
      const a = (i / 46) * Math.PI * 2, rr = ring + R(-6, 6), sx = cx + Math.cos(a) * rr, sy = cy + Math.sin(a) * rr;
      c.save(); c.translate(sx, sy); c.rotate(a + Math.PI / 2 + R(-0.12, 0.12));
      const sw = R(30, 40), sh = R(20, 26), g = c.createLinearGradient(-sw / 2, -sh / 2, sw / 2, sh / 2);
      g.addColorStop(0, '#6f7466'); g.addColorStop(1, '#4b4f45');
      c.fillStyle = 'rgba(0,0,0,0.28)'; c.beginPath(); c.roundRect(-sw / 2 + 2, -sh / 2 + 3, sw, sh, 4); c.fill();
      c.fillStyle = g; c.beginPath(); c.roundRect(-sw / 2, -sh / 2, sw, sh, 4); c.fill();
      c.strokeStyle = 'rgba(20,24,20,0.7)'; c.lineWidth = 2; c.stroke();
      c.restore();
    }
    glow(c, cx, cy, ring + 40, 0x8ee3ff, 0.05);
    // grass tufts and flowers
    for (let i = 0; i < 700; i++) {
      const x = R(0, w), y = R(0, h), col = pick([0x6f9a4a, 0x557a3a, 0x8fb35c, 0x3e5e2e]);
      c.strokeStyle = rgba(col, 0.9); c.lineWidth = 1.6; c.lineCap = 'round';
      for (let b = 0; b < 3; b++) { const ang = R(-0.9, 0.9) - Math.PI / 2; c.beginPath(); c.moveTo(x, y); c.quadraticCurveTo(x + Math.cos(ang) * 4, y + Math.sin(ang) * 2, x + Math.cos(ang) * R(5, 9), y + Math.sin(ang) * R(5, 9)); c.stroke(); }
    }
    for (let i = 0; i < 40; i++) { c.fillStyle = pick(['#f2e6a0', '#e8a0b0', '#c9d8ff']); c.beginPath(); c.arc(R(0, w), R(0, h), R(1.4, 2.4), 0, Math.PI * 2); c.fill(); }
    // cracks
    c.strokeStyle = 'rgba(12,16,10,0.55)'; c.lineWidth = 1.5;
    for (let i = 0; i < 9; i++) { let x = R(0, w), y = R(0, h); c.beginPath(); c.moveTo(x, y); for (let s = 0; s < 6; s++) { x += R(-18, 18); y += R(-14, 14); c.lineTo(x, y); } c.stroke(); }

    const rock = (x: number, y: number, s: number) => {
      shadow(c, x + 4, y + s * 0.35, s * 1.05, s * 0.45, 0.4);
      const n = 7, pts: [number, number][] = [];
      for (let k = 0; k < n; k++) { const a = (k / n) * Math.PI * 2, rr = s * R(0.7, 1); pts.push([x + Math.cos(a) * rr, y + Math.sin(a) * rr * 0.8]); }
      const poly = () => { c.beginPath(); pts.forEach(([px, py], k) => (k ? c.lineTo(px, py) : c.moveTo(px, py))); c.closePath(); };
      poly(); litFill(c, x, y, s, 0x9a9a92, 0x4a4a46); c.fill(); c.strokeStyle = '#1b1b18'; c.lineWidth = 2; c.stroke();
      c.fillStyle = 'rgba(255,255,255,0.18)'; c.beginPath(); c.ellipse(x - s * 0.25, y - s * 0.3, s * 0.35, s * 0.18, -0.4, 0, Math.PI * 2); c.fill();
    };
    const bush = (x: number, y: number, s: number) => {
      shadow(c, x + 6, y + s * 0.7, s * 1.2, s * 0.5, 0.42);
      const puffs = 7 + Math.floor(R(0, 4));
      for (let k = 0; k < puffs; k++) { const a = R(0, Math.PI * 2), d = R(0, s * 0.6); c.fillStyle = pick(['#1f3a1f', '#244526', '#1a3019']); c.beginPath(); c.arc(x + Math.cos(a) * d, y + Math.sin(a) * d * 0.7, s * R(0.42, 0.62), 0, Math.PI * 2); c.fill(); }
      for (let k = 0; k < 5; k++) { c.fillStyle = pick(['#4f7d3c', '#5d8f45', '#6fa055']); c.beginPath(); c.arc(x + R(-s * 0.4, s * 0.3), y + R(-s * 0.4, s * 0.1), s * R(0.12, 0.2), 0, Math.PI * 2); c.fill(); }
    };
    const bones = (x: number, y: number) => {
      shadow(c, x + 3, y + 5, 22, 6, 0.3);
      c.strokeStyle = '#d8d1bc'; c.lineWidth = 5; c.lineCap = 'round'; const ang = R(-0.5, 0.5);
      const dx = Math.cos(ang) * 22, dy = Math.sin(ang) * 22;
      c.beginPath(); c.moveTo(x - dx, y - dy); c.lineTo(x + dx, y + dy); c.stroke();
      c.fillStyle = '#e6dfca'; for (const sgn of [-1, 1]) for (const o of [-4, 4]) { c.beginPath(); c.arc(x + sgn * dx + Math.cos(ang + 1.57) * o, y + sgn * dy + Math.sin(ang + 1.57) * o, 3.6, 0, Math.PI * 2); c.fill(); }
    };
    const crate = (x: number, y: number, s: number) => {
      const a = R(-0.15, 0.15);
      shadow(c, x + 6, y + s * 0.55, s * 0.75, s * 0.32, 0.4);
      c.save(); c.translate(x, y); c.rotate(a);
      c.fillStyle = '#6e4b2a'; c.fillRect(-s / 2, -s / 2, s, s);
      c.fillStyle = '#8a6036'; c.fillRect(-s / 2 + 3, -s / 2 + 3, s - 6, s - 6);
      c.strokeStyle = '#3d2814'; c.lineWidth = 2;
      for (let k = -1; k <= 1; k++) { c.beginPath(); c.moveTo(-s / 2 + 3, k * s / 4); c.lineTo(s / 2 - 3, k * s / 4); c.stroke(); }
      c.strokeRect(-s / 2, -s / 2, s, s);
      c.fillStyle = '#2a1c0e'; for (const [px, py] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) { c.beginPath(); c.arc(px * (s / 2 - 5), py * (s / 2 - 5), 1.8, 0, Math.PI * 2); c.fill(); }
      c.restore();
    };
    // props scattered around the ring and the outer field, kept clear of the exact centre
    const spot = () => { let x = R(30, w - 30), y = R(30, h - 30); for (let t = 0; t < 8 && Math.hypot(x - cx, y - cy) < 110; t++) { x = R(30, w - 30); y = R(30, h - 30); } return [x, y] as const; };
    for (let i = 0; i < 26; i++) { const [x, y] = spot(); rock(x, y, R(7, 18)); }
    for (let i = 0; i < 18; i++) { const [x, y] = spot(); bush(x, y, R(16, 26)); }
    for (let i = 0; i < 9; i++) { const [x, y] = spot(); bones(x, y); }
    for (let i = 0; i < 7; i++) { const [x, y] = spot(); crate(x, y, R(26, 34)); }
  });
}

function drawEnemy(c: CanvasRenderingContext2D, kind: 'grunt' | 'fast' | 'tank', r: number) {
  const S = r * 2 + 16, cx = S / 2, cy = S / 2 - 3;
  const dark = kind === 'grunt' ? 0x7a2230 : kind === 'fast' ? 0xb5582a : 0x4c2a7e, light = kind === 'grunt' ? 0xff9a8a : kind === 'fast' ? 0xffd08a : 0xc9a2ff;
  shadow(c, cx + 2, cy + r * 0.9, r * 1.0, r * 0.38, 0.38);
  c.beginPath();
  if (kind === 'fast') {
    for (let i = 0; i < 14; i++) { const a = (i / 14) * Math.PI * 2 - Math.PI / 2, rr = i % 2 ? r * 0.68 : r * 1.08; c.lineTo(cx + Math.cos(a) * rr, cy + Math.sin(a) * rr); }
    c.closePath();
    litFill(c, cx, cy, r, light, dark); c.fill(); outline(c);
  } else if (kind === 'tank') {
    c.roundRect(cx - r * 0.95, cy - r * 0.85, r * 1.9, r * 1.75, r * 0.5);
    litFill(c, cx, cy, r, light, dark); c.fill(); outline(c, '#120a1c', 3);
    c.strokeStyle = 'rgba(20,10,30,0.55)'; c.lineWidth = 2;
    c.beginPath(); c.moveTo(cx - r * 0.7, cy - r * 0.1); c.lineTo(cx + r * 0.7, cy - r * 0.1); c.moveTo(cx, cy - r * 0.85); c.lineTo(cx, cy + r * 0.9); c.stroke();
    c.fillStyle = 'rgba(255,255,255,0.14)'; c.beginPath(); c.ellipse(cx - r * 0.35, cy - r * 0.5, r * 0.4, r * 0.18, -0.5, 0, Math.PI * 2); c.fill();
  } else {
    c.arc(cx, cy, r, 0, Math.PI * 2);
    litFill(c, cx, cy, r, light, dark); c.fill(); outline(c);
    if (kind === 'grunt') { c.fillStyle = '#e8e0cc'; for (const sgn of [-1, 1]) { c.beginPath(); c.moveTo(cx + sgn * r * 0.5, cy - r * 0.75); c.lineTo(cx + sgn * r * 0.78, cy - r * 1.22); c.lineTo(cx + sgn * r * 0.2, cy - r * 0.85); c.fill(); } }
  }
  // eyes: angry brows over glowing eyes, looking forward
  const ey = kind === 'tank' ? cy - r * 0.35 : cy - r * 0.12, ex = r * (kind === 'tank' ? 0.42 : 0.36), er = kind === 'fast' ? r * 0.2 : r * 0.24;
  for (const sgn of [-1, 1]) {
    c.fillStyle = kind === 'tank' ? '#ffb0a0' : '#fff6dc';
    c.beginPath(); c.ellipse(cx + sgn * ex, ey, er, er * (kind === 'fast' ? 0.7 : 1), 0, 0, Math.PI * 2); c.fill();
    c.fillStyle = '#16080e'; c.beginPath(); c.arc(cx + sgn * ex + r * 0.07, ey + r * 0.02, er * 0.5, 0, Math.PI * 2); c.fill();
    if (kind !== 'fast') { c.strokeStyle = '#16080e'; c.lineWidth = 2; c.beginPath(); c.moveTo(cx + sgn * ex - er, ey - er * 1.25 + (sgn * 1.8)); c.lineTo(cx + sgn * ex + er, ey - er * 1.25 - (sgn * 1.8)); c.stroke(); }
  }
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
    vignette(this, 'vignette', W, H);
    lightPool(this, 'lightpool', 0xffd98a);

    // hero: a lantern-bearer seen from above, lamp pointing along +x (the render step rotates it toward the nearest enemy)
    canvasTex(this, 'hero', 48, 48, (c) => {
      glow(c, 40, 24, 14, 0xffe7a0, 0.55);
      c.beginPath(); c.arc(24, 24, 17, 0, Math.PI * 2); litFill(c, 24, 24, 17, 0xffe08a, 0xb8741e); c.fill(); outline(c, '#1a1008', 3);
      c.fillStyle = '#7a4a1c'; c.beginPath(); c.arc(22, 24, 9, 0, Math.PI * 2); c.fill(); outline(c, '#1a1008', 2);
      c.fillStyle = '#f1d6a6'; c.beginPath(); c.arc(21, 23, 5, 0, Math.PI * 2); c.fill();
      c.fillStyle = '#2a2a40'; c.beginPath(); c.roundRect(24, 19, 16, 10, 3); c.fill(); outline(c, '#101018', 1.5);
      c.fillStyle = '#fff4cc'; c.beginPath(); c.arc(41, 24, 4.5, 0, Math.PI * 2); c.fill(); outline(c, '#7a5a10', 1.5);
      c.fillStyle = 'rgba(255,255,255,0.22)'; c.beginPath(); c.ellipse(16, 15, 6, 3, -0.6, 0, Math.PI * 2); c.fill();
    });
    canvasTex(this, 'hero_shadow', 48, 24, (c) => shadow(c, 24, 12, 18, 7, 0.45));
    (['grunt', 'fast', 'tank'] as const).forEach((k) => {
      const r = k === 'tank' ? 19 : k === 'fast' ? 9 : 12, S = r * 2 + 16;
      canvasTex(this, 'e_' + k, S, S, (c) => drawEnemy(c, k, r));
      silhouette(this, 'e_' + k, 'f_' + k);
    });
    canvasTex(this, 'shot', 22, 10, (c) => {
      glow(c, 11, 5, 11, 0xffd36a, 0.7);
      const g = c.createLinearGradient(0, 0, 22, 0); g.addColorStop(0, '#ffb14a'); g.addColorStop(1, '#fff7c8');
      c.fillStyle = g; c.beginPath(); c.roundRect(1, 2, 20, 6, 3); c.fill();
      c.fillStyle = '#ffffff'; c.beginPath(); c.roundRect(10, 3.5, 9, 3, 1.5); c.fill();
    });
    canvasTex(this, 'gem', 22, 22, (c) => {
      glow(c, 11, 11, 11, GEM, 0.5);
      c.beginPath(); c.moveTo(11, 1); c.lineTo(20, 11); c.lineTo(11, 21); c.lineTo(2, 11); c.closePath();
      const g = c.createLinearGradient(2, 1, 20, 21); g.addColorStop(0, '#d8f8ff'); g.addColorStop(0.5, '#6be3ff'); g.addColorStop(1, '#2a7fd0');
      c.fillStyle = g; c.fill(); outline(c, '#0c3050', 1.2);
      c.fillStyle = 'rgba(255,255,255,0.85)'; c.beginPath(); c.moveTo(11, 4); c.lineTo(14, 9); c.lineTo(11, 11); c.lineTo(8, 9); c.closePath(); c.fill();
    });
    canvasTex(this, 'gem_glow', 64, 64, (c) => glow(c, 32, 32, 32, GEM, 0.85));
    canvasTex(this, 'spark', 16, 16, (c) => glow(c, 8, 8, 8, 0xffffff, 1));
    makeButtonTexture(this, 'btn', 150, 38, 0x1c2540, 0xffd166); makeButtonTexture(this, 'btn_big', 260, 56, 0x1c2540, 0xffd166); makeButtonTexture(this, 'card', 250, 170, 0x1c2540, 0xffd166);
    this.scene.start('MainMenu');
  }
}
