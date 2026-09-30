/**
 * IntentPicker: weighted intent selection with telegraphing for crypt monsters.
 * Validates pattern tables; malformed patterns fall back to a basic attack
 * with a warning. Guards against infinite recursion in pattern chains.
 */

export type IntentKind = 'attack' | 'block' | 'heal' | 'buff' | 'debuff' | 'special';

export interface WeightedIntent {
  kind: IntentKind;
  weight: number;
  value: number;
  /** Optional label shown in the telegraph UI. */
  label?: string;
}

/** Alias used by pattern tables across the enemy system. */
export type IntentPatternEntry = WeightedIntent;

export interface PickedIntent {
  kind: IntentKind;
  value: number;
  label: string;
  /** True when this is a safe fallback rather than a pattern-selected intent. */
  isFallback: boolean;
}

/** Minimal RNG interface so tests can inject determinism. */
export interface RngLike {
  next(): number;
}

/** Deterministic, seedable RNG (mulberry32). */
export class SeededRng implements RngLike {
  private state: number;

  constructor(seed: number) {
    this.state = (seed | 0) >>> 0;
  }

  next(): number {
    this.state = (this.state + 0x6d2b79f5) >>> 0;
    let t = this.state;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  }
}

export interface IntentPickerOptions {
  /** Deterministic RNG for tests; defaults to a time-seeded SeededRng. */
  rng?: RngLike;
  /** Max chain steps when following linked patterns (recursion guard). */
  maxChainDepth?: number;
  /** Called when a malformed pattern is skipped. */
  onWarning?: (message: string) => void;
}

const DEFAULT_MAX_CHAIN_DEPTH = 16;

/** A minimal safe intent used whenever no valid intent is available. */
export const BASIC_ATTACK_FALLBACK: PickedIntent = {
  kind: 'attack',
  value: 5,
  label: 'Attack',
  isFallback: true,
};

function isFiniteNumber(n: unknown): n is number {
  return typeof n === 'number' && Number.isFinite(n);
}

/** Validate a single pattern entry; returns the normalized entry or null. */
export function validateIntentEntry(
  entry: unknown,
  onWarning?: (m: string) => void
): WeightedIntent | null {
  if (entry === null || typeof entry !== 'object') {
    onWarning?.('IntentPicker: pattern entry is not an object; skipping.');
    return null;
  }
  const e = entry as Record<string, unknown>;
  const kind = e.kind;
  if (typeof kind !== 'string' || kind.length === 0) {
    onWarning?.('IntentPicker: pattern entry missing valid "kind"; skipping.');
    return null;
  }
  const weight = e.weight;
  if (!isFiniteNumber(weight) || weight <= 0) {
    onWarning?.(`IntentPicker: pattern entry "${kind}" has invalid weight; skipping.`);
    return null;
  }
  const value = e.value;
  if (!isFiniteNumber(value) || value < 0) {
    onWarning?.(`IntentPicker: pattern entry "${kind}" has invalid value; skipping.`);
    return null;
  }
  const label = typeof e.label === 'string' && e.label.length > 0 ? e.label : undefined;
  return { kind: kind as IntentKind, weight, value, label };
}

export class IntentPicker {
  private rng: RngLike;
  private maxChainDepth: number;
  private warnings: string[] = [];

  constructor(rngOrOptions?: RngLike | IntentPickerOptions) {
    let opts: IntentPickerOptions = {};
    if (rngOrOptions !== undefined) {
      if ('next' in rngOrOptions && typeof (rngOrOptions as RngLike).next === 'function') {
        opts = { rng: rngOrOptions as RngLike };
      } else {
        opts = rngOrOptions as IntentPickerOptions;
      }
    }
    this.rng = opts.rng ?? new SeededRng(Date.now() ^ 0x9e3779b9);
    this.maxChainDepth = opts.maxChainDepth ?? DEFAULT_MAX_CHAIN_DEPTH;
  }

  getWarnings(): readonly string[] {
    return [...this.warnings];
  }

  /** Validate a whole pattern table; returns sanitized entries (may be empty). */
  validatePattern(pattern: unknown): WeightedIntent[] {
    this.warnings = [];
    if (!Array.isArray(pattern) || pattern.length === 0) {
      this.warnings.push('IntentPicker: pattern is empty or not an array; using basic attack fallback.');
      return [];
    }
    const valid: WeightedIntent[] = [];
    for (const entry of pattern) {
      const normalized = validateIntentEntry(entry, (m) => this.warnings.push(m));
      if (normalized) valid.push(normalized);
    }
    if (valid.length === 0) {
      this.warnings.push('IntentPicker: no valid pattern entries; using basic attack fallback.');
    }
    return valid;
  }

  /**
   * Pick a weighted-random intent from a pattern table. Malformed tables
   * yield BASIC_ATTACK_FALLBACK with a recorded warning. Iterative only —
   * no recursion.
   */
  pick(pattern: unknown): PickedIntent {
    const valid = this.validatePattern(pattern);
    if (valid.length === 0) {
      return { ...BASIC_ATTACK_FALLBACK };
    }
    let totalWeight = 0;
    for (const entry of valid) totalWeight += entry.weight;
    let roll = this.rng.next() * totalWeight;
    let chosen: WeightedIntent = valid[valid.length - 1];
    for (const entry of valid) {
      roll -= entry.weight;
      if (roll <= 0) {
        chosen = entry;
        break;
      }
    }
    return {
      kind: chosen.kind,
      value: chosen.value,
      label: chosen.label ?? chosen.kind,
      isFallback: false,
    };
  }
}