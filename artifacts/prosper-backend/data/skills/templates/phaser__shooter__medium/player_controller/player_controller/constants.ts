/**
 * Design constants for the player hover tank.
 * All tuning values live here — gameplay code must never hardcode stats.
 */
export const PLAYER = {
  /** Chassis texture key (loaded by the preloader). */
  TEXTURE_KEY: 'player_ship',
  /** Damage overlay texture key. */
  DAMAGED_TEXTURE_KEY: 'player_ship_damaged',
  /** Shield bubble texture key. */
  SHIELD_TEXTURE_KEY: 'player_shield',
  /** Engine flame texture key. */
  THRUSTER_TEXTURE_KEY: 'thruster',

  /** Max hull hit points. */
  MAX_HEALTH: 100,
  /** Health fraction (0..1) at or below which the damaged overlay shows. */
  DAMAGED_HEALTH_THRESHOLD: 0.35,

  /** Acceleration in px/s^2 when a direction key is held. */
  ACCELERATION: 1400,
  /** Linear drag applied per second (fraction of velocity kept). */
  DRAG: 0.90,
  /** Maximum speed in px/s. */
  MAX_SPEED: 340,
  /** Hover wobble amplitude in px. */
  WOBBLE_AMPLITUDE: 2.5,
  /** Hover wobble frequency in Hz. */
  WOBBLE_FREQUENCY: 2.2,

  /** Invulnerability duration after taking a hit, in ms. */
  INVULN_MS: 900,
  /** Blink interval while invulnerable, in ms. */
  INVULN_BLINK_MS: 90,
  /** Knockback impulse applied on hit, in px/s. */
  KNOCKBACK_STRENGTH: 260,
  /** Knockback decays with chassis drag. */

  /** Turret rotation speed in rad/s (0 = instant snap). */
  TURRET_TURN_RATE: 0,
  /** Turret projectile spawn offset from chassis center, in px. */
  TURRET_MUZZLE_OFFSET: 34,
  /** Minimum fire cooldown in ms. */
  FIRE_COOLDOWN_MS: 200,

  /** Depth layers. */
  DEPTH_CHASSIS: 10,
  DEPTH_TURRET: 11,
  DEPTH_SHIELD: 12,
  DEPTH_THRUSTER: 9,
} as const;

export type PlayerConstants = typeof PLAYER;