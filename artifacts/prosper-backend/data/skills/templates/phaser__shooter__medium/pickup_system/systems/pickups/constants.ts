/**
 * Pickup & Drop System — constants.
 * Tunable values for health pickups: drop rates, magnet behavior,
 * despawn timers, and the active-pickup cap.
 */

export const PICKUP = {
  /** Texture key for the health pickup sprite (loaded by the asset pipeline). */
  TEXTURE: 'powerup_shield',

  /** SFX key played on collection. */
  COLLECT_SFX: 'sfx_powerup',

  /** Health restored per pickup. */
  HEAL_AMOUNT: 1,

  /** Radius (px) within which pickups magnet toward the player. */
  MAGNET_RADIUS: 140,

  /** Speed (px/s) at which a magnetized pickup homes in on the player. */
  MAGNET_SPEED: 320,

  /** Grace distance (px) below which a magnetized pickup is collected. */
  COLLECT_RADIUS: 30,

  /** Lifetime (ms) before an uncollected pickup despawns. */
  DESPAWN_MS: 12000,

  /** Blink warning starts this many ms before despawn. */
  BLINK_MS: 3000,

  /** Hard cap on simultaneously active pickups. */
  MAX_ACTIVE: 12,

  /** Small random scatter velocity applied on spawn (px/s). */
  SCATTER_SPEED: 60,

  /** Pickup physics body scale relative to sprite size. */
  BODY_SCALE: 0.7,

  /** Depth layer for pickup sprites. */
  DEPTH: 4,

  /** If true, pickups are collectible even at full health (consumed, no-op heal). */
  COLLECT_AT_FULL_HEALTH: true,
} as const;

/** Drop-table entry: chance [0..1] and what it drops. */
export interface DropEntry {
  /** Enemy type key this row applies to (e.g. 'runner', 'beetle', 'spitter'). */
  enemyType: string;
  /** Probability of dropping a health pickup on death. */
  chance: number;
}

export const DEFAULT_DROP_TABLE: readonly DropEntry[] = [
  { enemyType: 'runner', chance: 0.12 },
  { enemyType: 'beetle', chance: 0.18 },
  { enemyType: 'spitter', chance: 0.15 },
  { enemyType: 'ufo', chance: 0.5 },
] as const;

/** Fallback chance for enemy types not present in the drop table. */
export const FALLBACK_DROP_CHANCE = 0.1;