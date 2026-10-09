import Phaser from 'phaser';

// Presentation only: car shadows, tyre smoke and off-track dust. Nothing here
// reads or writes gameplay state; glue.ts decides when to emit.

interface Puff {
  img: Phaser.GameObjects.Image;
  life: number;
  max: number;
  vx: number;
  vy: number;
  s0: number;
  s1: number;
  a0: number;
}

export class CarFx {
  private readonly scene: Phaser.Scene;
  private readonly shadows: { car: Phaser.GameObjects.Image; shadow: Phaser.GameObjects.Image }[] = [];
  private readonly puffs: Puff[] = [];
  private readonly pool: Phaser.GameObjects.Image[] = [];

  constructor(scene: Phaser.Scene) {
    this.scene = scene;
  }

  /** Soft contact shadow: the car silhouette, tinted black, offset to the south-east. */
  addShadow(car: Phaser.GameObjects.Image, key: string): void {
    const shadow = this.scene.add.image(car.x + 6, car.y + 9, key)
      .setTint(0x000000)
      .setAlpha(0.3)
      .setScale(car.scaleX, car.scaleY)
      .setRotation(car.rotation)
      .setDepth(4);
    this.shadows.push({ car, shadow });
  }

  /** Puff of smoke or dust. Colour is a tint on the soft radial texture. */
  emit(x: number, y: number, tint: number, size: number, alpha: number, lifeMs: number): void {
    let img = this.pool.pop();
    if (!img) {
      img = this.scene.add.image(x, y, 'tr_smoke');
    } else {
      img.setActive(true).setVisible(true).setPosition(x, y);
    }
    img.setTint(tint).setDepth(7).setAlpha(alpha).setScale(size * 0.4).setRotation(Math.random() * 6.28);
    if (this.puffs.length >= 80) {
      const old = this.puffs.shift();
      if (old) this.recycle(old.img);
    }
    this.puffs.push({
      img, life: 0, max: lifeMs,
      vx: (Math.random() - 0.5) * 26, vy: (Math.random() - 0.5) * 26,
      s0: size * 0.4, s1: size * 1.5, a0: alpha,
    });
  }

  update(dt: number): void {
    for (const s of this.shadows) {
      if (!s.car.active) continue;
      s.shadow.setPosition(s.car.x + 6, s.car.y + 9).setRotation(s.car.rotation);
    }
    for (let i = this.puffs.length - 1; i >= 0; i--) {
      const p = this.puffs[i];
      p.life += dt;
      const k = Math.min(1, p.life / p.max);
      const sec = dt / 1000;
      p.img.x += p.vx * sec;
      p.img.y += p.vy * sec;
      p.img.setScale(p.s0 + (p.s1 - p.s0) * k);
      p.img.setAlpha(p.a0 * (1 - k));
      if (k >= 1) {
        this.puffs.splice(i, 1);
        this.recycle(p.img);
      }
    }
  }

  private recycle(img: Phaser.GameObjects.Image): void {
    img.setActive(false).setVisible(false);
    this.pool.push(img);
  }

  destroy(): void {
    for (const s of this.shadows) s.shadow.destroy();
    this.shadows.length = 0;
    for (const p of this.puffs) p.img.destroy();
    this.puffs.length = 0;
    for (const img of this.pool) img.destroy();
    this.pool.length = 0;
  }
}

/** Dark rounded HUD panel with a gold edge. Stays put on screen (scroll factor 0). */
export function hudPanel(scene: Phaser.Scene, x: number, y: number, w: number, h: number, depth = 29): Phaser.GameObjects.Graphics {
  const g = scene.add.graphics().setDepth(depth).setScrollFactor(0);
  g.fillStyle(0x08111c, 0.72);
  g.fillRoundedRect(x, y, w, h, 10);
  g.lineStyle(2, 0xffd54a, 0.55);
  g.strokeRoundedRect(x + 1, y + 1, w - 2, h - 2, 10);
  g.lineStyle(1, 0xffffff, 0.12);
  g.strokeRoundedRect(x + 4, y + 4, w - 8, h - 8, 8);
  return g;
}
