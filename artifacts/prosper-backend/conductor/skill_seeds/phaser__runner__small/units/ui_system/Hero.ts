import Phaser from 'phaser';

// The player character, drawn from shapes so it needs no image files. The template's "hero" knob picks one to fit the
// brief (a penguin for an ice run, an astronaut in space). x, y, w, h is the body box; the side view faces right.
export const HEROES = ['blob', 'penguin', 'astronaut', 'robot', 'fox', 'knight', 'cat'] as const;
export type Hero = typeof HEROES[number];

export function drawHero(g: Phaser.GameObjects.Graphics, hero: string, x: number, y: number, w: number, h: number) {
  // the 2D look layer recolours greens and blues to the world theme; a character keeps its own colours
  const w0 = window as any; w0.__prosperKeepColours = true;
  try { drawBody(g, hero, x, y, w, h); } finally { w0.__prosperKeepColours = false; }
}

function drawBody(g: Phaser.GameObjects.Graphics, hero: string, x: number, y: number, w: number, h: number) {
  const r = Math.min(w, h) * 0.35, eye = (ex: number, ey: number, s = 3.2) => { g.fillStyle(0x1a1a2e, 1).fillCircle(ex, ey, s); g.fillStyle(0xffffff, 1).fillCircle(ex + 1, ey - 1, s * 0.38); };
  const feet = (c: number) => { g.fillStyle(c, 1).fillRoundedRect(x + 2, y + h - 12, 12, 12, 5).fillRoundedRect(x + w - 12, y + h - 12, 12, 12, 5); };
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
      g.fillStyle(0xb9c2d3, 1).fillRoundedRect(x - 4, y + h * 0.28, 10, h * 0.4, 4);   // backpack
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
      g.fillStyle(0x1a1a2e, 1).fillRoundedRect(x + w * 0.45, y + h * 0.1, w * 0.48, h * 0.12, 3);
      g.fillStyle(0x7cf7ff, 1).fillCircle(x + w * 0.62, y + h * 0.16, 2.5).fillCircle(x + w * 0.84, y + h * 0.16, 2.5);
      g.fillStyle(0xffc857, 1).fillCircle(x + w / 2, y + h * 0.58, 4);
      break;
    case 'fox':
      feet(0x3a2418);
      g.fillStyle(0xe8742a, 1).fillTriangle(x - 10, y + h * 0.5, x + 4, y + h * 0.4, x + 4, y + h * 0.75);  // tail
      g.fillStyle(0xfff3e6, 1).fillTriangle(x - 10, y + h * 0.5, x - 4, y + h * 0.48, x - 4, y + h * 0.58);
      g.fillStyle(0xe8742a, 1).fillRoundedRect(x, y + h * 0.15, w, h * 0.73, r);
      g.fillTriangle(x + w * 0.35, y + h * 0.2, x + w * 0.45, y - 2, x + w * 0.6, y + h * 0.18);
      g.fillTriangle(x + w * 0.65, y + h * 0.2, x + w * 0.8, y - 2, x + w * 0.92, y + h * 0.2);
      g.fillStyle(0xfff3e6, 1).fillRoundedRect(x + w * 0.5, y + h * 0.3, w * 0.5, h * 0.4, 8);
      eye(x + w * 0.72, y + h * 0.3, 2.8); g.fillStyle(0x1a1a2e, 1).fillCircle(x + w, y + h * 0.4, 2.5);
      break;
    case 'knight':
      feet(0x3c4250);
      g.fillStyle(0xb31b34, 1).fillRoundedRect(x - 3, y + h * 0.3, 8, h * 0.5, 3);   // cape
      g.fillStyle(0xa9b3c4, 1).fillRoundedRect(x + 2, y + h * 0.32, w - 4, h * 0.56, 6);
      g.fillStyle(0xcfd6e2, 1).fillRoundedRect(x + 2, y + 2, w - 4, h * 0.32, 9);
      g.fillStyle(0x1a1a2e, 1).fillRect(x + w * 0.5, y + h * 0.15, w * 0.46, 4);
      g.fillStyle(0xd94f5c, 1).fillTriangle(x + w * 0.3, y + 3, x + w * 0.5, y - 9, x + w * 0.6, y + 3);
      g.fillStyle(0xffd166, 1).fillRect(x + w * 0.2, y + h * 0.55, w * 0.6, 4);
      break;
    case 'cat':
      feet(0x2d2d3a);
      g.lineStyle(5, 0x5c5c70, 1).beginPath(); g.moveTo(x + 3, y + h * 0.7); g.lineTo(x - 6, y + h * 0.45); g.lineTo(x - 3, y + h * 0.3); g.strokePath();
      g.fillStyle(0x5c5c70, 1).fillRoundedRect(x, y + h * 0.15, w, h * 0.73, r);
      g.fillTriangle(x + w * 0.3, y + h * 0.2, x + w * 0.38, y, x + w * 0.55, y + h * 0.17);
      g.fillTriangle(x + w * 0.7, y + h * 0.17, x + w * 0.88, y, x + w * 0.96, y + h * 0.22);
      g.fillStyle(0xe8e4ef, 1).fillRoundedRect(x + w * 0.5, y + h * 0.4, w * 0.44, h * 0.38, 8);
      g.fillStyle(0xb6ff6b, 1).fillCircle(x + w * 0.66, y + h * 0.3, 3).fillCircle(x + w * 0.88, y + h * 0.3, 3);
      g.fillStyle(0x1a1a2e, 1).fillRect(x + w * 0.65, y + h * 0.27, 1.5, 6).fillRect(x + w * 0.87, y + h * 0.27, 1.5, 6);
      break;
    default:   // blob: the template's original runner
      g.fillStyle(0xffb347, 1).fillRoundedRect(x, y, w, h - 6, 12); g.fillStyle(0xffd9a0, 1).fillRoundedRect(x + 4, y + 4, w - 8, 18, 8);
      eye(x + w - 9, y + 14);
      g.fillStyle(0x3a2a6e, 1).fillRoundedRect(x + 2, y + h - 20, 12, 14, 5).fillRoundedRect(x + w - 12, y + h - 20, 12, 14, 5);
  }
}
