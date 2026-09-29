import Phaser from 'phaser';

/** Boss stats and tuning constants for the Void Runner mothership boss. */

export const BOSS_TEXTURE = 'enemy_ufo';
export const BOSS_LASER_TEXTURE = 'laser_enemy';
export const BOSS_EXPLOSION_TEXTURE = 'explosion';
export const BOSS_LASER_SFX = 'sfx_enemy_laser';
export const BOSS_EXPLODE_SFX = 'sfx_explode';

export interface BossPhase {
  /** Health fraction (0..1) at which this phase begins. */
  healthThreshold: number;
  /** Movement speed in px/s. */
  moveSpeed: number;
  /** Fire interval in ms. */
  fireInterval: number;
  /** Attack pattern ids active in this phase. */
  patterns: string[];
}

export const BOSS_STATS = {
  maxHealth: 60,
  contactDamage: 2,
  projectileDamage: 1,
  projectileSpeed: 260,
  entryY: 120,
  entryDurationMs: 2500,
  swayAmplitude: 180,
  swayPeriodMs: 4200,
  scoreValue: 5000,
} as const;

export const BOSS_PHASES: BossPhase[] = [
  { healthThreshold: 1.0, moveSpeed: 90, fireInterval: 1100, patterns: ['aimed_shot'] },
  { healthThreshold: 0.66, moveSpeed: 130, fireInterval: 850, patterns: ['aimed_shot', 'spread_shot'] },
  { healthThreshold: 0.33, moveSpeed: 170, fireInterval: 650, patterns: ['spread_shot', 'radial_burst'] },
];

export const BOSS_LIMITS = {
  minHealth: 0,
  maxHealth: 200,
  minFireInterval: 150,
  maxFireInterval: 5000,
  minProjectilesPerVolley: 1,
  maxProjectilesPerVolley: 24,
  maxActiveProjectiles: 120,
  outOfBoundsMargin: 64,
} as const;

/** Clamp a numeric value, returning fallback when non-finite. */
export function clampFinite(value: unknown, min: number, max: number, fallback: number): number {
  const n = Number(value);
  if (!Number.isFinite(n)) return fallback;
  return Phaser.Math.Clamp(n, min, max);
}

/** Validate boss health against thresholds; returns the phase index for a health value. */
export function phaseIndexForHealth(health: number, maxHealth: number): number {
  const frac = clampFinite(health, BOSS_LIMITS.minHealth, maxHealth, 0) / Math.max(1, maxHealth);
  let idx = 0;
  for (let i = 0; i < BOSS_PHASES.length; i++) {
    if (frac <= BOSS_PHASES[i].healthThreshold) idx = i;
  }
  return idx;
}