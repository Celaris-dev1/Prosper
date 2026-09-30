import Phaser from 'phaser';

/** Default debounce window (ms) guarding against rapid double-clicks. */
export const DEFAULT_DEBOUNCE_MS = 250;

export interface DebouncedButtonOptions {
  x: number;
  y: number;
  width: number;
  height: number;
  label: string;
  onClick: () => void;
  debounceMs?: number;
  fillColor?: number;
  disabledFillColor?: number;
  textColor?: string;
}

/**
 * A camera-fixed HUD button that debounces rapid clicks: clicks arriving
 * within `debounceMs` of the last accepted click are ignored.
 */
export class DebouncedButton {
  private scene: Phaser.Scene;
  private rect: Phaser.GameObjects.Rectangle;
  private text: Phaser.GameObjects.Text;
  private onClick: () => void;
  private debounceMs: number;
  private lastAcceptedAt = -Infinity;
  private enabled = true;
  private fillColor: number;
  private disabledFillColor: number;
  private suppressedClicks = 0;

  constructor(scene: Phaser.Scene, opts: DebouncedButtonOptions) {
    this.scene = scene;
    this.onClick = opts.onClick;
    this.debounceMs =
      typeof opts.debounceMs === 'number' && opts.debounceMs >= 0
        ? opts.debounceMs
        : DEFAULT_DEBOUNCE_MS;
    this.fillColor = opts.fillColor ?? 0x336633;
    this.disabledFillColor = opts.disabledFillColor ?? 0x555555;

    this.rect = scene.add
      .rectangle(opts.x, opts.y, opts.width, opts.height, this.fillColor)
      .setOrigin(0.5)
      .setScrollFactor(0)
      .setDepth(1001)
      .setInteractive({ useHandCursor: true });
    this.text = scene.add
      .text(opts.x, opts.y, opts.label, {
        fontFamily: 'Georgia, serif',
        fontSize: '16px',
        color: opts.textColor ?? '#ffffff',
      })
      .setOrigin(0.5)
      .setScrollFactor(0)
      .setDepth(1002);

    this.rect.on('pointerdown', () => this.handleClick());
    this.rect.on('pointerover', () => {
      if (this.enabled) this.rect.setFillStyle(0x448844);
    });
    this.rect.on('pointerout', () => {
      this.rect.setFillStyle(this.enabled ? this.fillColor : this.disabledFillColor);
    });
  }

  /**
   * Debounced click handler. Returns true when the click was accepted.
   * Time source is injectable for tests.
   */
  handleClick(now: number = this.scene.time.now): boolean {
    if (!this.enabled) {
      this.suppressedClicks += 1;
      return false;
    }
    if (now - this.lastAcceptedAt < this.debounceMs) {
      this.suppressedClicks += 1;
      return false;
    }
    this.lastAcceptedAt = now;
    this.onClick();
    return true;
  }

  setEnabled(enabled: boolean): void {
    this.enabled = enabled;
    this.rect.setFillStyle(enabled ? this.fillColor : this.disabledFillColor);
  }

  isEnabled(): boolean {
    return this.enabled;
  }

  setLabel(label: string): void {
    this.text.setText(label);
  }

  getSuppressedClicks(): number {
    return this.suppressedClicks;
  }

  /** The clickable background rectangle, so panels can re-parent it. */
  getRect(): Phaser.GameObjects.Rectangle {
    return this.rect;
  }

  /** The button caption, so panels can re-parent it. */
  getText(): Phaser.GameObjects.Text {
    return this.text;
  }

  destroy(): void {
    this.rect.destroy();
    this.text.destroy();
  }
}

/** Convenience alias used by the HUD scene. */
export const HudButton = DebouncedButton;
export type HudButton = DebouncedButton;

/**
 * Wraps a callback so that calls arriving within `debounceMs` of the last
 * accepted call are ignored. Returns the wrapped function plus a way to
 * inspect how many calls were suppressed (useful in tests).
 */
export function createDebouncedClick(
  onClick: () => void,
  debounceMs: number = DEFAULT_DEBOUNCE_MS,
  now: () => number = () => Date.now()
): ((...args: unknown[]) => boolean) & { suppressedCount(): number } {
  let lastAcceptedAt = -Infinity;
  let suppressed = 0;
  const wrapped = (..._args: unknown[]): boolean => {
    const t = now();
    if (t - lastAcceptedAt < debounceMs) {
      suppressed += 1;
      return false;
    }
    lastAcceptedAt = t;
    onClick();
    return true;
  };
  wrapped.suppressedCount = () => suppressed;
  return wrapped;
}