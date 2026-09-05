/**
 * Central constants for the audio system.
 *
 * All volumes are normalised to the range [0, 1]. Any value outside this
 * range is clamped and a warning is logged by the managers.
 */

export const AUDIO_CONSTANTS = {
  /** Minimum valid volume. */
  MIN_VOLUME: 0,
  /** Maximum valid volume. */
  MAX_VOLUME: 1,
  /** Maximum number of SFX plays allowed per second (anti-spam). */
  MAX_SFX_PER_SECOND: 10,
  /** Length of the rate-limit sliding window in milliseconds. */
  SFX_RATE_LIMIT_WINDOW_MS: 1000,
  /** Default background music volume. */
  DEFAULT_MUSIC_VOLUME: 0.5,
  /** Default sound-effect volume. */
  DEFAULT_SFX_VOLUME: 0.8,
} as const;

/** Keys for background music tracks. */
export const MUSIC_KEYS = {
  BACKGROUND: 'music-background',
} as const;

/** Keys for sound effects. */
export const SFX_KEYS = {
  COIN: 'sfx-coin',
  JUMP: 'sfx-jump',
  HURT: 'sfx-hurt',
  GAME_OVER: 'sfx-game-over',
} as const;

export type MusicKey = (typeof MUSIC_KEYS)[keyof typeof MUSIC_KEYS];
export type SfxKey = (typeof SFX_KEYS)[keyof typeof SFX_KEYS];

/** Describes a single audio asset provided by the asset loader. */
export interface AudioAssetDescriptor {
  key: string;
  type: 'music' | 'sfx';
  url: string;
}

/**
 * Minimal contract for the asset loader integration. The audio system only
 * needs to enumerate the audio assets it should validate; it never loads
 * files itself.
 */
export interface AudioAssetProvider {
  getAssets(): AudioAssetDescriptor[];
  getAsset(key: string): AudioAssetDescriptor | undefined;
}

/** Options accepted by the AudioManager constructor. */
export interface AudioManagerOptions {
  musicVolume?: number;
  sfxVolume?: number;
}