/**
 * Schema definitions for all persisted data in Bastion Pass.
 * Only cosmetic/score data is persisted (anti-cheat): high score (furthest
 * wave reached) and audio settings. No gameplay-critical data is stored.
 */

export const STORAGE_VERSION = 2;

export const STORAGE_KEYS = {
  HIGH_SCORE: 'bastion-pass.highscore',
  SETTINGS: 'bastion-pass.settings',
} as const;

/** Shape of the persisted high score record. */
export interface HighScoreRecord {
  /** Schema version of this record. */
  version: number;
  /** Furthest wave reached (0 = never completed a wave). */
  bestWave: number;
  /** Total runs started (cosmetic stat). */
  runsPlayed: number;
  /** Last time this record was written (epoch ms). */
  updatedAt: number;
}

/** Shape of the persisted settings record. */
export interface SettingsRecord {
  version: number;
  /** Master mute preference. */
  muted: boolean;
  /** Master volume 0..1. */
  masterVolume: number;
  /** SFX volume 0..1. */
  sfxVolume: number;
  /** Music volume 0..1. */
  musicVolume: number;
  updatedAt: number;
}

export const DEFAULT_HIGH_SCORE: HighScoreRecord = {
  version: STORAGE_VERSION,
  bestWave: 0,
  runsPlayed: 0,
  updatedAt: 0,
};

export const DEFAULT_SETTINGS: SettingsRecord = {
  version: STORAGE_VERSION,
  muted: false,
  masterVolume: 0.8,
  sfxVolume: 0.8,
  musicVolume: 0.6,
  updatedAt: 0,
};

/** Result of a schema-validated read. */
export interface ValidatedRead<T> {
  /** The validated record (defaults when input was corrupt). */
  value: T;
  /** True when the raw stored data failed validation and defaults were used. */
  corrupted: boolean;
  /** True when the raw data was an older format and got migrated. */
  migrated: boolean;
}

/** Field-level validation descriptor. */
export interface FieldRule {
  name: string;
  type: 'number' | 'boolean' | 'string';
  min?: number;
  max?: number;
  integer?: boolean;
  optional?: boolean;
}

export const HIGH_SCORE_RULES: FieldRule[] = [
  { name: 'version', type: 'number', min: 1, integer: true },
  { name: 'bestWave', type: 'number', min: 0, max: 100000, integer: true },
  { name: 'runsPlayed', type: 'number', min: 0, max: 1000000, integer: true },
  { name: 'updatedAt', type: 'number', min: 0, integer: true },
];

export const SETTINGS_RULES: FieldRule[] = [
  { name: 'version', type: 'number', min: 1, integer: true },
  { name: 'muted', type: 'boolean' },
  { name: 'masterVolume', type: 'number', min: 0, max: 1 },
  { name: 'sfxVolume', type: 'number', min: 0, max: 1 },
  { name: 'musicVolume', type: 'number', min: 0, max: 1 },
  { name: 'updatedAt', type: 'number', min: 0, integer: true },
];