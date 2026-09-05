export interface PlayerConfig {
  health: number;
  damage: number;
  fireRate: number; // shots per second
  speed: number; // movement speed
}

export interface EnemyConfig {
  health: number;
  damage: number;
  speed: number;
  scoreValue: number;
}

export interface WaveConfig {
  enemyCount: number;
  spawnInterval: number; // seconds between spawns
  enemyConfig: EnemyConfig;
}

export interface SimulationConfig {
  runs: number;
  player: PlayerConfig;
  waves: WaveConfig[];
  randomSeed?: number;
}

export interface SimulationRunResult {
  runId: number;
  playerSurvived: boolean;
  timeToKill: number; // seconds to clear all waves
  damageTaken: number;
  enemiesKilled: number;
  score: number;
}

export interface AnalysisResult {
  dominantStrategies: string[];
  ttkOutliers: number[];
  pacingIssues: string[];
  summary: string;
}