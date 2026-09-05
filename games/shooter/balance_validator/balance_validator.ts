import { runMonteCarlo, SimulationConfig, SimulationResult, CombatantConfig } from './simulation';
import { computeStats, findOutliers, Stats } from './metrics';

export interface BalanceValidatorConfig {
  player: CombatantConfig;
  enemies: CombatantConfig[];
  simulationsPerMatchup?: number;
  maxTimeSeconds?: number;
  ttkOutlierThreshold?: number;
  dominantStrategyWinRate?: number;
}

export interface MatchupReport {
  enemyId: string;
  winRate: number;
  avgTTK: number;
  medianTTK: number;
  ttkStdDev: number;
  ttkOutliers: number[];
  dominantStrategy: boolean;
  pacingIssue: boolean;
}

export interface BalanceReport {
  matchups: MatchupReport[];
  overall: {
    avgWinRate: number;
    avgTTK: number;
    dominantStrategyDetected: boolean;
    pacingIssuesDetected: boolean;
  };
}

export class BalanceValidator {
  private config: Required<BalanceValidatorConfig>;

  constructor(config: BalanceValidatorConfig) {
    this.config = {
      simulationsPerMatchup: 1000,
      maxTimeSeconds: 60,
      ttkOutlierThreshold: 2.5,
      dominantStrategyWinRate: 0.7,
      ...config
    };
  }

  validate(): BalanceReport {
    const matchups: MatchupReport[] = [];
    for (const enemy of this.config.enemies) {
      const simConfig: SimulationConfig = {
        player: this.config.player,
        enemy,
        simulations: this.config.simulationsPerMatchup,
        maxTimeSeconds: this.config.maxTimeSeconds
      };
      const results = runMonteCarlo(simConfig);
      const ttkValues = results.map(r => r.ttk);
      const stats = computeStats(ttkValues);
      const outliers = findOutliers(ttkValues, this.config.ttkOutlierThreshold);
      const winRate = results.filter(r => r.winner === 'player').length / results.length;
      const dominantStrategy = winRate >= this.config.dominantStrategyWinRate;
      const pacingIssue = outliers.length > 0 || stats.mean > stats.median * 1.5 || stats.mean < stats.median * 0.5;
      matchups.push({
        enemyId: enemy.id,
        winRate,
        avgTTK: stats.mean,
        medianTTK: stats.median,
        ttkStdDev: stats.stdDev,
        ttkOutliers: outliers,
        dominantStrategy,
        pacingIssue
      });
    }
    const avgWinRate = matchups.reduce((sum, m) => sum + m.winRate, 0) / matchups.length;
    const avgTTK = matchups.reduce((sum, m) => sum + m.avgTTK, 0) / matchups.length;
    const dominantStrategyDetected = matchups.some(m => m.dominantStrategy);
    const pacingIssuesDetected = matchups.some(m => m.pacingIssue);
    return {
      matchups,
      overall: {
        avgWinRate,
        avgTTK,
        dominantStrategyDetected,
        pacingIssuesDetected
      }
    };
  }
}