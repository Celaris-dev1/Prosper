export type StatKey = 'health' | 'attack' | 'defense' | 'speed' | 'critChance' | 'critMultiplier';

export interface CombatStats {
  health: number;
  attack: number;
  defense: number;
  speed: number;
  critChance: number; // 0..1
  critMultiplier: number; // >1
}

export interface Combatant {
  id: string;
  name: string;
  stats: CombatStats;
  // Optional: abilities, resistances, etc.
  abilities?: Ability[];
}

export interface Ability {
  id: string;
  name: string;
  damageMultiplier: number;
  cooldown: number; // in ticks
  // etc.
}

export interface SimulationConfig {
  iterations: number; // number of Monte Carlo runs
  maxTicks: number; // max combat ticks before forced end
  seed?: number; // optional RNG seed
}

export interface CombatResult {
  winnerId: string | null; // null if draw/timeout
  ticks: number; // number of ticks until end
  damageDealt: Record<string, number>; // by combatant id
  damageTaken: Record<string, number>;
  hpRemaining: Record<string, number>;
}

export interface SimulationOutcome {
  config: SimulationConfig;
  results: CombatResult[];
  // aggregated stats
  winRate: Record<string, number>; // by combatant id
  averageTicks: number;
  ttkPercentiles: Record<number, number>; // e.g., 50th, 95th percentile
  // etc.
}

export interface BalanceIssue {
  type: 'dominant_strategy' | 'ttk_outlier' | 'progression_pacing';
  severity: 'low' | 'medium' | 'high';
  description: string;
  combatantIds?: string[];
  data?: any;
}