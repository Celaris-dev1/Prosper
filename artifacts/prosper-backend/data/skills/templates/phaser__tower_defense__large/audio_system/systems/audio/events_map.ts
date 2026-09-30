/**
 * Bastion Pass — Audio System
 * events_map.ts: maps gameplay/menu events to audio bank keys and validates
 * them against the loaded audio bank. Missing sounds fail silently with a
 * one-time warning per key.
 */

export type AudioEvent =
  | 'shot_archer'
  | 'shot_cannon'
  | 'shot_frost'
  | 'hit'
  | 'enemy_death'
  | 'coin_pickup'
  | 'keep_damage'
  | 'wave_start'
  | 'victory'
  | 'defeat'
  | 'ui_click'
  | 'ui_confirm'
  | 'ui_select'
  | 'tower_place'
  | 'tower_upgrade';

/** Audio keys available in the asset bank (asset_pipeline catalog). */
export const AUDIO_BANK_KEYS: readonly string[] = [
  'sfx_click',
  'sfx_confirm',
  'sfx_explode',
  'sfx_gold',
  'sfx_select',
  'sfx_upgrade',
];

/** Event -> bank key mapping. Several events share bank sounds. */
export const EVENT_KEYS: Readonly<Record<AudioEvent, string>> = {
  shot_archer: 'sfx_select',
  shot_cannon: 'sfx_explode',
  shot_frost: 'sfx_click',
  hit: 'sfx_click',
  enemy_death: 'sfx_explode',
  coin_pickup: 'sfx_gold',
  keep_damage: 'sfx_explode',
  wave_start: 'sfx_confirm',
  victory: 'sfx_confirm',
  defeat: 'sfx_explode',
  ui_click: 'sfx_click',
  ui_confirm: 'sfx_confirm',
  ui_select: 'sfx_select',
  tower_place: 'sfx_click',
  tower_upgrade: 'sfx_upgrade',
};

/** Backwards-compatible alias for the event -> key table. */
export const EVENT_TO_KEY: Readonly<Record<AudioEvent, string>> = EVENT_KEYS;

export interface AudioBank {
  /** Returns true when the given audio key exists in the loaded cache. */
  has(key: string): boolean;
}

export interface ValidationOptions {
  /** Collect warnings instead of relying on a console. */
  warn?: (message: string) => void;
}

export interface EventMapReport {
  totalEvents: number;
  validEvents: number;
  missingKeys: string[];
}

/** Set of keys already warned about, so each missing key warns exactly once. */
const warnedKeys = new Set<string>();

function defaultWarn(message: string): void {
  try {
    // eslint-disable-next-line no-console
    console.warn('[audio]', message);
  } catch {
    /* console unavailable — fail silently */
  }
}

export function isAudioEvent(name: string): name is AudioEvent {
  return Object.prototype.hasOwnProperty.call(EVENT_TO_KEY, name);
}

/** Resolve an event to its bank key; returns null for unknown events. */
export function keyForEvent(event: AudioEvent): string {
  return EVENT_TO_KEY[event];
}

/** Alias: the bank-key binding for an event. */
export function bindingFor(event: AudioEvent): string {
  return EVENT_TO_KEY[event];
}

/** Warn once per missing key; returns true when the key is playable. */
export function warnIfMissing(bank: AudioBank, key: string, warn: (message: string) => void = defaultWarn): boolean {
  if (bank.has(key)) return true;
  if (!warnedKeys.has(key)) {
    warnedKeys.add(key);
    warn(`Audio key "${key}" is not in the loaded bank; sound will be skipped.`);
  }
  return false;
}

/** Validate the whole event map against a bank. */
export function validateEventMap(
  bank: AudioBank,
  options: ValidationOptions = {}
): EventMapReport {
  const warn = typeof options.warn === 'function' ? options.warn : defaultWarn;
  const events = Object.keys(EVENT_TO_KEY) as AudioEvent[];
  let valid = 0;
  const missing = new Set<string>();
  for (const event of events) {
    const key = EVENT_TO_KEY[event];
    if (bank.has(key)) {
      valid += 1;
    } else {
      missing.add(key);
      warn(`Event "${event}" maps to missing audio key "${key}".`);
    }
  }
  return {
    totalEvents: events.length,
    validEvents: valid,
    missingKeys: Array.from(missing),
  };
}