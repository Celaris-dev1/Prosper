import Phaser from 'phaser';

export const WAVE_PLACEHOLDER = '--';

export interface WaveReadResult {
  value: string;
  rawWave: number | null;
  rawTotal: number | null;
  usedPlaceholder: boolean;
}

/**
 * Sanitizes a wave read. Wave numbers must be finite integers >= 0 and,
 * when a total is supplied, not exceed it. Bad data renders placeholders.
 */
export function sanitizeWaveRead(
  waveRaw: unknown,
  totalRaw: unknown
): WaveReadResult {
  const waveOk =
    typeof waveRaw === 'number' && Number.isFinite(waveRaw) && waveRaw >= 0;
  const totalOk =
    totalRaw === undefined ||
    totalRaw === null ||
    (typeof totalRaw === 'number' && Number.isFinite(totalRaw) && totalRaw > 0);
  if (!waveOk || !totalOk) {
    return { value: WAVE_PLACEHOLDER, rawWave: null, rawTotal: null, usedPlaceholder: true };
  }
  const wave = Math.floor(waveRaw as number);
  let total: number | null = null;
  if (typeof totalRaw === 'number') {
    total = Math.floor(totalRaw);
    if (wave > total) {
      return { value: WAVE_PLACEHOLDER, rawWave: null, rawTotal: null, usedPlaceholder: true };
    }
  }
  const totalText = total !== null ? `/${total}` : '';
  return {
    value: `${wave}${totalText}`,
    rawWave: wave,
    rawTotal: total,
    usedPlaceholder: false,
  };
}

/**
 * Wave counter element of the HUD. Camera-fixed via setScrollFactor(0).
 */
export class WaveDisplay {
  private scene: Phaser.Scene;
  private x: number;
  private y: number;
  private label: string;
  private text: Phaser.GameObjects.Text;
  private lastValue: string = WAVE_PLACEHOLDER;

  constructor(scene: Phaser.Scene, x: number, y: number, label = 'Wave') {
    this.scene = scene;
    this.x = x;
    this.y = y;
    this.label = label;
    this.text = scene.add
      .text(x, y, `${label}: ${WAVE_PLACEHOLDER}`, {
        fontFamily: 'Georgia, serif',
        fontSize: '20px',
        color: '#aaddff',
        stroke: '#000000',
        strokeThickness: 3,
      })
      .setOrigin(0, 0.5)
      .setScrollFactor(0)
      .setDepth(1000);
  }

  update(
    waveProvider: { getCurrentWave(): number; getTotalWaves(): number } | null | undefined
  ): WaveReadResult {
    let waveRaw: unknown = null;
    let totalRaw: unknown = null;
    if (waveProvider && typeof waveProvider.getCurrentWave === 'function') {
      try {
        waveRaw = waveProvider.getCurrentWave();
        if (typeof waveProvider.getTotalWaves === 'function') {
          totalRaw = waveProvider.getTotalWaves();
        }
      } catch {
        waveRaw = null;
      }
    }
    const result = sanitizeWaveRead(waveRaw, totalRaw);
    if (result.value !== this.lastValue) {
      this.lastValue = result.value;
      this.text.setText(`${this.label}: ${result.value}`);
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