/**
 * Enemy waves constants and difficulty scaling helpers.
 */

export const ENEMY_TYPES = ['scout', 'fighter', 'meteor_big'] as const;
export type EnemyType = (typeof ENEMY_TYPES)[number];

export const WAVE_CONSTANTS = {
  MAX_WAVE_COUNT: 20,
  BASE_COUNT: 5,
  COUNT_PER_WAVE: 2,
  BASE_SPEED: 60,
  SPEED_PER_WAVE: 6,
  BASE_SPAWN_INTERVAL_MS: 1000,
  MIN_SPAWN_INTERVAL_MS: 300,
  SPAWN_INTERVAL_REDUCTION_MS: 40,
} as const;

export interface ScaledWave {
  count: number;
  speed: number;
  spawnIntervalMs: number;
}

/**
 * Scale difficulty parameters for a given wave number (1-based).
 */
export function scaleWave(wave: number): ScaledWave {
  const w = Math.max(1, Math.floor(wave));
  const count = WAVE_CONSTANTS.BASE_COUNT + (w - 1) * WAVE_CONSTANTS.COUNT_PER_WAVE;
  const speed = WAVE_CONSTANTS.BASE_SPEED + (w - 1) * WAVE_CONSTANTS.SPEED_PER_WAVE;
  const spawnIntervalMs = Math.max(
    WAVE_CONSTANTS.MIN_SPAWN_INTERVAL_MS,
    WAVE_CONSTANTS.BASE_SPAWN_INTERVAL_MS - (w - 1) * WAVE_CONSTANTS.SPAWN_INTERVAL_REDUCTION_MS
  );
  return { count, speed, spawnIntervalMs };
}