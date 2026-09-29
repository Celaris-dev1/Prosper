/**
 * Deterministic pseudo-random number generator (mulberry32).
 * Used by the Monte Carlo combat simulator so runs are reproducible
 * from a single integer seed.
 */

export interface Rng {
  /** Uniform float in [0, 1). */
  next(): number;
  /** Uniform integer in [minInclusive, maxExclusive). */
  int(minInclusive: number, maxExclusive: number): number;
  /** Uniform float in [minInclusive, maxInclusive]. */
  range(minInclusive: number, maxInclusive: number): number;
  /** True with the given probability (0..1). */
  chance(probability: number): boolean;
  /** Pick one element from a non-empty array. */
  pick<T>(items: readonly T[]): T;
  /** Current seed state (for snapshotting). */
  readonly state: number;
}

export function clampFinite(value: number, fallback: number): number {
  return Number.isFinite(value) ? value : fallback;
}

export function createRng(seed: number): Rng {
  let a = (Math.floor(clampFinite(seed, 0)) >>> 0) || 0x9e3779b9;

  const next = (): number => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };

  const int = (minInclusive: number, maxExclusive: number): number => {
    const lo = Math.ceil(clampFinite(minInclusive, 0));
    const hi = Math.floor(clampFinite(maxExclusive, lo + 1));
    if (hi <= lo) return lo;
    return lo + Math.floor(next() * (hi - lo));
  };

  const range = (minInclusive: number, maxInclusive: number): number => {
    const lo = clampFinite(minInclusive, 0);
    const hi = clampFinite(maxInclusive, lo);
    return lo + next() * (hi - lo);
  };

  const chance = (probability: number): boolean => {
    const p = clampFinite(probability, 0);
    return next() < Math.min(1, Math.max(0, p));
  };

  const pick = <T>(items: readonly T[]): T => {
    if (!Array.isArray(items) || items.length === 0) {
      throw new Error('pick() requires a non-empty array');
    }
    return items[int(0, items.length)];
  };

  return {
    next,
    int,
    range,
    chance,
    pick,
    get state(): number {
      return a >>> 0;
    },
  };
}