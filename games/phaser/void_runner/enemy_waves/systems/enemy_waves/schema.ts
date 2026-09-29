/**
 * Validation for wave configurations and wave tables.
 */
import { ENEMY_TYPES } from './constants.js';

export interface WaveEntry {
  type: string;
  count: number;
}

export interface WaveConfig {
  wave: number;
  entries: WaveEntry[];
  spawnIntervalMs?: number;
}

export interface ValidationResult {
  valid: boolean;
  errors: string[];
}

export function validateWaveConfig(config: unknown): ValidationResult {
  const errors: string[] = [];
  if (config === null || typeof config !== 'object' || Array.isArray(config)) {
    return { valid: false, errors: ['config must be a plain object'] };
  }
  const cfg = config as Record<string, unknown>;
  const wave = cfg.wave;
  if (typeof wave !== 'number' || !Number.isFinite(wave) || wave < 1 || !Number.isInteger(wave)) {
    errors.push('wave must be a positive integer');
  }
  const entries = cfg.entries;
  if (!Array.isArray(entries) || entries.length === 0) {
    errors.push('entries must be a non-empty array');
  } else {
    for (const entry of entries) {
      if (entry === null || typeof entry !== 'object') {
        errors.push('each entry must be an object');
        continue;
      }
      const e = entry as Record<string, unknown>;
      if (typeof e.type !== 'string' || !(ENEMY_TYPES as readonly string[]).includes(e.type)) {
        errors.push(`unknown enemy type: ${String(e.type)}`);
      }
      if (typeof e.count !== 'number' || !Number.isFinite(e.count) || e.count < 1 || !Number.isInteger(e.count)) {
        errors.push('entry count must be an integer >= 1');
      }
    }
  }
  if (cfg.spawnIntervalMs !== undefined) {
    if (typeof cfg.spawnIntervalMs !== 'number' || !Number.isFinite(cfg.spawnIntervalMs) || cfg.spawnIntervalMs <= 0) {
      errors.push('spawnIntervalMs must be a positive number');
    }
  }
  return { valid: errors.length === 0, errors };
}

export function validateWaveTable(table: unknown): ValidationResult {
  if (!Array.isArray(table) || table.length === 0) {
    return { valid: false, errors: ['wave table must be a non-empty array'] };
  }
  const errors: string[] = [];
  const seenWaves = new Set<number>();
  table.forEach((item, idx) => {
    const result = validateWaveConfig(item);
    if (!result.valid) {
      for (const err of result.errors) {
        errors.push(`wave at index ${idx}: ${err}`);
      }
    } else {
      const wave = (item as WaveConfig).wave;
      if (seenWaves.has(wave)) {
        errors.push(`duplicate wave number: ${wave}`);
      }
      seenWaves.add(wave);
    }
  });
  return { valid: errors.length === 0, errors };
}