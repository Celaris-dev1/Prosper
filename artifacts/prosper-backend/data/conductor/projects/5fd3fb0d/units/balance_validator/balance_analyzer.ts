import { SimulationOutcome, BalanceIssue, Combatant } from './types';

export class BalanceAnalyzer {
  analyze(outcome: SimulationOutcome, combatants: Combatant[]): BalanceIssue[] {
    const issues: BalanceIssue[] = [];
    this.detectDominantStrategies(outcome, combatants, issues);
    this.detectTtkOutliers(outcome, issues);
    this.detectProgressionPacing(outcome, combatants, issues);
    return issues;
  }

  private detectDominantStrategies(outcome: SimulationOutcome, combatants: Combatant[], issues: BalanceIssue[]) {
    // If one combatant has >70% win rate, it's dominant
    for (const c of combatants) {
      const winRate = outcome.winRate[c.id] || 0;
      if (winRate > 0.7) {
        issues.push({
          type: 'dominant_strategy',
          severity: winRate > 0.9 ? 'high' : 'medium',
          description: `${c.name} has a win rate of ${(winRate*100).toFixed(1)}%, indicating a dominant strategy.`,
          combatantIds: [c.id],
          data: { winRate },
        });
      }
    }
  }

  private detectTtkOutliers(outcome: SimulationOutcome, issues: BalanceIssue[]) {
    const p95 = outcome.ttkPercentiles[95];
    const p50 = outcome.ttkPercentiles[50];
    if (p95 > p50 * 3) {
      issues.push({
        type: 'ttk_outlier',
        severity: 'medium',
        description: `Time-to-kill has high variance: 95th percentile (${p95} ticks) is more than 3x the median (${p50} ticks).`,
        data: { p50, p95 },
      });
    }
  }

  private detectProgressionPacing(outcome: SimulationOutcome, combatants: Combatant[], issues: BalanceIssue[]) {
    // Compare average ticks to expected pacing (e.g., 20-40 ticks is good)
    const avg = outcome.averageTicks;
    if (avg < 10) {
      issues.push({
        type: 'progression_pacing',
        severity: 'low',
        description: `Combat resolves too quickly (average ${avg} ticks). Consider increasing enemy health or reducing damage.`,
      });
    } else if (avg > 60) {
      issues.push({
        type: 'progression_pacing',
        severity: 'medium',
        description: `Combat drags on (average ${avg} ticks). Consider reducing health or increasing damage.`,
      });
    }
  }
}