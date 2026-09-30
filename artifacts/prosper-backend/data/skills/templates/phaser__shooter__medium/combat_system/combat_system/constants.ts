/**
 * Design constants for the combat system.
 * Every damage value, rate, and speed used by CombatSystem comes from here —
 * gameplay code must never hardcode its own damage numbers.
 */

export const COMBAT = {
  /** Damage dealt by a single player projectile. */
  PLAYER_DAMAGE: 1,
  /** Damage dealt by an enemy spit projectile (before armor). */
  ENEMY_DAMAGE: 1,
  /** Flat damage reduction applied by beetle armor to each incoming hit. */
  BEETLE_ARMOR: 1,
  /** Minimum damage a hit always deals after armor mitigation (never fully immune). */
  MIN_DAMAGE_AFTER_ARMOR: 1,
  /** Player fire rate limit in milliseconds between shots. */
  PLAYER_FIRE_INTERVAL_MS: 180,
  /** Default enemy spit cooldown in milliseconds. */
  ENEMY_FIRE_INTERVAL_MS: 900,
  /** Player projectile speed in px/s. */
  PLAYER_PROJECTILE_SPEED: 620,
  /** Enemy spit projectile speed in px/s. */
  ENEMY_PROJECTILE_SPEED: 380,
  /** Invulnerability window after the player takes a hit, in milliseconds. */
  PLAYER_IFRAME_MS: 900,
  /** How far past the arena a projectile may travel before cleanup, in px. */
  OUT_OF_BOUNDS_MARGIN: 64,
  /** Texture keys (loaded by the asset pipeline under these exact keys). */
  TEXTURES: {
    PLAYER_PROJECTILE: 'laser_player',
    ENEMY_PROJECTILE: 'laser_enemy',
    HIT_FLASH: 'laser_hit',
  },
  /** Audio keys for combat sounds. */
  SFX: {
    PLAYER_FIRE: 'sfx_laser',
    ENEMY_FIRE: 'sfx_enemy_laser',
    EXPLODE: 'sfx_explode',
    HURT: 'sfx_hurt',
  },
  /** Max live projectiles per pool — prevents GC churn and runaway spam. */
  POOL_MAX_SIZE: 64,
  /** Projectile physics body scale relative to texture size. */
  BODY_SCALE: 0.55,
} as const;

export type CombatConstants = typeof COMBAT;

/** Clamp a value into a finite range; returns 0 for NaN/Infinity. */
export function clampFinite(value: number, min: number, max: number): number {
  if (!Number.isFinite(value)) return min;
  return Math.min(max, Math.max(min, value));
}

/** True if the point lies outside rect expanded by margin on every side. */
export function isOutOfBounds(
  x: number,
  y: number,
  rect: { left: number; top: number; right: number; bottom: number },
  margin: number = COMBAT.OUT_OF_BOUNDS_MARGIN,
): boolean {
  return (
    x < rect.left - margin ||
    x > rect.right + margin ||
    y < rect.top - margin ||
    y > rect.bottom + margin
  );
}