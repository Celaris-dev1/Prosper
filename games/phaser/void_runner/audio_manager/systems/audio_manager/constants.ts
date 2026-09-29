// Audio Manager constants: single source of truth for asset keys, paths and
// volume levels. Nothing in this unit hardcodes a volume or an asset path.

export const AUDIO_ASSETS: Readonly<Record<string, string>> = {
  sfx_laser: 'asset_manifest/assets/downloaded/sfx_laser/sfx_laser1.ogg',
  sfx_enemy_laser: 'asset_manifest/assets/downloaded/sfx_enemy_laser/sfx_laser2.ogg',
  sfx_explode: 'asset_manifest/assets/downloaded/sfx_explode/sfx_zap.ogg',
  sfx_powerup: 'asset_manifest/assets/downloaded/sfx_powerup/sfx_shieldUp.ogg',
  sfx_hurt: 'asset_manifest/assets/downloaded/sfx_hurt/sfx_shieldDown.ogg',
  sfx_lose: 'asset_manifest/assets/downloaded/sfx_lose/sfx_lose.ogg',
  sfx_select: 'asset_manifest/assets/downloaded/sfx_select/sfx_twoTone.ogg',
};

/** Default volume per key; anything unlisted falls back to DEFAULT_SFX_VOLUME. */
export const SFX_VOLUMES: Readonly<Record<string, number>> = {
  sfx_laser: 0.18,
  sfx_enemy_laser: 0.10,
  sfx_explode: 0.30,
  sfx_powerup: 0.40,
  sfx_hurt: 0.45,
  sfx_lose: 0.50,
  sfx_select: 0.35,
};

export const DEFAULT_SFX_VOLUME = 0.35;
export const MASTER_VOLUME = 0.9;
export const MUSIC_VOLUME = 0.25;

/** Minimum ms between two plays of the SAME key (rapid-fire overlap guard). */
export const SFX_MIN_INTERVAL_MS: Readonly<Record<string, number>> = {
  sfx_laser: 60,
  sfx_enemy_laser: 90,
  sfx_explode: 40,
  sfx_hurt: 120,
};

export const DEFAULT_SFX_MIN_INTERVAL_MS = 0;

/** Max simultaneous instances of one key before the oldest is stopped. */
export const MAX_CONCURRENT_SAME_KEY = 4;

export const MUTE_STORAGE_KEY = 'void_runner_muted';

/** Keys that may be passed to play(); guards against arbitrary input. */
export const SFX_KEYS: readonly string[] = Object.keys(AUDIO_ASSETS);

export function isKnownSfxKey(key: string): boolean {
  return Object.prototype.hasOwnProperty.call(AUDIO_ASSETS, key);
}

export function volumeFor(key: string): number {
  const v = SFX_VOLUMES[key];
  return typeof v === 'number' && Number.isFinite(v) ? clampVolume(v) : DEFAULT_SFX_VOLUME;
}

export function minIntervalFor(key: string): number {
  const v = SFX_MIN_INTERVAL_MS[key];
  return typeof v === 'number' && Number.isFinite(v) && v >= 0 ? v : DEFAULT_SFX_MIN_INTERVAL_MS;
}

export function clampVolume(v: number): number {
  if (!Number.isFinite(v)) return 0;
  return Math.min(1, Math.max(0, v));
}