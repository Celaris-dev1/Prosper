import { clampDisplay, HUD_COLORS, HUD_DEPTH, HUD_LAYOUT } from './constants';

export interface HealthBarGraphics {
  setDepth(depth: number): this;
  fillStyle(color: number, alpha?: number): this;
  fillRect(x: number, y: number, width: number, height: number): this;
  lineStyle(width: number, color: number, alpha?: number): this;
  strokeRect(x: number, y: number, width: number, height: number): this;
  clear(): this;
}

export class HealthBar {
  private graphics: HealthBarGraphics;
  private current: number;
  private maximum: number;

  constructor(graphics: HealthBarGraphics, maximum: number = 100) {
    this.graphics = graphics;
    this.maximum = maximum > 0 ? maximum : 100;
    this.current = this.maximum;
    this.graphics.setDepth(HUD_DEPTH.bar);
    this.draw();
  }

  setMaximum(maximum: number): void {
    this.maximum = maximum > 0 ? maximum : 1;
    this.current = clampDisplay(this.current, 0, this.maximum);
    this.draw();
  }

  setValue(value: number): void {
    this.current = clampDisplay(value, 0, this.maximum);
    this.draw();
  }

  getValue(): number {
    return this.current;
  }

  getRatio(): number {
    return this.maximum > 0 ? this.current / this.maximum : 0;
  }

  private colorForRatio(ratio: number): number {
    if (ratio > 0.6) return HUD_COLORS.healthHigh;
    if (ratio > 0.3) return HUD_COLORS.healthMid;
    return HUD_COLORS.healthLow;
  }

  private draw(): void {
    const g = this.graphics;
    const ratio = this.getRatio();
    const w = HUD_LAYOUT.healthBarWidth;
    const h = HUD_LAYOUT.healthBarHeight;
    const x = HUD_LAYOUT.healthX;
    const y = HUD_LAYOUT.healthY;

    g.clear();
    g.fillStyle(HUD_COLORS.healthBack, 1);
    g.fillRect(x, y, w, h);
    g.fillStyle(this.colorForRatio(ratio), 1);
    g.fillRect(x, y, Math.max(0, w * ratio), h);
    g.lineStyle(2, HUD_COLORS.border, 1);
    g.strokeRect(x, y, w, h);
  }
}