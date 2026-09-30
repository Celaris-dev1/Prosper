/**
 * Economy validators: pure, side-effect-free checks and value computations
 * used by the gold ledger and transaction layer. All monetary values are
 * sanitized to safe non-negative integers before any mutation happens.
 */
import { ECONOMY } from 'shared_constants/systems/constants/economy';
import { ENEMIES } from 'shared_constants/systems/constants/enemies';

type AnyRecord = Record<string, any>;

/** Defensive views over the shared constant tables (shape may vary by build). */
const eco: AnyRecord = (ECONOMY as AnyRecord) ?? {};
const enemyTable: AnyRecord = (ENEMIES as AnyRecord) ?? {};

/** Fallbacks used only if a constant is missing from shared_constants. */
export const DEFAULT_BOUNTY = 5;
export const DEFAULT_SELL_REFUND_RATIO = 0.7;
export const DEFAULT_BOSS_BONUS = 25;

/** True when the value is a real, finite number. */
export function isFiniteNumber(value: unknown): value is number {
  return typeof value === 'number' && Number.isFinite(value);
}

/**
 * Coerce an arbitrary input into a safe gold amount:
 * non-numeric / NaN / negative values fall back (default 0), fractions round.
 */
export function sanitizeAmount(amount: unknown, fallback: number = 0): number {
  if (!isFiniteNumber(amount)) return Math.max(0, Math.round(fallback));
  return Math.max(0, Math.round(amount));
}

export interface AffordabilityResult {
  canAfford: boolean;
  shortfall: number;
}

/** Insufficient-funds validation: can `gold` cover `cost`? */
export function checkAffordability(gold: number, cost: number): AffordabilityResult {
  const g = sanitizeAmount(gold);
  const c = sanitizeAmount(cost);
  const shortfall = Math.max(0, c - g);
  return { canAfford: shortfall === 0, shortfall };
}

/** Convenience boolean wrapper around checkAffordability. */
export function canAfford(gold: number, cost: number): boolean {
  return checkAffordability(gold, cost).canAfford;
}

/** Base bounty for an enemy type, from enemy constants with a safe fallback. */
export function bountyFor(enemyType: string): number {
  const def = enemyTable[enemyType];
  const raw = def && (def.bounty ?? def.gold ?? def.reward);
  if (isFiniteNumber(raw) && raw > 0) return Math.round(raw);
  const fallback = eco.DEFAULT_BOUNTY ?? eco.defaultBounty ?? DEFAULT_BOUNTY;
  return sanitizeAmount(fallback, DEFAULT_BOUNTY);
}

/** Is this enemy type flagged as a boss (by flag or by naming convention)? */
export function isBossType(enemyType: string): boolean {
  const def = enemyTable[enemyType];
  if (def && def.isBoss === true) return true;
  if (def && typeof def.kind === 'string' && def.kind.toLowerCase() === 'boss') return true;
  return typeof enemyType === 'string' && enemyType.toLowerCase().includes('boss');
}

/**
 * Total payout for one kill: base bounty plus a flat boss bonus when the
 * slain enemy was a boss. Used for simultaneous multi-kill frames by
 * summing per-kill payouts before a single ledger mutation.
 */
export function killPayoutFor(enemyType: string, wasBoss?: boolean): number {
  const base = bountyFor(enemyType);
  const boss = wasBoss === undefined ? isBossType(enemyType) : wasBoss;
  if (!boss) return base;
  const bonusRaw = eco.BOSS_BOUNTY_BONUS ?? eco.bossBonus ?? eco.BOSS_BONUS ?? DEFAULT_BOSS_BONUS;
  const bonus = isFiniteNumber(bonusRaw) ? Math.max(0, Math.round(bonusRaw)) : DEFAULT_BOSS_BONUS;
  return base + bonus;
}

/** Sell refund: a ratio of total gold invested in a tower. */
export function sellRefundFor(totalInvested: number): number {
  const invested = sanitizeAmount(totalInvested);
  const ratioRaw = eco.SELL_REFUND_RATIO ?? eco.sellRefundRatio ?? DEFAULT_SELL_REFUND_RATIO;
  const ratio = isFiniteNumber(ratioRaw) && ratioRaw > 0 && ratioRaw <= 1 ? ratioRaw : DEFAULT_SELL_REFUND_RATIO;
  return Math.max(0, Math.round(invested * ratio));
}

/** Validate a wave-context sell request: selling during a wave is allowed. */
export function canSellDuringWave(waveActive: boolean): boolean {
  // Economy rules permit selling at any time, including mid-wave.
  return true;
}