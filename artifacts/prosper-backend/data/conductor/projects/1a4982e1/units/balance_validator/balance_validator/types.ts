export interface CombatantStats {
  health: number;
  damage: number;
  fireRate: number; // shots per second
  accuracy: number; // 0-1 probability of hit
  speed?: number; // movement speed (units per second) - optional
}

export interface SimulationConfig {
  player: CombatantStats;
  enemy: CombatantStats;
  numTrials: number;
  timeStep?: number; // seconds per simulation step, default 0.1
  maxDuration?: number; // max seconds to simulate, default 60
}

export interface TrialResult {
  playerWon: boolean;
  timeToKill: number; // seconds until one side dies
  playerHealthRemaining: number;
  enemyHealthRemaining: number;
}

export interface SimulationResult {
  config: SimulationConfig;
  trials: TrialResult[];
  winRate: number;
  averageTTK: number;
  medianTTK: number;
  ttkPercentiles: { p10: number; p90: number };
  playerAverageHealthRemaining: number;
  enemyAverageHealthRemaining: number;
}

export interface BalanceMetrics {
  dominantStrategy?: string; // description if a strategy dominates
  ttkOutliers: TrialResult[];
  pacingIssues: string[];
}