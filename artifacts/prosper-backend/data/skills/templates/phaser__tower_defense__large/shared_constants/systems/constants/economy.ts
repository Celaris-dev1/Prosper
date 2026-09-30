/**
 * Shared Constants & Balance Data — Economy values.
 * Single source of truth for starting gold, lives, and reward tuning.
 */

export interface EconomyValues {
  /** Gold the player starts the run with. */
  startingGold: number;
  /** Maximum gold the player can hold. */
  maxGold: number;
  /** Lives the keep starts with. */
  startingLives: number;
  /** Maximum lives. */
  maxLives: number;
  /** Gold awarded per enemy kill (multiplied by enemy bounty). */
  killRewardMultiplier: number;
  /** Interest fraction on remaining gold at wave clear (0 disables). */
  waveClearInterest: number;
  /** Gold awarded for surviving all waves. */
  victoryBonus: number;
}

export const ECONOMY: EconomyValues = {
  startingGold: 220,
  maxGold: 9999,
  startingLives: 20,
  maxLives: 20,
  killRewardMultiplier: 1,
  waveClearInterest: 0.02,
  victoryBonus: 500,
};

/** Score awarded per gold of enemy bounty. */
export const SCORE_PER_BOUNTY: number = 10;
/** Score awarded per remaining life at victory. */
export const SCORE_PER_LIFE: number = 50;

export function clampGold(gold: number): number {
  if (!Number.isFinite(gold)) {
    throw new Error('[constants/economy] clampGold: value must be finite');
  }
  return Math.max(0, Math.min(ECONOMY.maxGold, Math.round(gold)));
}

export function clampLives(lives: number): number {
  if (!Number.isFinite(lives)) {
    throw new Error('[constants/economy] clampLives: value must be finite');
  }
  return Math.max(0, Math.min(ECONOMY.maxLives, Math.round(lives)));
}

/** Validates economy balance data; throws descriptive errors on malformed entries. */
export function validateEconomyData(): void {
  const e = ECONOMY;
  if (!Number.isInteger(e.startingGold) || e.startingGold < 0) {
    throw new Error(`[constants/economy] startingGold must be a non-negative integer, got ${e.startingGold}`);
  }
  if (!Number.isInteger(e.maxGold) || e.maxGold <= 0) {
    throw new Error(`[constants/economy] maxGold must be a positive integer, got ${e.maxGold}`);
  }
  if (e.startingGold > e.maxGold) {
    throw new Error('[constants/economy] startingGold cannot exceed maxGold');
  }
  if (!Number.isInteger(e.startingLives) || e.startingLives <= 0) {
    throw new Error(`[constants/economy] startingLives must be a positive integer, got ${e.startingLives}`);
  }
  if (!Number.isInteger(e.maxLives) || e.maxLives <= 0) {
    throw new Error(`[constants/economy] maxLives must be a positive integer, got ${e.maxLives}`);
  }
  if (e.startingLives > e.maxLives) {
    throw new Error('[constants/economy] startingLives cannot exceed maxLives');
  }
  if (!Number.isFinite(e.killRewardMultiplier) || e.killRewardMultiplier < 0) {
    throw new Error(`[constants/economy] killRewardMultiplier must be non-negative, got ${e.killRewardMultiplier}`);
  }
  if (!Number.isFinite(e.waveClearInterest) || e.waveClearInterest < 0 || e.waveClearInterest > 1) {
    throw new Error(`[constants/economy] waveClearInterest must be in [0, 1], got ${e.waveClearInterest}`);
  }
  if (!Number.isInteger(e.victoryBonus) || e.victoryBonus < 0) {
    throw new Error(`[constants/economy] victoryBonus must be a non-negative integer, got ${e.victoryBonus}`);
  }
  if (!Number.isFinite(SCORE_PER_BOUNTY) || SCORE_PER_BOUNTY < 0) {
    throw new Error(`[constants/economy] SCORE_PER_BOUNTY must be non-negative, got ${SCORE_PER_BOUNTY}`);
  }
  if (!Number.isFinite(SCORE_PER_LIFE) || SCORE_PER_LIFE < 0) {
    throw new Error(`[constants/economy] SCORE_PER_LIFE must be non-negative, got ${SCORE_PER_LIFE}`);
  }
}

/** Alias used by the constants barrel so callers can validate a single domain by name. */
export const validateEconomy = validateEconomyData;