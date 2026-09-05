import { SimulationResult, TrialResult, BalanceMetrics } from './types';

export function analyzeBalance(results: SimulationResult[]): BalanceMetrics {
  const metrics: BalanceMetrics = {
    ttkOutliers: [],
    pacingIssues: [],
  };

  // Detect dominant strategy: if any config has winRate > 0.95
  const dominant = results.find(r => r.winRate > 0.95);
  if (dominant) {
    metrics.dominantStrategy = `Config with winRate ${dominant.winRate.toFixed(2)} dominates (player stats: ${JSON.stringify(dominant.config.player)})`;
  }

  // Detect TTK outliers: trials where TTK is > 2x median or < 0.5x median
  for (const result of results) {
    const median = result.medianTTK;
    for (const trial of result.trials) {
      if (trial.timeToKill > median * 2 || trial.timeToKill < median * 0.5) {
        metrics.ttkOutliers.push(trial);
      }
    }
  }

  // Detect pacing issues: if average TTK increases >50% between consecutive results
  if (results.length > 1) {
    for (let i = 1; i < results.length; i++) {
      const prev = results[i - 1].averageTTK;
      const curr = results[i].averageTTK;
      if (curr > prev * 1.5) {
        metrics.pacingIssues.push(`Wave ${i + 1} TTK (${curr.toFixed(2)}s) is >50% higher than wave ${i} (${prev.toFixed(2)}s)`);
      }
    }
  }

  return metrics;
}