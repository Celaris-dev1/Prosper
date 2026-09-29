/**
 * All drop rates and durations for the Powerup System live here.
 * Values are fractions (0..1) for rates and milliseconds for durations.
 */

export const POWERUP_TYPES = ['shield', 'double_shot', 'star'] as const;
export type PowerupType = (typeof POWERUP_TYPES)[number];

export interface DropRateEntry {
  type: PowerupType;
  rate: number;
}

/**
 * Probability that a wrecked enemy drops each powerup type.
 * Rates are independent roll thresholds checked in order; the remainder
 * means "no drop". All values must stay within [0, 1].
 */
export const DROP_RATES: Readonly<Record<PowerupType, number>> = {
  shield: 0.08,
  double_shot: 0.06,
  star: 0.10,
};

/** Overall chance any drop occurs at all (gate roll before type roll). */
export const DROP_GATE_RATE = 0.35;

/** How long each upgrade stays active on the player, in milliseconds. */
export const DURATIONS: Readonly<Record<PowerupType, number>> = {
  shield: 10000,
  double_shot: 12000,
  star: 0, // star is an instant score pickup, no duration
};

/** Visual/physics constants for falling drops. */
export const DROP_FALL_SPEED = 90;
export const DROP_FALL_SPEED_VARIANCE = 40;
export const DROP_SPIN_SPEED = 90;
export const DROP_PICKUP_RADIUS = 40;
export const DROP_LIFETIME_MS = 12000;

/** Texture keys — must match the keys the preloader registers. */
export const DROP_TEXTURES: Readonly<Record<PowerupType, string>> = {
  shield: 'powerup_shield',
  double_shot: 'powerup_bolt',
  star: 'powerup_star',
};

/** Sound key played on pickup. */
export const SFX_PICKUP = 'sfx_powerup';

export function isPowerupType(value: unknown): value is PowerupType {
  return typeof value === 'string' && (POWERUP_TYPES as readonly string[]).includes(value);
}