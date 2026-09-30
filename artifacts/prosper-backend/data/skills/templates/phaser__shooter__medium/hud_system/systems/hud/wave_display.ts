import { clampDisplay, formatNumber, HUD_COLORS, HUD_DEPTH, HUD_LAYOUT } from './constants';

export interface WaveTextLike {
  setDepth(depth: number): this;
  setText(text: string): this;
  setX(x: number): this;
  setY(y: number): this;
}

export class WaveDisplay {
  private text: WaveTextLike;
  private wave: number;
  private totalWaves: number;

  constructor(text: WaveTextLike, totalWaves: number = 0) {
    this.text = text;
    this.totalWaves = totalWaves >= 0 ? totalWaves : 0;
    this.wave = 0;
    this.text.setDepth(HUD_DEPTH.text);
    this.text.setX(HUD_LAYOUT.waveX);
    this.text.setY(HUD_LAYOUT.waveY);
    this.render();
  }

  setWave(wave: number): void {
    this.wave = clampDisplay(Math.floor(wave), 0, 999999);
    this.render();
  }

  setTotalWaves(total: number): void {
    this.totalWaves = total >= 0 ? Math.floor(total) : 0;
    this.render();
  }

  getWave(): number {
    return this.wave;
  }

  next(): void {
    this.setWave(this.wave + 1);
  }

  private render(): void {
    let label = 'WAVE: ' + formatNumber(this.wave);
    if (this.totalWaves > 0) {
      label += ' / ' + formatNumber(this.totalWaves);
    }
    this.text.setText(label);
  }
}

export function createWaveTextStyle(): Record<string, unknown> {
  return {
    fontFamily: 'monospace',
    fontSize: '18px',
    color: HUD_COLORS.wave,
  };
}