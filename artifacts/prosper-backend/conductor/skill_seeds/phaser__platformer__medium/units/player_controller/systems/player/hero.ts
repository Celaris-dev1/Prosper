import Phaser from 'phaser';

// The player character for the template's "hero" knob. 'kenney' (the default) keeps the Kenney sprite. Every other
// choice is drawn from shapes into the same five texture keys at the same 128px frame size, so the hitbox, the
// walk animation and the state reporting stay exactly as they are. The body sits in the hitbox box (32,30 64x96).
export const HERO_CHOICES = ['kenney', 'penguin', 'astronaut', 'robot', 'fox', 'knight', 'cat'] as const;

const FRAME = 128;
const BODY = { x: 32, y: 30, w: 64, h: 96 };
const OUTLINE_PX = 2;
const INK = 0x1a1a2e;

type Pose = 'idle' | 'walkA' | 'walkB' | 'jump' | 'hit';

const TEXTURES: Array<[string, Pose]> = [
  ['player_idle', 'idle'],
  ['player_walk_a', 'walkA'],
  ['player_walk_b', 'walkB'],
  ['player_jump', 'jump'],
  ['player_hit', 'hit'],
];

// Replaces the Kenney player textures with the chosen character. Call after the images load and before the
// animations are registered. Does nothing for the default look.
export function applyHero(scene: Phaser.Scene, hero: string): void {
  if (!(HERO_CHOICES as readonly string[]).includes(hero) || hero === 'kenney') return;
  for (const [key, pose] of TEXTURES) {
    const raw = `${key}__raw`;
    if (scene.textures.exists(raw)) scene.textures.remove(raw);
    const g = scene.make.graphics({}, false);
    drawHero(g, hero, BODY.x, BODY.y, BODY.w, BODY.h, pose);
    g.generateTexture(raw, FRAME, FRAME);
    g.destroy();
    const src = scene.textures.get(raw).getSourceImage() as HTMLCanvasElement;
    const copy = document.createElement('canvas');
    copy.width = FRAME; copy.height = FRAME;
    copy.getContext('2d')!.drawImage(src, 0, 0);
    scene.textures.remove(raw);
    if (scene.textures.exists(key)) scene.textures.remove(key);
    addOutlineAndShadow(scene, copy, key, pose);
  }
}

// The shapes, drawn over a body box: x, y, w, h. The side view faces right.
export function drawHero(g: Phaser.GameObjects.Graphics, hero: string, x: number, y: number, w: number, h: number, pose: Pose = 'idle') {
  // the 2D look layer recolours greens and blues to the world theme; a character keeps its own colours
  const w0 = window as any; w0.__prosperKeepColours = true;
  try { drawBody(g, hero, x, y, w, h, pose); } finally { w0.__prosperKeepColours = false; }
}

function drawBody(g: Phaser.GameObjects.Graphics, hero: string, x0: number, y0: number, w: number, h: number, pose: Pose) {
  // poses: the walk lifts one foot in turn, the jump tucks both feet up and lifts the body, the hit recoils
  const jump = pose === 'jump' ? -3 : 0;
  const x = x0 + (pose === 'hit' ? -4 : 0), y = y0 + jump;
  const feetA: [number, number] = pose === 'walkA' ? [-2, -6] : pose === 'jump' ? [-1, -7] : pose === 'hit' ? [-2, 0] : [0, 0];
  const feetB: [number, number] = pose === 'walkB' ? [-2, -6] : pose === 'jump' ? [1, -7] : pose === 'hit' ? [2, 0] : [0, 0];
  const r = Math.min(w, h) * 0.35;
  const eye = (ex: number, ey: number, s = 3.2) => {
    if (pose === 'hit') { g.lineStyle(2, INK, 1).lineBetween(ex - s, ey, ex + s, ey); return; }
    g.fillStyle(INK, 1).fillCircle(ex, ey, s);
    g.fillStyle(0xffffff, 1).fillCircle(ex + 1, ey - 1, s * 0.38);
  };
  const feet = (c: number) => {
    g.fillStyle(c, 1)
      .fillRoundedRect(x + 2 + feetA[0], y + h - 12 + feetA[1], 12, 12, 5)
      .fillRoundedRect(x + w - 12 + feetB[0], y + h - 12 + feetB[1], 12, 12, 5);
  };
  switch (hero) {
    case 'penguin':
      feet(0xff9f1c);
      g.fillStyle(0x1f2433, 1).fillRoundedRect(x, y, w, h - 8, r);
      g.fillStyle(0xf4f6fb, 1).fillRoundedRect(x + w * 0.38, y + h * 0.3, w * 0.58, h * 0.58, r * 0.8);
      g.fillStyle(0xf4f6fb, 1).fillCircle(x + w * 0.72, y + h * 0.2, w * 0.2);
      eye(x + w * 0.76, y + h * 0.19, 2.8);
      g.fillStyle(0xff9f1c, 1).fillTriangle(x + w - 2, y + h * 0.23, x + w + 8, y + h * 0.27, x + w - 2, y + h * 0.31);
      g.fillStyle(0x151a26, 1).fillRoundedRect(x - 3, y + h * 0.36, 8, h * 0.34, 4);
      break;
    case 'astronaut':
      feet(0x8a94a8);
      g.fillStyle(0xb9c2d3, 1).fillRoundedRect(x - 4, y + h * 0.28, 10, h * 0.4, 4);
      g.fillStyle(0xf2f4f8, 1).fillRoundedRect(x + 2, y + h * 0.3, w - 4, h * 0.6, 8);
      g.fillStyle(0xf2f4f8, 1).fillCircle(x + w / 2, y + h * 0.2, w * 0.48);
      g.fillStyle(0x2b3a67, 1).fillRoundedRect(x + w * 0.4, y + h * 0.1, w * 0.56, h * 0.18, 7);
      g.fillStyle(0xffffff, 0.7).fillRoundedRect(x + w * 0.5, y + h * 0.12, w * 0.18, 4, 2);
      g.fillStyle(0xff6b4a, 1).fillRect(x + w * 0.3, y + h * 0.5, w * 0.4, 5);
      break;
    case 'robot':
      feet(0x4a5266);
      g.fillStyle(0x9aa4b8, 1).fillRoundedRect(x + 2, y + h * 0.34, w - 4, h * 0.54, 5);
      g.fillStyle(0xc5cdda, 1).fillRoundedRect(x + 3, y + 4, w - 6, h * 0.3, 5);
      g.lineStyle(2, 0x4a5266, 1).lineBetween(x + w / 2, y + 4, x + w / 2, y - 4);
      g.fillStyle(0xff4d6d, 1).fillCircle(x + w / 2, y - 5, 3);
      g.fillStyle(INK, 1).fillRoundedRect(x + w * 0.45, y + h * 0.1, w * 0.48, h * 0.12, 3);
      g.fillStyle(0x7cf7ff, 1).fillCircle(x + w * 0.62, y + h * 0.16, 2.5).fillCircle(x + w * 0.84, y + h * 0.16, 2.5);
      g.fillStyle(0xffc857, 1).fillCircle(x + w / 2, y + h * 0.58, 4);
      break;
    case 'fox':
      feet(0x3a2418);
      g.fillStyle(0xe8742a, 1).fillTriangle(x - 10, y + h * 0.5, x + 4, y + h * 0.4, x + 4, y + h * 0.75);
      g.fillStyle(0xfff3e6, 1).fillTriangle(x - 10, y + h * 0.5, x - 4, y + h * 0.48, x - 4, y + h * 0.58);
      g.fillStyle(0xe8742a, 1).fillRoundedRect(x, y + h * 0.15, w, h * 0.73, r);
      g.fillTriangle(x + w * 0.35, y + h * 0.2, x + w * 0.45, y - 2, x + w * 0.6, y + h * 0.18);
      g.fillTriangle(x + w * 0.65, y + h * 0.2, x + w * 0.8, y - 2, x + w * 0.92, y + h * 0.2);
      g.fillStyle(0xfff3e6, 1).fillRoundedRect(x + w * 0.5, y + h * 0.3, w * 0.5, h * 0.4, 8);
      eye(x + w * 0.72, y + h * 0.3, 2.8);
      g.fillStyle(INK, 1).fillCircle(x + w, y + h * 0.4, 2.5);
      break;
    case 'knight':
      feet(0x3c4250);
      g.fillStyle(0xb31b34, 1).fillRoundedRect(x - 3, y + h * 0.3, 8, h * 0.5, 3);
      g.fillStyle(0xa9b3c4, 1).fillRoundedRect(x + 2, y + h * 0.32, w - 4, h * 0.56, 6);
      g.fillStyle(0xcfd6e2, 1).fillRoundedRect(x + 2, y + 2, w - 4, h * 0.32, 9);
      g.fillStyle(INK, 1).fillRect(x + w * 0.5, y + h * 0.15, w * 0.46, 4);
      g.fillStyle(0xd94f5c, 1).fillTriangle(x + w * 0.3, y + 3, x + w * 0.5, y - 9, x + w * 0.6, y + 3);
      g.fillStyle(0xffd166, 1).fillRect(x + w * 0.2, y + h * 0.55, w * 0.6, 4);
      g.fillStyle(0xe8edf5, 1).fillRect(x + w + 4, y + h * 0.08, 3.5, h * 0.52);   // sword blade
      g.fillStyle(0xffd166, 1).fillRect(x + w, y + h * 0.6, 12, 3.5);             // crossguard
      g.fillStyle(0x6b4a2b, 1).fillRect(x + w + 5, y + h * 0.64, 3.5, h * 0.14);  // grip
      break;
    case 'cat':
      feet(0x2d2d3a);
      g.lineStyle(5, 0x5c5c70, 1).beginPath(); g.moveTo(x + 3, y + h * 0.7); g.lineTo(x - 6, y + h * 0.45); g.lineTo(x - 3, y + h * 0.3); g.strokePath();
      g.fillStyle(0x5c5c70, 1).fillRoundedRect(x, y + h * 0.15, w, h * 0.73, r);
      g.fillTriangle(x + w * 0.3, y + h * 0.2, x + w * 0.38, y, x + w * 0.55, y + h * 0.17);
      g.fillTriangle(x + w * 0.7, y + h * 0.17, x + w * 0.88, y, x + w * 0.96, y + h * 0.22);
      g.fillStyle(0xe8e4ef, 1).fillRoundedRect(x + w * 0.5, y + h * 0.4, w * 0.44, h * 0.38, 8);
      g.fillStyle(0xb6ff6b, 1).fillCircle(x + w * 0.66, y + h * 0.3, 3).fillCircle(x + w * 0.88, y + h * 0.3, 3);
      g.fillStyle(INK, 1).fillRect(x + w * 0.65, y + h * 0.27, 1.5, 6).fillRect(x + w * 0.87, y + h * 0.27, 1.5, 6);
      break;
    default:
      break;
  }
}

// Adds a dark outline around the character and a soft ground shadow under its feet, then stores the result as
// the texture `key`. The outline is the silhouette stamped around the body, so it follows any shape.
function addOutlineAndShadow(scene: Phaser.Scene, src: HTMLCanvasElement, key: string, pose: Pose): void {
  const sil = document.createElement('canvas');
  sil.width = FRAME; sil.height = FRAME;
  const sc = sil.getContext('2d')!;
  sc.drawImage(src, 0, 0);
  sc.globalCompositeOperation = 'source-in';
  sc.fillStyle = '#1a1a2e';
  sc.fillRect(0, 0, FRAME, FRAME);

  const tex = scene.textures.createCanvas(key, FRAME, FRAME);
  if (!tex) return;
  const ctx = tex.getContext();
  ctx.fillStyle = pose === 'jump' ? 'rgba(20,20,40,0.12)' : 'rgba(20,20,40,0.3)';
  ctx.beginPath();
  ctx.ellipse(FRAME / 2, BODY.y + BODY.h - 1, 24, 4, 0, 0, Math.PI * 2);
  ctx.fill();
  for (let i = 0; i < 16; i++) {
    const a = (i / 16) * Math.PI * 2;
    ctx.drawImage(sil, Math.round(Math.cos(a) * OUTLINE_PX), Math.round(Math.sin(a) * OUTLINE_PX));
  }
  ctx.drawImage(src, 0, 0);
  tex.refresh();
}
