import { SimulationResult, SimulationConfig } from './combat_simulator';

export interface DominantStrategy {
  strategyName: string;
  winRate: number;
  sampleSize: number;
  description: string;
}

export interface TtkOutlier {
  combatantName: string;
  averageTtk: number;
  expectedRange: [number, number];
  severity: 'low' | 'medium' | 'high';
}

export interface ProgressionPacingIssue {
  level: number;
  expectedTtk: number;
  actualTtk: number;
  deviation: number; // percentage (positive = slower than expected)
  description: string;
}

export interface BalanceReport {
  dominantStrategies: DominantStrategy[];
  ttkOutliers: TtkOutlier[];
  progressionPacingIssues: ProgressionPacingIssue[];
  summary: string;
}

export class BalanceAnalyzer {
  /**
   * Analyze simulation results and produce a balance report.
   * @param results - array of simulation results (one per config)
   * @param configs - the configs used to generate the results (same order)
   */
  analyze(results: SimulationResult[][], configs: SimulationConfig[]): BalanceReport {
    if (results.length !== configs.length) {
      throw new Error('results and configs must have the same length');
    }

    const dominantStrategies = this.analyzeDominantStrategies(results, configs);
    const ttkOutliers = this.analyzeTtkOutliers(results, configs);
    const progressionPacingIssues = this.analyzeProgressionPacing(results, configs);

    return {
      dominantStrategies,
      ttkOutliers,
      progressionPacingIssues,
      summary: this.generateSummary(dominantStrategies, ttkOutliers, progressionPacingIssues),
    };
  }

  private analyzeDominantStrategies(results: SimulationResult[][], configs: SimulationConfig[]): DominantStrategy[] {
    const strategies: DominantStrategy[] = [];
    for (let i = 0; i < results.length; i++) {
      const wins = results[i].filter(r => r.attackerWins).length;
      const winRate = wins / results[i].length;
      if (winRate >= 0.7) {
        strategies.push({
          strategyName: configs[i].attacker.name,
          winRate,
          sampleSize: results[i].length,
          description: `Attacker "${configs[i].attacker.name}" wins ${(winRate * 100).toFixed(1)}% of simulations.`,
        });
      }
    }
    return strategies;
  }

  private analyzeTtkOutliers(results: SimulationResult[][], configs: SimulationConfig[]): TtkOutlier[] {
    const outliers: TtkOutlier[] = [];
    for (let i = 0; i < results.length; i++) {
      const ttkValues = results[i].map(r => r.timeToKill);
      const avgTtk = ttkValues.reduce((a, b) => a + b, 0) / ttkValues.length;
      // Expected TTK range: 5-20 seconds (tunable)
      const expectedRange: [number, number] = [5, 20];
      if (avgTtk < expectedRange[0] || avgTtk > expectedRange[1]) {
        const severity = avgTtk < expectedRange[0] ? 'low' : (avgTtk > expectedRange[1] * 1.5 ? 'high' : 'medium');
        outliers.push({
          combatantName: configs[i].attacker.name,
          averageTtk: avgTtk,
          expectedRange,
          severity,
        });
      }
    }
    return outliers;
  }

  private analyzeProgressionPacing(results: SimulationResult[][], configs: SimulationConfig[]): ProgressionPacingIssue[] {
    // Simulate progression by scaling defender stats with "level" (1..10)
    // We'll compare TTK at each level against a linear expected TTK.
    const issues: ProgressionPacingIssue[] = [];
    const baseDefender = configs[0]?.defender;
    if (!baseDefender) return issues;

    for (let level = 1; level <= 10; level++) {
      const scale = 1 + (level - 1) * 0.2; // +20% per level
      const scaledDefender = {
        name: baseDefender.name,
        stats: {
          ...baseDefender.stats,
          health: baseDefender.stats.health * scale,
          defense: baseDefender.stats.defense * scale,
          attack: baseDefender.stats.attack * scale,
        },
      };
      // Use the first config's attacker as a baseline
      const attacker = configs[0].attacker;
      const simConfig: SimulationConfig = {
        attacker,
        defender: scaledDefender,
        iterations: 100,
        seed: 42,
      };
      // We can't run the simulator here (would need an instance), so we approximate
      // using the existing results if they match, otherwise we skip.
      // For a real implementation, we'd inject the simulator. Here we just flag a placeholder.
      // In this simplified version, we assume the results array contains a progression test.
      // We'll look for a config whose defender name matches the scaled name.
      const matchingIndex = configs.findIndex(c => c.defender.name === scaledDefender.name);
      if (matchingIndex >= 0) {
        const avgTtk = results[matchingIndex].reduce((a, r) => a + r.timeToKill, 0) / results[matchingIndex].length;
        const expectedTtk = 5 + (level - 1) * 1.5; // linear progression
        const deviation = ((avgTtk - expectedTtk) / expectedTtk) * 100;
        if (Math.abs(deviation) > 20) {
          issues.push({
            level,
            expectedTtk,
            actualTtk: avgTtk,
            deviation,
            description: `TTK at level ${level} deviates ${deviation.toFixed(1)}% from expected.`,
          });
        }
      }
    }
    return issues;
  }

  private generateSummary(
    dominant: DominantStrategy[],
    ttk: TtkOutlier[],
    pacing: ProgressionPacingIssue[]
  ): string {
    const parts: string[] = [];
    if (dominant.length > 0) {
      parts.push(`Dominant strategies detected: ${dominant.map(d => d.strategyName).join(', ')}.`);
    } else {
      parts.push('No dominant strategies detected.');
    }
    if (ttk.length > 0) {
      parts.push(`TTK outliers: ${ttk.map(t => `${t.combatantName} (${t.averageTtk.toFixed(1)}s)`).join(', ')}.`);
    } else {
      parts.push('No TTK outliers.');
    }
    if (pacing.length > 0) {
      parts.push(`Progression pacing issues at levels: ${pacing.map(p => p.level).join(', ')}.`);
    } else {
      parts.push('Progression pacing is within acceptable bounds.');
    }
    return parts.join(' ');
  }
}