import Phaser from 'phaser';

/** Placeholder shown when the economy read is missing or non-finite. */
export const GOLD_PLACEHOLDER = '--';

export interface GoldReadResult {
  value: string;
  raw: number | null;
  usedPlaceholder: boolean;
}

/**
 * Sanitizes a gold read from the economy system. Anything that is not a
 * finite non-negative integer renders a placeholder instead of NaN.
 */
export function sanitizeGoldRead(raw: unknown): GoldReadResult {
  if (typeof raw !== 'number' || !Number.isFinite(raw) || raw < 0) {
    return { value: GOLD_PLACEHOLDER, raw: null, usedPlaceholder: true };
  }
  const rounded = Math.floor(raw);
  return { value: String(rounded), raw: rounded, usedPlaceholder: false };
}

/**
 * Gold counter element of the HUD. Fixed to the camera (setScrollFactor(0))
 * so it never moves with the world camera.
 */
export class GoldDisplay {
  private scene: Phaser.Scene;
  private x: number;
  private y: number;
  private label: string;
  private text: Phaser.GameObjects.Text;
  private lastValue: string = GOLD_PLACEHOLDER;

  constructor(scene: Phaser.Scene, x: number, y: number, label = 'Gold') {
    this.scene = scene;
    this.x = x;
    this.y = y;
    this.label = label;
    this.text = scene.add
      .text(x, y, `${label}: ${GOLD_PLACEHOLDER}`, {
        fontFamily: 'Georgia, serif',
        fontSize: '20px',
        color: '#ffd700',
        stroke: '#000000',
        strokeThickness: 3,
      })
      .setOrigin(0, 0.5)
      .setScrollFactor(0)
      .setDepth(1000);
  }

  /** Reads gold from an economy provider each frame; falls back to placeholder. */
  update(goldProvider: { getGold(): number } | null | undefined): GoldReadResult {
    let raw: unknown = null;
    if (goldProvider && typeof goldProvider.getGold === 'function') {
      try {
        raw = goldProvider.getGold();
      } catch {
        raw = null;
      }
    }
    const result = sanitizeGoldRead(raw);
    if (result.value !== this.lastValue) {
      this.lastValue = result.value;
      this.text.setText(`${this.label}: ${result.value}`);
      if (result.usedPlaceholder) {
        this.text.setColor('#ff6666');
      } else {
        this.text.setColor('#ffd700');
      }
    }
    return result;
  }

  getPosition(): { x: number; y: number } {
    return { x: this.x, y: this.y };
  }

  destroy(): void {
    this.text.destroy();
  }
}