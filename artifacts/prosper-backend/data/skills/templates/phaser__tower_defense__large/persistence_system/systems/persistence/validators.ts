/**
 * Low-level validation helpers shared by the persistence system.
 * Every read from storage passes through these before use.
 */
import {
  DEFAULT_HIGH_SCORE,
  DEFAULT_SETTINGS,
  FieldRule,
  HighScoreRecord,
  SettingsRecord,
  ValidatedRead,
  HIGH_SCORE_RULES,
  SETTINGS_RULES,
} from './schema';

/** True when v is a finite number (NaN/Infinity rejected). */
export function isFiniteNumber(v: unknown): v is number {
  return typeof v === 'number' && Number.isFinite(v);
}

/** Clamp n into [min, max]. */
export function clampNumber(n: number, min: number, max: number): number {
  if (!isFiniteNumber(n)) return min;
  return Math.min(max, Math.max(min, n));
}

/** True when v is a plain object (not null/array). */
export function isPlainObject(v: unknown): v is Record<string, unknown> {
  return typeof v === 'object' && v !== null && !Array.isArray(v);
}

/** Validate one field against its rule; returns undefined when invalid. */
function validateField(raw: Record<string, unknown>, rule: FieldRule): unknown {
  const value = raw[rule.name];
  if (rule.optional && value === undefined) return undefined;
  switch (rule.type) {
    case 'number': {
      if (!isFiniteNumber(value)) return undefined;
      let n = value;
      if (rule.integer && !Number.isInteger(n)) return undefined;
      if (rule.min !== undefined && n < rule.min) return undefined;
      if (rule.max !== undefined && n > rule.max) return undefined;
      return n;
    }
    case 'boolean':
      return typeof value === 'boolean' ? value : undefined;
    case 'string':
      return typeof value === 'string' ? value : undefined;
  }
}

/**
 * Validate a raw unknown value against a rule set, filling defaults for any
 * missing/invalid field. Returns the validated record plus corruption info.
 */
export function validateRecord<T>(
  raw: unknown,
  rules: FieldRule[],
  defaults: T
): ValidatedRead<T> {
  if (!isPlainObject(raw)) {
    return { value: { ...defaults }, corrupted: true, migrated: false };
  }
  let corrupted = false;
  const out: Record<string, unknown> = {};
  for (const rule of rules) {
    const validated = validateField(raw, rule.name !== undefined ? raw : raw, rule) !== undefined
      ? validateField(raw, rule)
      : undefined;
    if (validated === undefined) {
      // Missing or invalid: fall back to the default for this field.
      const fallback = (defaults as unknown as Record<string, unknown>)[rule.name];
      if (raw[rule.name] !== undefined) corrupted = true;
      out[rule.name] = fallback;
    } else {
      out[rule.name] = validated;
    }
  }
  return { value: out as T, corrupted, migrated: false };
}

/** Validate a raw high score record. */
export function validateHighScore(raw: unknown): ValidatedRead<HighScoreRecord> {
  return validateRecord<HighScoreRecord>(raw, HIGH_SCORE_RULES, DEFAULT_HIGH_SCORE);
}

/** Validate a raw settings record. */
export function validateSettings(raw: unknown): ValidatedRead<SettingsRecord> {
  return validateRecord<SettingsRecord>(raw, SETTINGS_RULES, DEFAULT_SETTINGS);
}

/** Validate a wave number for submission (integer >= 0). */
export function isValidWave(wave: unknown): wave is number {
  return isFiniteNumber(wave) && Number.isInteger(wave) && wave >= 0;
}

/** Validate a volume level, clamping into 0..1. */
export function sanitizeVolume(v: unknown, fallback: number): number {
  if (!isFiniteNumber(v)) return clampNumber(fallback, 0, 1);
  return clampNumber(v, 0, 1);
}