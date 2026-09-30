import Phaser from 'phaser';

export type PopupKind = 'damage' | 'block' | 'heal';

export interface PopupStyle {
  color: number;
  prefix: string;
  stroke: number;
}

const STYLES: Record<PopupKind, PopupStyle> = {
  damage: { color: 0xff5555, prefix: '-', stroke: 0x330000 },
  block: { color: 0x7fd8ff, prefix: '+', stroke: 0x002233 },
  heal: { color: 0x7fff9f, prefix: '+', stroke: 0x003311 },
};

/**
 * DamagePopups: floating damage/block/heal numbers in the battle scene.
 * Numbers rise and fade; a small pool cap prevents popup spam.
 */
export class DamagePopups {
  private scene: Phaser.Scene;
  private maxPopups: number;
  private active: Phaser.GameObjects.Text[] = [];

  constructor(scene: Phaser.Scene, maxPopups = 24) {
    this.scene = scene;
    this.maxPopups = Math.max(1, maxPopups);
  }

  /** Show a popup of the given kind at (x, y) with the given amount. */
  show(x: number, y: number, amount: number, kind: PopupKind = 'damage'): void {
    if (!Number.isFinite(amount) || amount <= 0) return;
    if (!Number.isFinite(x) || !Number.isFinite(y)) return;
    if (this.active.length >= this.maxPopups) {
      const oldest = this.active.shift();
      oldest?.destroy();
    }

    const style = STYLES[kind];
    const text = this.scene.add
      .text(x, y, `${style.prefix}${Math.round(amount)}`, {
        fontFamily: 'Georgia, serif',
        fontSize: '28px',
        color: `#${style.color.toString(16).padStart(6, '0')}`,
        stroke: `#${style.stroke.toString(16).padStart(6, '0')}`,
        strokeThickness: 4,
      })
      .setOrigin(0.5)
      .setDepth(900);

    this.active.push(text);
    this.scene.tweens.add({
      targets: text,
      y: y - 60,
      alpha: { from: 1, to: 0 },
      scale: { from: 1.15, to: 1 },
      duration: 800,
      ease: 'Quad.out',
      onComplete: () => {
        const idx = this.active.indexOf(text);
        if (idx >= 0) this.active.splice(idx, 1);
        text.destroy();
      },
    });
  }

  showDamage(x: number, y: number, amount: number, color?: number): void {
    this.show(x, y, amount, 'damage');
    if (color !== undefined) {
      const last = this.active[this.active.length - 1];
      last?.setColor(`#${color.toString(16).padStart(6, '0')}`);
    }
  }

  showBlock(x: number, y: number, amount: number): void {
    this.show(x, y, amount, 'block');
  }

  showHeal(x: number, y: number, amount: number): void {
    this.show(x, y, amount, 'heal');
  }

  /** Remove all live popups immediately (e.g. on scene shutdown). */
  clear(): void {
    for (const t of this.active) t.destroy();
    this.active.length = 0;
  }

  destroy(): void {
    this.clear();
  }
}