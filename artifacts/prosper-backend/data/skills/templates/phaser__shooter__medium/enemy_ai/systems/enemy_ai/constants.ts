import Phaser from 'phaser';

/** Enemy archetype identifiers used across the enemy_ai unit. */
export type EnemyKind = 'runner' | 'spitter' | 'beetle';

/** Per-archetype tuning stats. */
export interface EnemyStats {
  health: number;
  speed: number;
  /** Radius (px) at which contact damage is dealt / overlap resolved. */
  radius: number;
  /** Damage dealt to the player on contact. */
  contactDamage: number;
  /** Multiplier applied to incoming damage (beetle shell < 1). */
  damageReduction: number;
  /** Preferred distance from the player (spitters keep range). */
  preferredRange: number;
  /** Milliseconds between ranged attacks (spitters). */
  fireIntervalMs: number;
  /** Projectile speed for ranged attacks. */
  projectileSpeed: number;
  /** Zigzag frequency (runner). */
  zigzagFrequency: number;
  /** Zigzag amplitude (runner). */
  zigzagAmplitude: number;
  /** Texture key from the asset manifest. */
  texture: string;
}

export const ENEMY_STATS: Record<EnemyKind, EnemyStats> = {
  runner: {
    health: 2,
    speed: 190,
    radius: 20,
    contactDamage: 1,
    damageReduction: 1,
    preferredRange: 0,
    fireIntervalMs: 0,
    projectileSpeed: 0,
    zigzagFrequency: 7.5,
    zigzagAmplitude: 90,
    texture: 'enemy_scout',
  },
  spitter: {
    health: 3,
    speed: 80,
    radius: 22,
    contactDamage: 1,
    damageReduction: 1,
    preferredRange: 260,
    fireIntervalMs: 1600,
    projectileSpeed: 240,
    zigzagFrequency: 2.2,
    zigzagAmplitude: 24,
    texture: 'enemy_fighter',
  },
  beetle: {
    health: 10,
    speed: 55,
    radius: 26,
    contactDamage: 2,
    damageReduction: 0.45,
    preferredRange: 0,
    fireIntervalMs: 0,
    projectileSpeed: 0,
    zigzagFrequency: 0,
    zigzagAmplitude: 0,
    texture: 'enemy_heavy',
  },
};

/** Hard cap on simultaneous live enemies (performance guard). */
export const MAX_ENEMIES = 60;

/** Enemies further than this from the arena are culled as out of bounds. */
export const OUT_OF_BOUNDS_MARGIN = 160;

/** Minimum separation enforced between enemies (overlap resolution). */
export const ENEMY_SEPARATION = 34;

/** Maximum enemies a single wave definition may declare. */
export const MAX_WAVE_SIZE = 200;

/** Texture key for enemy projectiles. */
export const ENEMY_PROJECTILE_TEXTURE = 'laser_enemy';

/** Audio key played when an enemy fires. */
export const ENEMY_FIRE_SFX = 'sfx_enemy_laser';

/** Clamp a value into [min, max]; returns min for non-finite input. */
export function clampFinite(value: number, min: number, max: number): number {
  if (!Number.isFinite(value)) return min;
  return Phaser.Math.Clamp(value, min, max);
}