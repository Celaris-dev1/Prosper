/**
 * RewardGenerator — picks exactly 3 distinct card reward options,
 * excluding exhausted ids; falls back to a fallback pool when the
 * main pool is exhausted.
 */
export interface RewardOption {
  cardId: string;
  fromFallback: boolean;
}

export class RewardGeneratorError extends Error {}

export class RewardGenerator {
  /** Deterministic RNG injection point (tests use a seeded rng). */
  private rng: () => number;

  constructor(rng?: () => number) {
    this.rng = rng ?? Math.random;
  }

  /**
   * Generate exactly 3 distinct reward options.
   * - Excludes any cardId present in `exhausted`.
   * - If the main pool has fewer than 3 unexhausted ids, tops up from
   *   the fallback pool (also excluding exhausted ids).
   * - If even fallback cannot supply 3, repeats are allowed from the
   *   combined unexhausted remainder so the player always sees 3 options.
   */
  generate(pool: string[], exhausted: string[], fallbackPool: string[]): RewardOption[] {
    if (!Array.isArray(pool) || pool.length === 0) {
      throw new RewardGeneratorError('reward pool must be non-empty');
    }
    const exhaustedSet = new Set(exhausted);

    const mainAvail = this.distinct(pool.filter((id) => !exhaustedSet.has(id)));
    const fallbackAvail = this.distinct(fallbackPool.filter((id) => !exhaustedSet.has(id)));

    const options: RewardOption[] = [];
    const used = new Set<string>();

    // Fill from main pool first.
    while (options.length < 3 && mainAvail.length > 0) {
      const pick = this.pickFrom(mainAvail);
      if (used.has(pick)) continue; // pickFrom removes, so this is defensive
      used.add(pick);
      options.push({ cardId: pick, fromFallback: false });
      this.removeFirst(mainAvail, pick);
    }
    // Top up from fallback.
    while (options.length < 3 && fallbackAvail.length > 0) {
      const pick = this.pickFrom(fallbackAvail);
      if (used.has(pick)) continue;
      used.add(pick);
      options.push({ cardId: pick, fromFallback: true });
      this.removeFirst(fallbackAvail, pick);
    }
    // Last resort: allow repeats from the combined remainder so we always
    // return exactly 3 options (never fewer, never more).
    if (options.length < 3) {
      const remainder = this.distinct([...pool, ...fallbackPool]).filter((id) => !exhaustedSet.has(id));
      const source = remainder.length > 0 ? remainder : this.distinct([...pool, ...fallbackPool]);
      if (source.length === 0) {
        throw new RewardGeneratorError('no cards available for rewards');
      }
      while (options.length < 3) {
        options.push({ cardId: source[Math.floor(this.rng() * source.length) % source.length], fromFallback: true });
      }
    }

    return options;
  }

  private distinct(ids: string[]): string[] {
    return [...new Set(ids)];
  }

  private pickFrom(avail: string[]): string {
    const idx = Math.floor(this.rng() * avail.length);
    return avail[Math.min(idx, avail.length - 1)];
  }

  private removeFirst(arr: string[], value: string): void {
    const i = arr.indexOf(value);
    if (i >= 0) arr.splice(i, 1);
  }
}