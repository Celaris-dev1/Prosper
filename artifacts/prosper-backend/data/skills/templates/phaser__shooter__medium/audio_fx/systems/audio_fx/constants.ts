/**
 * Audio & Effects System — shared constants.
 * Texture/audio keys match the authoritative asset catalog exactly.
 */

export const FX_TEXTURES = {
  EXPLOSION: 'explosion',
  LASER_HIT: 'laser_hit',
  STAR_PARTICLE: 'star_particle',
} as const;

export const FX_AUDIO_KEYS = {
  LASER: 'sfx_laser',
  ENEMY_LASER: 'sfx_enemy_laser',
  EXPLODE: 'sfx_explode',
  POWERUP: 'sfx_powerup',
  HURT: 'sfx_hurt',
  LOSE: 'sfx_lose',
  SELECT: 'sfx_select',
} as const;

/** Combat / pickup / wave / player-state events the bus listens for. */
export const FX_EVENTS = {
  PLAYER_FIRE: 'combat:player-fire',
  ENEMY_FIRE: 'combat:enemy-fire',
  ENEMY_DESTROYED: 'combat:enemy-destroyed',
  PLAYER_HIT: 'combat:player-hit',
  PLAYER_DIED: 'combat:player-died',
  PICKUP_COLLECTED: 'pickup:collected',
  WAVE_STARTED: 'wave:started',
  WAVE_CLEARED: 'wave:cleared',
  GAME_OVER: 'game:over',
  GAME_PAUSED: 'game:paused',
  GAME_RESUMED: 'game:resumed',
} as const;

/** Minimum ms between plays of the same audio key (rate limiting). */
export const AUDIO_RATE_LIMIT_MS: Readonly<Record<string, number>> = {
  [FX_AUDIO_KEYS.LASER]: 60,
  [FX_AUDIO_KEYS.ENEMY_LASER]: 90,
  [FX_AUDIO_KEYS.EXPLODE]: 70,
  [FX_AUDIO_KEYS.POWERUP]: 120,
  [FX_AUDIO_KEYS.HURT]: 200,
  [FX_AUDIO_KEYS.LOSE]: 1000,
  [FX_AUDIO_KEYS.SELECT]: 150,
};

export const FX_DEFAULTS = {
  /** Hard cap on live particles regardless of how many explosions stack. */
  MAX_PARTICLES: 420,
  /** Particles emitted by a normal death explosion. */
  EXPLOSION_PARTICLES: 18,
  /** Particles emitted by a big (boss/heavy) explosion. */
  BIG_EXPLOSION_PARTICLES: 34,
  /** Muzzle flash lifetime ms. */
  MUZZLE_LIFETIME_MS: 90,
  /** Default screen shake duration ms. */
  SHAKE_DURATION_MS: 120,
  /** Default screen shake intensity. */
  SHAKE_INTENSITY: 0.006,
  /** Explosion shake intensity. */
  EXPLOSION_SHAKE_INTENSITY: 0.01,
  /** Default volume for one-shot sfx. */
  SFX_VOLUME: 0.7,
} as const;

export function clampFinite(value: number, min: number, max: number): number {
  if (!Number.isFinite(value)) return min;
  return Math.min(max, Math.max(min, value));
}