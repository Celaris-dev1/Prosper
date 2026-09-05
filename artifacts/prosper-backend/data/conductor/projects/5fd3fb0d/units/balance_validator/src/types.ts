export interface Stats {
  health: number;
  attack: number;
  defense: number;
  speed: number;
  critChance: number; // 0..1
  missChance: number; // 0..1
}

export interface PlayerBuild extends Stats {
  // Additional player-specific modifiers can be added here
}

export interface EnemyStats extends Stats {
  name: string;
}

export interface SimulationConfig {
  player: PlayerBuild;
  enemy: EnemyStats;
  trials: number; // number of Monte Carlo runs
  seed?: number; // optional RNG seed for reproducibility
}

export interface SimulationResult {
  winRate: number; // 0..1
  averageTtk: number; // average turns to kill
  averagePlayerHealthRemaining: number;
  averageDamageTaken: number;
}

export interface BalanceReport {
  results: SimulationResult[];
}