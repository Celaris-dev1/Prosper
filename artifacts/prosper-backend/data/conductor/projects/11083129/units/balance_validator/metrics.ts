import { CombatResult, SimulationReport } from './types';

/**
 * Computes statistical metrics from a list of combat results.
 */
export function computeMetrics(results: CombatResult[]): SimulationReport {
  if (results.length === 0) {
    throw new Error('Cannot compute metrics from empty result set');
  }

  // Extract TTKs and win rate
  const ttks = results.map(r => r.ttk);
  const wins = results.filter(r => r.winner === 'player').length;
  const winRate = wins / results.length;

  // Sort TTKs for percentile calculation
  const sorted = [...ttks].sort((a, b) => a - b);
  const median = percentile(sorted, 50);
  const p95 = percentile(sorted, 95);
  const p99 = percentile(sorted, 99);
  const averageTTK = ttks.reduce((sum, t) => sum + t, 0) / ttks.length;

  // Outliers: TTKs that are more than 2x the median (or less than 0.5x)
  const outliers = ttks.filter(t => t > median * 2 || t < median * 0.5);

  // Dominant strategy detection: if one side wins >90% of the time, flag it
  let dominantStrategy: string | undefined;
  if (winRate > 0.9) {
    dominantStrategy = 'player';
  } else if (winRate < 0.1) {
    dominantStrategy = 'enemy';
  }

  return {
    averageTTK,
    ttkPercentiles: {
      p50: median,
      p95,
      p99,
    },
    winRate,
    outliers,
    dominantStrategy,
  };
}

/**
 * Calculates the percentile value from a sorted array.
 */
function percentile(sorted: number[], p: number): number {
  if (sorted.length === 0) return 0;
  const index = Math.ceil((p / 100) * sorted.length) - 1;
  return sorted[Math.max(0, Math.min(index, sorted.length - 1))];
}