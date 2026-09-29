/**
 * Balance Validator: analyzes Monte Carlo simulation results to detect
 * dominant strategies, TTK outliers, and progression pacing issues.
 */
import {
  type BalanceIssue,
  type RunResult,
  type SimulationConfig,
  type SimulationSummary,
  type StrategyId,
} from './models';
import { CombatSimulator } from './simulator';

const DOMINANCE_RATIO = 1.5; // a strategy scoring 1.5x the mean is dominant
const WIN_RATE_SPREAD = 0.35; // win-rate gap flagging dominance

export class BalanceValidator {
  readonly config: SimulationConfig;
  private readonly simulator: CombatSimulator;

  constructor(config: SimulationConfig) {
    this.config = config;
    this.simulator = new CombatSimulator(config);
  }

  /** Validate the config itself before running. */
  validateConfig(): BalanceIssue[] {
    const issues: BalanceIssue[] = [];
    const c = this.config;
    if (!Number.isFinite(c.runs) || c.runs < 1) {
      issues.push({ kind: 'invalid_config', severity: 'critical', message: 'config.runs must be >= 1' });
    }
    if (!Number.isFinite(c.maxTicks) || c.maxTicks < 100) {
      issues.push({ kind: 'invalid_config', severity: 'critical', message: 'config.maxTicks must be >= 100' });
    }
    if (!c.player || !(c.player.health > 0) || !(c.player.damage > 0)) {
      issues.push({ kind: 'invalid_config', severity: 'critical', message: 'player stats must be positive' });
    }
    if (!c.enemies || Object.keys(c.enemies).length === 0) {
      issues.push({ kind: 'invalid_config', severity: 'critical', message: 'at least one enemy kind required' });
    } else {
      for (const [kind, e] of Object.entries(c.enemies)) {
        if (!(e.health > 0) || !(e.damage >= 0) || !(e.count >= 0)) {
          issues.push({
            kind: 'invalid_config',
            severity: 'critical',
            message: `enemy '${kind}' has invalid stats`,
          });
        }
      }
    }
    if (!c.ttkBounds || !(c.ttkBounds.min < c.ttkBounds.max)) {
      issues.push({ kind: 'invalid_config', severity: 'critical', message: 'ttkBounds must satisfy min < max' });
    }
    return issues;
  }

  /** Run the Monte Carlo simulation and produce a full summary. */
  simulate(): SimulationSummary {
    const configIssues = this.validateConfig();
    if (configIssues.some((i) => i.severity === 'critical')) {
      return {
        config: this.config,
        runs: 0,
        perStrategy: {} as SimulationSummary['perStrategy'],
        ttkOutliers: [],
        dominantStrategies: [],
        pacingIssues: [],
        issues: configIssues,
        passed: false,
      };
    }

    const results = this.simulator.runAll();
    const perStrategy = this.aggregate(results);
    const ttkOutliers = this.findTtkOutliers(results);
    const dominantStrategies = this.findDominantStrategies(perStrategy);
    const pacingIssues = this.findPacingIssues(perStrategy);
    const issues = [...configIssues, ...ttkOutliers, ...dominantStrategies, ...pacingIssues];

    return {
      config: this.config,
      runs: results.length,
      perStrategy,
      ttkOutliers,
      dominantStrategies,
      pacingIssues,
      issues,
      passed: issues.every((i) => i.severity === 'info'),
    };
  }

  private aggregate(results: RunResult[]): SimulationSummary['perStrategy'] {
    const perStrategy: SimulationSummary['perStrategy'] = {} as SimulationSummary['perStrategy'];
    const byStrategy = new Map<StrategyId, RunResult[]>();
    for (const r of results) {
      const list = byStrategy.get(r.strategy) ?? [];
      list.push(r);
      byStrategy.set(r.strategy, list);
    }
    for (const [id, runs] of byStrategy) {
      const n = runs.length || 1;
      const wins = runs.filter((r) => !r.playerDied).length;
      const meanTtkByKind: Record<string, number> = {};
      const kindAcc = new Map<string, { sum: number; n: number }>();
      for (const r of runs) {
        for (const [kind, ttks] of Object.entries(r.ttkByKind)) {
          const acc = kindAcc.get(kind) ?? { sum: 0, n: 0 };
          acc.sum += ttks.reduce((a, b) => a + b, 0);
          acc.n += ttks.length;
          kindAcc.set(kind, acc);
        }
      }
      for (const [kind, acc] of kindAcc) {
        meanTtkByKind[kind] = acc.n > 0 ? acc.sum / acc.n : 0;
      }
      perStrategy[id] = {
        runs: runs.length,
        winRate: wins / n,
        meanTicksSurvived: runs.reduce((a, r) => a + r.ticksSurvived, 0) / n,
        meanScore: runs.reduce((a, r) => a + r.score, 0) / n,
        meanKills: runs.reduce((a, r) => a + r.enemiesKilled, 0) / n,
        meanTtkByKind,
      };
    }
    return perStrategy;
  }

  private findTtkOutliers(results: RunResult[]): BalanceIssue[] {
    const issues: BalanceIssue[] = [];
    const bounds = this.config.ttkBounds;
    const acc = new Map<string, { sum: number; n: number }>();
    for (const r of results) {
      for (const [kind, ttks] of Object.entries(r.ttkByKind)) {
        const a = acc.get(kind) ?? { sum: 0, n: 0 };
        a.sum += ttks.reduce((x, y) => x + y, 0);
        a.n += ttks.length;
        acc.set(kind, a);
      }
    }
    for (const [kind, a] of acc) {
      if (a.n === 0) continue;
      const mean = a.sum / a.n;
      if (mean < bounds.min) {
        issues.push({
          kind: 'ttk_outlier',
          severity: 'warn',
          message: `Enemy '${kind}' dies too fast (mean TTK ${mean.toFixed(1)} < ${bounds.min})`,
          details: { kind, meanTtk: Number(mean.toFixed(2)) },
        });
      } else if (mean > bounds.max) {
        issues.push({
          kind: 'ttk_outlier',
          severity: 'critical',
          message: `Enemy '${kind}' is a bullet sponge (mean TTK ${mean.toFixed(1)} > ${bounds.max})`,
          details: { kind, meanTtk: Number(mean.toFixed(2)) },
        });
      }
    }
    return issues;
  }

  private findDominantStrategies(perStrategy: SimulationSummary['perStrategy']): BalanceIssue[] {
    const issues: BalanceIssue[] = [];
    const ids = Object.keys(perStrategy) as StrategyId[];
    if (ids.length < 2) return issues;
    const scores = ids.map((id) => perStrategy[id].meanScore);
    const meanScore = scores.reduce((a, b) => a + b, 0) / scores.length;
    const winRates = ids.map((id) => perStrategy[id].winRate);
    const meanWin = winRates.reduce((a, b) => a + b, 0) / winRates.length;
    for (const id of ids) {
      const s = perStrategy[id];
      if (s.meanScore > meanScore * DOMINANCE_RATIO && s.meanScore > 0) {
        issues.push({
          kind: 'dominant_strategy',
          severity: 'critical',
          message: `Strategy '${id}' dominates scoring (${s.meanScore.toFixed(0)} vs mean ${meanScore.toFixed(0)})`,
          details: { strategy: id, meanScore: Number(s.meanScore.toFixed(2)) },
        });
      }
      if (Math.abs(s.winRate - meanWin) > WIN_RATE_SPREAD) {
        issues.push({
          kind: 'dominant_strategy',
          severity: 'warn',
          message: `Strategy '${id}' win rate ${(s.winRate * 100).toFixed(0)}% deviates strongly from mean ${(meanWin * 100).toFixed(0)}%`,
          details: { strategy: id, winRate: Number(s.winRate.toFixed(3)) },
        });
      }
    }
    return issues;
  }

  private findPacingIssues(perStrategy: SimulationSummary['perStrategy']): BalanceIssue[] {
    const issues: BalanceIssue[] = [];
    const expected = this.config.expectedScorePerWave;
    for (const [id, s] of Object.entries(perStrategy)) {
      if (s.meanScore < expected.min) {
        issues.push({
          kind: 'pacing',
          severity: 'warn',
          message: `Strategy '${id}' scores too slowly (${s.meanScore.toFixed(0)} < ${expected.min}) — progression may stall`,
          details: { strategy: id, meanScore: Number(s.meanScore.toFixed(2)) },
        });
      } else if (s.meanScore > expected.max) {
        issues.push({
          kind: 'pacing',
          severity: 'warn',
          message: `Strategy '${id}' scores too quickly (${s.meanScore.toFixed(0)} > ${expected.max}) — progression may be trivial`,
          details: { strategy: id, meanScore: Number(s.meanScore.toFixed(2)) },
        });
      }
    }
    return issues;
  }
}