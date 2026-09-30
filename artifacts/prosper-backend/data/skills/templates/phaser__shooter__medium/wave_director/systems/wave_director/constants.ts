/**
 * Wave Director constants.
 * Tunable values for wave pacing, intermission countdowns, and safety timers.
 */

/** Total number of waves in the campaign. */
export const TOTAL_WAVES = 10;

/** Seconds of intermission countdown between waves. */
export const INTERMISSION_SECONDS = 5;

/** Seconds of "get ready" grace after a wave banner before spawning begins. */
export const BANNER_SECONDS = 2;

/**
 * If any enemy survives this many seconds after the last spawn of a wave,
 * it is auto-killed so the wave can never soft-lock (stuck/unreachable bugs).
 */
export const WAVE_TIMEOUT_SECONDS = 90;

/** Minimum delay (ms) between individual enemy spawns within a wave. */
export const SPAWN_INTERVAL_MS = 450;

/** Default enemy composition per wave index (1-based). */
export interface WaveComposition {
  runners: number;
  beetles: number;
  spitters: number;
}

/**
 * Wave table: composition for each wave. If the director runs past the end
 * of this table, the campaign is considered complete (victory, fail-safe).
 */
export const WAVE_TABLE: WaveComposition[] = [
  { runners: 4, beetles: 0, spitters: 0 },
  { runners: 6, beetles: 2, spitters: 0 },
  { runners: 6, beetles: 3, spitters: 1 },
  { runners: 8, beetles: 4, spitters: 2 },
  { runners: 8, beetles: 5, spitters: 3 },
  { runners: 10, beetles: 6, spitters: 3 },
  { runners: 10, beetles: 8, spitters: 4 },
  { runners: 12, beetles: 8, spitters: 5 },
  { runners: 12, beetles: 10, spitters: 6 },
  { runners: 14, beetles: 12, spitters: 8 },
];

/** Clamp a finite number into [min, max]; non-finite values fall back to `fallback`. */
export function clampFinite(value: number, min: number, max: number, fallback: number): number {
  if (!Number.isFinite(value)) return fallback;
  return Math.min(max, Math.max(min, value));
}

/** Total enemy count for a wave composition. */
export function compositionTotal(comp: WaveComposition): number {
  return Math.max(0, comp.runners) + Math.max(0, comp.beetles) + Math.max(0, comp.spitters);
}