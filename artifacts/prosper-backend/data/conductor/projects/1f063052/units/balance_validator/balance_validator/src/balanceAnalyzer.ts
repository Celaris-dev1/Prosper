import { EntityStats, MonteCarloResult, runMonteCarlo } from './combatSimulator';

export interface BalanceIssue {
  type: 'dominant_strategy' | 'ttk_outlier' | 'progression_pacing';
  severity: 'low' | 'medium' | 'high';
  description: string;
  affectedConfigs: string[];
}

export interface BalanceReport {
  issues: BalanceIssue[];
  summary: string;
}

export interface ConfigEntry {
  name: string;
  player: EntityStats;
  enemy: EntityStats;
}

export interface AnalyzeOptions {
  iterations?: number;
  ttkTarget?: { min: number; max: number }; // acceptable TTK range
  dominanceThreshold?: number; // win rate above this is dominant
  progressionCurve?: number[]; // expected enemy health scaling per level
}

export function analyzeBalance(
  configs: ConfigEntry[],
  options: AnalyzeOptions = {}
): BalanceReport {
  const iterations = options.iterations ?? 1000;
  const ttkTarget = options.ttkTarget ?? { min: 2, max: 10 };
  const dominanceThreshold = options.dominanceThreshold ?? 0.7;
  const issues: BalanceIssue[] = [];

  const results = new Map<string, MonteCarloResult>();
  for (const config of configs) {
    results.set(config.name, runMonteCarlo(config.player, config.enemy, iterations));
  }

  // Detect dominant strategies: if any config has win rate > threshold and others are much lower
  const winRates = Array.from(results.entries()).map(([name, res]) => ({ name, winRate: res.playerWinRate }));
  const maxWinRate = Math.max(...winRates.map(r => r.winRate));
  const minWinRate = Math.min(...winRates.map(r => r.winRate));
  if (maxWinRate - minWinRate > 0.3 && maxWinRate > dominanceThreshold) {
    const dominant = winRates.filter(r => r.winRate > dominanceThreshold).map(r => r.name);
    const weak = winRates.filter(r => r.winRate < 1 - dominanceThreshold).map(r => r.name);
    issues.push({
      type: 'dominant_strategy',
      severity: dominant.length > 1 ? 'medium' : 'high',
      description: `Config(s) ${dominant.join(', ')} dominate with win rate > ${dominanceThreshold}. Weak configs: ${weak.join(', ')}.`,
      affectedConfigs: [...dominant, ...weak],
    });
  }

  // Detect TTK outliers: if any config's average TTK is outside target range
  for (const [name, res] of results) {
    const avgTTK = res.averageTimeToKill;
    if (avgTTK < ttkTarget.min || avgTTK > ttkTarget.max) {
      issues.push({
        type: 'ttk_outlier',
        severity: avgTTK < ttkTarget.min ? 'high' : 'medium',
        description: `Config ${name} has average TTK ${avgTTK.toFixed(2)}s outside target range [${ttkTarget.min}, ${ttkTarget.max}]s.`,
        affectedConfigs: [name],
      });
    }
  }

  // Progression pacing: check if enemy scaling is too steep or too flat
  if (options.progressionCurve && options.progressionCurve.length > 1) {
    const curve = options.progressionCurve;
    const ratios = [];
    for (let i = 1; i < curve.length; i++) {
      ratios.push(curve[i] / curve[i - 1]);
    }
    const avgRatio = ratios.reduce((a, b) => a + b, 0) / ratios.length;
    if (avgRatio > 1.5) {
      issues.push({
        type: 'progression_pacing',
        severity: 'medium',
        description: `Enemy health scaling ratio average ${avgRatio.toFixed(2)} is too steep (expected < 1.5).`,
        affectedConfigs: [],
      });
    } else if (avgRatio < 1.1) {
      issues.push({
        type: 'progression_pacing',
        severity: 'low',
        description: `Enemy health scaling ratio average ${avgRatio.toFixed(2)} is too flat (expected > 1.1).`,
        affectedConfigs: [],
      });
    }
  }

  const summary = issues.length === 0
    ? 'No balance issues detected.'
    : `Detected ${issues.length} balance issue(s).`;

  return { issues, summary };
}