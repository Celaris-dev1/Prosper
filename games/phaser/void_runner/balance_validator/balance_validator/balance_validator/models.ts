/**
 * Data models for the Balance Validator service.
 * Monte Carlo combat simulation: detects dominant strategies,
 * TTK outliers, and progression pacing issues.
 */

export type StrategyId = 'hold_space' | 'burst_dodge' | 'passive' | 'focus_heavy';

export interface StrategyProfile {
  /** Fraction of time the player spends firing (0..1). */
  fireUptime: number;
  /** Fraction of time spent dodging laterally (0..1). */
  dodgeUptime: number;
  /** Preferred target ordering weight per enemy kind. */
  targetWeights: Record<string, number>;
}

export interface SimulationConfig {
  /** Number of Monte Carlo runs. */
  runs: number;
  /** Max simulated ticks per run. */
  maxTicks: number;
  /** Player stats. */
  player: {
    health: number;
    fireIntervalMs: number;
    damage: number;
    moveSpeed: number;
  };
  /** Enemy kind stats keyed by kind id. */
  enemies: Record<string, {
    health: number;
    damage: number;
    fireIntervalMs: number;
    speed: number;
    count: number;
    score: number;
  }>;
  /** Strategies to simulate. */
  strategies: Partial<Record<StrategyId, StrategyProfile>>;
  /** RNG seed for reproducibility. */
  seed?: number;
  /** TTK bounds in ticks; outside these flags an outlier. */
  ttkBounds: { min: number; max: number };
  /** Expected score growth per wave for pacing checks. */
  expectedScorePerWave: { min: number; max: number };
}

export interface RunResult {
  strategy: StrategyId;
  ticksSurvived: number;
  playerDied: boolean;
  enemiesKilled: number;
  score: number;
  /** Ticks-to-kill per enemy kind. */
  ttkByKind: Record<string, number[]>;
}

export interface SimulationSummary {
  config: SimulationConfig;
  runs: number;
  perStrategy: Record<StrategyId, {
    runs: number;
    winRate: number;
    meanTicksSurvived: number;
    meanScore: number;
    meanKills: number;
    meanTtkByKind: Record<string, number>;
  }>;
  ttkOutliers: BalanceIssue[];
  dominantStrategies: BalanceIssue[];
  pacingIssues: BalanceIssue[];
  issues: BalanceIssue[];
  passed: boolean;
}

export type BalanceIssueKind =
  | 'ttk_outlier'
  | 'dominant_strategy'
  | 'pacing'
  | 'invalid_config';

export interface BalanceIssue {
  kind: BalanceIssueKind;
  severity: 'info' | 'warn' | 'critical';
  message: string;
  details?: Record<string, number | string>;
}

/** Small deterministic PRNG (mulberry32) so runs are reproducible. */
export class Rng {
  private state: number;
  constructor(seed: number) {
    this.state = seed >>> 0 || 1;
  }
  next(): number {
    this.state = (this.state + 0x6d2b79f5) >>> 0;
    let t = this.state;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  }
  range(min: number, max: number): number {
    return min + this.next() * (max - min);
  }
  int(min: number, max: number): number {
    return Math.floor(this.range(min, max + 1));
  }
}

export const DEFAULT_STRATEGIES: Record<StrategyId, StrategyProfile> = {
  hold_space: {
    fireUptime: 0.95,
    dodgeUptime: 0.05,
    targetWeights: { fighter: 1, scout: 1, heavy: 1 },
  },
  burst_dodge: {
    fireUptime: 0.5,
    dodgeUptime: 0.5,
    targetWeights: { fighter: 1, scout: 1.5, heavy: 0.5 },
  },
  passive: {
    fireUptime: 0.15,
    dodgeUptime: 0.8,
    targetWeights: { fighter: 1, scout: 1, heavy: 1 },
  },
  focus_heavy: {
    fireUptime: 0.8,
    dodgeUptime: 0.2,
    targetWeights: { fighter: 0.3, scout: 0.3, heavy: 3 },
  },
};

export function defaultConfig(): SimulationConfig {
  return {
    runs: 200,
    maxTicks: 3600,
    player: { health: 3, fireIntervalMs: 180, damage: 1, moveSpeed: 260 },
    enemies: {
      fighter: { health: 2, damage: 1, fireIntervalMs: 900, speed: 90, count: 6, score: 100 },
      scout: { health: 1, damage: 1, fireIntervalMs: 1200, speed: 160, count: 4, score: 150 },
      heavy: { health: 6, damage: 2, fireIntervalMs: 1500, speed: 50, count: 2, score: 400 },
    },
    strategies: DEFAULT_STRATEGIES,
    seed: 1337,
    ttkBounds: { min: 10, max: 600 },
    expectedScorePerWave: { min: 400, max: 3000 },
  };
}