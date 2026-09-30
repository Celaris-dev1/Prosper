import Phaser from 'phaser';

export const LIVES_PLACEHOLDER = '--';

export interface LivesReadResult {
  value: string;
  raw: number | null;
  usedPlaceholder: boolean;
}

/** Sanitizes a lives read; non-finite or negative values render a placeholder. */
export function sanitizeLivesRead(raw: unknown): LivesReadResult {
  if (typeof raw !== 'number' || !Number.isFinite(raw) || raw < 0) {
    return { value: LIVES_PLACEHOLDER, raw: null, usedPlaceholder: true };
  }
  const rounded = Math.floor(raw);
  return { value: String(rounded), raw: rounded, usedPlaceholder: false };
}

/**
 * Lives counter element of the HUD. Fixed to the camera so it stays put
 * while the world scrolls.
 */
export class LivesDisplay {
  private scene: Phaser.Scene;
  private x: number;
  private y: number;
  private label: string;
  private text: Phaser.GameObjects.Text;
  private lastValue: string = LIVES_PLACEHOLDER;

  constructor(scene: Phaser.Scene, x: number, y: number, label = 'Lives') {
    this.scene = scene;
    this.x = x;
    this.y = y;
    this.label = label;
    this.text = scene.add
      .text(x, y, `${label}: ${LIVES_PLACEHOLDER}`, {
        fontFamily: 'Georgia, serif',
        fontSize: '20px',
        color: '#ff4444',
        stroke: '#000000',
        strokeThickness: 3,
      })
      .setOrigin(0, 0.5)
      .setScrollFactor(0)
      .setDepth(1000);
  }

  update(livesProvider: { getLives(): number } | null | undefined): LivesReadResult {
    let raw: unknown = null;
    if (livesProvider && typeof livesProvider.getLives === 'function') {
      try {
        raw = livesProvider.getLives();
      } catch {
        raw = null;
      }
    }
    const result = sanitizeLivesRead(raw);
    if (result.value !== this.lastValue) {
      this.lastValue = result.value;
      this.text.setText(`${this.label}: ${result.value}`);
      this.text.setColor(result.usedPlaceholder ? '#ff6666' : '#ff4444');
      if (result.raw !== null && result.raw <= 3) {
        this.text.setColor('#ff0000');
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