/**
 * Drop-rate table handling for the pickup system.
 * Validates that per-enemy drop rates sum to <= 1 and rolls drops on kill.
 */
import { DEFAULT_DROP_TABLE, FALLBACK_DROP_CHANCE, DropEntry } from './constants';

export class DropTable {
  private table: Map<string, number> = new Map();

  constructor(entries: readonly DropEntry[] = DEFAULT_DROP_TABLE) {
    this.load(entries);
  }

  /** Load (replace) the table. Throws if any rate is invalid or the total exceeds 1. */
  load(entries: readonly DropEntry[]): this {
    const map = new Map<string, number>();
    let total = 0;
    for (const entry of entries) {
      const chance = Number(entry?.chance);
      if (!Number.isFinite(chance) || chance < 0 || chance > 1) {
        throw new Error(
          `DropTable: invalid drop chance ${chance} for enemy type '${entry?.enemyType}' (must be within [0,1]).`
        );
      }
      if (map.has(entry.enemyType)) {
        throw new Error(`DropTable: duplicate enemy type '${entry.enemyType}'.`);
      }
      map.set(entry.enemyType, chance);
      total += chance;
    }
    if (total > 1 + 1e-9) {
      throw new Error(`DropTable: drop rates sum to ${total}, which exceeds 1.`);
    }
    this.table = map;
    return this;
  }

  /** Get the configured drop chance for an enemy type (fallback if unknown). */
  chanceFor(enemyType: string): number {
    const c = this.table.get(enemyType);
    return c === undefined ? FALLBACK_DROP_CHANCE : c;
  }

  /**
   * Roll whether a health pickup drops for a killed enemy.
   * Uses an injected RNG (default Math.random) so tests can be deterministic.
   */
  roll(enemyType: string, rng: () => number = Math.random): boolean {
    const chance = this.chanceFor(enemyType);
    const r = rng();
    if (!Number.isFinite(r) || r < 0 || r >= 1) return false;
    return r < chance;
  }

  /** Sum of all configured rates (for validation/UI). */
  totalRate(): number {
    let t = 0;
    for (const c of this.table.values()) t += c;
    return t;
  }
}

/** Convenience: validate a candidate table without keeping it. */
export function validateDropTable(entries: readonly DropEntry[]): boolean {
  try {
    // eslint-disable-next-line no-new
    new DropTable(entries);
    return true;
  } catch {
    return false;
  }
}