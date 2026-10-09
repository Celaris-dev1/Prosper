// Procedural art helpers shared by the arena templates: canvas-drawn textures (outlined sprites with shadows, baked floors,
// vignettes, glows) built once in the preloader. Nothing here touches game state.
import Phaser from 'phaser';

export const rgba = (hex: number, a: number) => `rgba(${(hex >> 16) & 255},${(hex >> 8) & 255},${hex & 255},${a})`;

// Seeded RNG (mulberry32) so the baked art is identical on every load and never touches the game's own random stream.
export function rng(seed: number) {
  let s = seed >>> 0 || 1;
  return () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = s;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// Creates a canvas-backed texture once; `draw` paints it. A no-op when the key already exists.
export function canvasTex(scene: Phaser.Scene, key: string, w: number, h: number, draw: (c: CanvasRenderingContext2D, w: number, h: number) => void) {
  if (scene.textures.exists(key)) return;
  const tex = scene.textures.createCanvas(key, w, h);
  if (!tex) return;
  const c = tex.getContext();
  draw(c, w, h);
  tex.refresh();
}

// Soft radial light: colour fading to transparent at radius r.
export function glow(c: CanvasRenderingContext2D, x: number, y: number, r: number, hex: number, a = 1) {
  const g = c.createRadialGradient(x, y, 0, x, y, r);
  g.addColorStop(0, rgba(hex, a));
  g.addColorStop(1, rgba(hex, 0));
  c.fillStyle = g;
  c.fillRect(x - r, y - r, r * 2, r * 2);
}

// Contact shadow under an object.
export function shadow(c: CanvasRenderingContext2D, x: number, y: number, rx: number, ry: number, a = 0.35) {
  c.fillStyle = `rgba(0,0,0,${a})`;
  c.beginPath();
  c.ellipse(x, y, rx, ry, 0, 0, Math.PI * 2);
  c.fill();
}

// Lit body: light top-left, dark bottom-right, so round things read as 3D.
export function litFill(c: CanvasRenderingContext2D, x: number, y: number, r: number, light: number, dark: number) {
  const g = c.createRadialGradient(x - r * 0.35, y - r * 0.4, r * 0.1, x, y, r * 1.1);
  g.addColorStop(0, rgba(light, 1));
  g.addColorStop(1, rgba(dark, 1));
  c.fillStyle = g;
}

export function outline(c: CanvasRenderingContext2D, color = '#120a10', w = 2.5) {
  c.strokeStyle = color;
  c.lineWidth = w;
  c.lineJoin = 'round';
  c.stroke();
}

// White silhouette of an existing texture (hit-flash frames).
export function silhouette(scene: Phaser.Scene, src: string, dst: string) {
  if (scene.textures.exists(dst) || !scene.textures.exists(src)) return;
  const from = scene.textures.get(src).getSourceImage() as HTMLCanvasElement | HTMLImageElement;
  canvasTex(scene, dst, from.width, from.height, (c, w, h) => {
    c.drawImage(from, 0, 0);
    c.globalCompositeOperation = 'source-in';
    c.fillStyle = '#ffffff';
    c.fillRect(0, 0, w, h);
  });
}

// Darkens the screen edges so the eye is drawn to the lit centre.
export function vignette(scene: Phaser.Scene, key: string, w: number, h: number, edge = 0.78) {
  canvasTex(scene, key, w, h, (c, W, H) => {
    const cx = W / 2, cy = H / 2, inner = Math.min(W, H) * 0.34, outer = Math.hypot(cx, cy);
    const g = c.createRadialGradient(cx, cy, inner, cx, cy, outer);
    g.addColorStop(0, 'rgba(4,6,14,0)');
    g.addColorStop(0.6, `rgba(4,6,14,${edge * 0.35})`);
    g.addColorStop(1, `rgba(4,6,14,${edge})`);
    c.fillStyle = g;
    c.fillRect(0, 0, W, H);
  });
}

// Round 'pool of light' used around the hero (additive blend at runtime).
export function lightPool(scene: Phaser.Scene, key: string, hex: number) {
  canvasTex(scene, key, 320, 320, (c) => glow(c, 160, 160, 160, hex, 0.9));
}
