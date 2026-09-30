/**
 * Version migration for old save formats.
 * v1 (legacy): flat records without a version field:
 *   highscore: { bestWave, runsPlayed }  (or a bare number = bestWave)
 *   settings:  { muted, volume }         (single volume knob)
 * v2 (current): versioned records matching schema.ts.
 */
import {
  DEFAULT_HIGH_SCORE,
  DEFAULT_SETTINGS,
  HighScoreRecord,
  SettingsRecord,
  STORAGE_VERSION,
} from './schema';
import { isFiniteNumber, isPlainObject, clampNumber } from './validators';

export interface MigrationResult<T> {
  value: T;
  migrated: boolean;
  fromVersion: number | null;
}

/** Migrate a raw high score payload to the current schema. */
export function migrateHighScore(raw: unknown): MigrationResult<HighScoreRecord> {
  // Legacy format A: a bare number stored directly.
  if (isFiniteNumber(raw)) {
    return {
      value: {
        ...DEFAULT_HIGH_SCORE,
        bestWave: Math.max(0, Math.floor(raw)),
        updatedAt: Date.now(),
      },
      migrated: true,
      fromVersion: 1,
    };
  }
  if (!isPlainObject(raw)) {
    return { value: { ...DEFAULT_HIGH_SCORE }, migrated: false, fromVersion: null };
  }
  const version = isFiniteNumber(raw.version) ? raw.version : 1;
  if (version === STORAGE_VERSION) {
    return { value: raw as unknown as HighScoreRecord, migrated: false, fromVersion: version };
  }
  // v1 -> v2: carry over known fields, default the rest.
  const migrated: HighScoreRecord = {
    version: STORAGE_VERSION,
    bestWave: isFiniteNumber(raw.bestWave)
      ? Math.max(0, Math.floor(raw.bestWave))
      : isFiniteNumber(raw.wave) ? Math.max(0, Math.floor(raw.wave)) : 0,
    runsPlayed: isFiniteNumber(raw.runsPlayed) ? Math.max(0, Math.floor(raw.runsPlayed)) : 0,
    updatedAt: isFiniteNumber(raw.updatedAt) ? raw.updatedAt : Date.now(),
  };
  return { value: migrated, migrated: true, fromVersion: version };
}

/** Migrate a raw settings payload to the current schema. */
export function migrateSettings(raw: unknown): MigrationResult<SettingsRecord> {
  if (!isPlainObject(raw)) {
    return { value: { ...DEFAULT_SETTINGS }, migrated: false, fromVersion: null };
  }
  const version = isFiniteNumber(raw.version) ? raw.version : 1;
  if (version === STORAGE_VERSION) {
    return { value: raw as unknown as SettingsRecord, migrated: false, fromVersion: version };
  }
  // v1 -> v2: single "volume" knob fans out to all three channels.
  const legacyVolume = isFiniteNumber(raw.volume)
    ? clampNumber(raw.volume, 0, 1)
    : DEFAULT_SETTINGS.masterVolume;
  const migrated: SettingsRecord = {
    version: STORAGE_VERSION,
    muted: typeof raw.muted === 'boolean' ? raw.muted : false,
    masterVolume: isFiniteNumber(raw.masterVolume) ? clampNumber(raw.masterVolume, 0, 1) : legacyVolume,
    sfxVolume: isFiniteNumber(raw.sfxVolume) ? clampNumber(raw.sfxVolume, 0, 1) : legacyVolume,
    musicVolume: isFiniteNumber(raw.musicVolume) ? clampNumber(raw.musicVolume, 0, 1) : legacyVolume,
    updatedAt: isFiniteNumber(raw.updatedAt) ? raw.updatedAt : Date.now(),
  };
  return { value: migrated, migrated: true, fromVersion: version };
}

/** True when a raw payload looks like a legacy (pre-versioned) format. */
export function isLegacyFormat(raw: unknown): boolean {
  if (isFiniteNumber(raw)) return true;
  if (!isPlainObject(raw)) return false;
  return !isFiniteNumber(raw.version) || raw.version < STORAGE_VERSION;
}