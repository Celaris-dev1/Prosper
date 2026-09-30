import { ECONOMY, clampGold, type EconomyValues } from 'shared_constants/systems/constants/economy';

export interface GoldMutation {
  amount: number;
  reason: string;
  source: string;
}

export interface GoldMutationResult {
  accepted: boolean;
  gold: number;
  requested: number;
  clamped: boolean;
  reason: string;
}

/**
 * Single mutation point for gold. No other system may change gold directly;
 * every credit/debit flows through `credit`/`debit` so clamping and the
 * negative-balance bug log cannot be bypassed.
 */
export class GoldLedger {
  private gold: number;
  private readonly log: GoldMutationResult[] = [];
  private readonly onBug: (message: string, mutation: GoldMutationResult) => void;

  constructor(
    startingGold: number = ECONOMY.startingGold,
    onBug?: (message: string, mutation: GoldMutationResult) => void
  ) {
    if (!Number.isFinite(startingGold) || startingGold < 0) {
      startingGold = ECONOMY.startingGold;
    }
    this.gold = Math.floor(clampGold(startingGold));
    this.onBug = onBug ?? ((msg) => console.warn(`[Economy BUG] ${msg}`));
  }

  get balance(): number {
    return this.gold;
  }

  get maxGold(): number {
    return ECONOMY.maxGold;
  }

  get values(): EconomyValues {
    return ECONOMY;
  }

  recentHistory(limit: number = 20): GoldMutationResult[] {
    return this.log.slice(-limit);
  }

  canAfford(cost: number): boolean {
    return Number.isFinite(cost) && cost >= 0 && this.gold >= Math.floor(cost);
  }

  /** Add gold (kill payouts, wave bonuses, interest). Always succeeds. */
  credit(amount: number, reason: string, source: string = 'system'): GoldMutationResult {
    const requested = Math.floor(Number.isFinite(amount) ? amount : 0);
    const before = this.gold;
    const raw = before + requested;
    const clampedGold = clampGold(raw);
    const clamped = clampedGold !== raw;
    this.gold = clampedGold;
    const result: GoldMutationResult = {
      accepted: requested !== 0 || clamped,
      gold: this.gold,
      requested,
      clamped,
      reason
    };
    this.log.push({ ...result, reason: `${reason} (from ${source})` } as GoldMutationResult);
    if (raw < 0) {
      // Negative gold is a bug indicator: clamp and report.
      this.onBug(
        `Gold went negative (${raw}) during "${reason}" from ${source}; clamped to ${this.gold}.`,
        result
      );
    }
    return result;
  }

  /**
   * Remove gold. Returns null (and changes nothing) when funds are
   * insufficient — callers must treat null as "transaction rejected".
   */
  debit(amount: number, reason: string, source: string = 'system'): GoldMutationResult | null {
    const requested = Math.floor(Number.isFinite(amount) ? amount : 0);
    if (requested < 0) {
      this.onBug(`Negative debit requested (${requested}) in "${reason}" from ${source}.`, {
        accepted: false,
        gold: this.gold,
        requested,
        clamped: false,
        reason
      });
      return null;
    }
    if (!this.canAfford(requested)) {
      return null;
    }
    const before = this.gold;
    this.gold = clampGold(before - requested);
    const result: GoldMutationResult = {
      accepted: true,
      gold: this.gold,
      requested,
      clamped: this.gold !== before - requested,
      reason
    };
    this.log.push({ ...result, reason: `${reason} (from ${source})` } as GoldMutationResult);
    return result;
  }

  /** Direct set used only by save-load; still clamps and logs. */
  setBalance(value: number, reason: string = 'load'): void {
    const v = Math.floor(Number.isFinite(value) ? value : 0);
    this.gold = clampGold(v);
    if (v < 0) {
      this.onBug(`setBalance received negative value (${v}); clamped to ${this.gold}.`, {
        accepted: true,
        gold: this.gold,
        requested: v,
        clamped: true,
        reason
      });
    }
  }

  reset(startingGold: number = ECONOMY.startingGold): void {
    this.log.length = 0;
    this.setBalance(startingGold, 'reset');
  }
}