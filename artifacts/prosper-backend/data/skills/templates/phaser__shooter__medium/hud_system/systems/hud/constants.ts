export const HUD_COLORS = {
  background: 0x0a0a12,
  border: 0x3a3a5a,
  healthHigh: 0x33cc55,
  healthMid: 0xccaa33,
  healthLow: 0xcc3333,
  healthBack: 0x222233,
  text: '#ffffff',
  textDim: '#8888aa',
  score: '#ffdd55',
  wave: '#55aaff',
  danger: '#ff4444',
} as const;

export const HUD_DEPTH = {
  background: 900,
  bar: 910,
  text: 920,
  effect: 930,
  overlay: 990,
} as const;

export const HUD_LAYOUT = {
  margin: 16,
  healthBarWidth: 260,
  healthBarHeight: 18,
  scoreX: 16,
  scoreY: 48,
  waveX: 16,
  waveY: 72,
  healthX: 16,
  healthY: 16,
} as const;

export const HUD_TIMING = {
  flashDuration: 250,
  pulseDuration: 400,
  fadeDuration: 600,
  shakeIntensity: 4,
  shakeDuration: 120,
} as const;

export function clampDisplay(value: number, min: number, max: number): number {
  if (min > max) {
    const t = min;
    min = max;
    max = t;
  }
  if (value < min) return min;
  if (value > max) return max;
  return value;
}

export function formatNumber(value: number): string {
  if (!isFinite(value)) return '0';
  const rounded = Math.round(value);
  if (Math.abs(rounded) >= 1000000) {
    return (rounded / 1000000).toFixed(1) + 'M';
  }
  if (Math.abs(rounded) >= 10000) {
    return (rounded / 1000).toFixed(1) + 'K';
  }
  return String(rounded);
}