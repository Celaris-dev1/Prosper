import { SimulationConfig, SimulationReport } from './types';
import { runMonteCarlo } from './simulation';
import { computeMetrics } from './metrics';

/**
 * Main entry point for the balance validator.
 * Runs a Monte Carlo simulation and returns a report with balance metrics.
 */
export function validateBalance(config: SimulationConfig): SimulationReport {
  // Input validation
  if (!config || !config.player || !config.enemy) {
    throw new Error('Invalid simulation config: player and enemy are required');
  }
  if (config.iterations <= 0) {
    throw new Error('Iterations must be a positive integer');
  }
  if (config.player.stats.health <= 0 || config.enemy.stats.health <= 0) {
    throw new Error('Health must be positive');
  }

  const results = runMonteCarlo(config);
  return computeMetrics(results);
}