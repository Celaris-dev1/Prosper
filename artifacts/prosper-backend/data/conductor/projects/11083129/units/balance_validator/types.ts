/**
 * Core type definitions for the balance validator.
 * These types describe combatant stats, abilities, and simulation results.
 */

export interface CharacterStats {
  /** Maximum health points */
  health: number;
  /** Base attack power */
  attack: number;
  /** Damage reduction (flat) */
  defense: number;
  /** Attack speed (attacks per second) */
  speed: number;
  /** Critical hit chance (0..1) */
  critChance: number;
  /** Critical hit damage multiplier (e.g., 2.0 = double damage) */
  critMultiplier: number;
  /** Chance to completely dodge an incoming attack (0..1) */
  dodgeChance: number;
}

export interface Ability {
  /** Unique ability name */
  name: string;
  /** Damage multiplier applied to base attack */
  damageMultiplier: number;
  /** Cooldown in seconds before the ability can be used again */
  cooldown: number;
}

export interface CombatantConfig {
  /** Combatant name (for reporting) */
  name: string;
  /** Base stats */
  stats: CharacterStats;
  /** List of abilities (optional) */
  abilities?: Ability[];
}

export interface SimulationConfig {
  /** Player combatant configuration */
  player: CombatantConfig;
  /** Enemy combatant configuration */
  enemy: CombatantConfig;
  /** Number of Monte Carlo iterations */
  iterations: number;
  /** Optional seed for deterministic RNG */
  seed?: number;
}

export interface CombatResult {
  /** Winner identifier ('player' or 'enemy') */
  winner: 'player' | 'enemy';
  /** Time to kill in seconds */
  ttk: number;
  /** Player health remaining at end of fight (0 if dead) */
  playerHealthRemaining: number;
  /** Enemy health remaining at end of fight (0 if dead) */
  enemyHealthRemaining: number;
}

export interface SimulationReport {
  /** Average TTK across all fights */
  averageTTK: number;
  /** TTK percentiles */
  ttkPercentiles: {
    p50: number;
    p95: number;
    p99: number;
  };
  /** Player win rate (0..1) */
  winRate: number;
  /** List of TTK values that are statistical outliers (e.g., > 2x median) */
  outliers: number[];
  /** Detected dominant strategy, if any */
  dominantStrategy?: string;
}