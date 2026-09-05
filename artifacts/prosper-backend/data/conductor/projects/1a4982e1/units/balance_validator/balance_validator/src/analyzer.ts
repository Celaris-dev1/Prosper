import { SimulationRunResult, AnalysisResult, SimulationConfig } from './types';

export class Analyzer {
  analyze(config: SimulationConfig, results: SimulationRunResult[]): AnalysisResult {
    const totalRuns = results.length;
    const survived = results.filter(r => r.playerSurvived).length;
    const survivalRate = survived / totalRuns;
    const ttkValues = results.map(r => r.timeToKill);
    const avgTTK = ttkValues.reduce((a, b) => a + b, 0) / totalRuns;
    const stdTTK = this.stdDev(ttkValues);
    const ttkOutliers = ttkValues.filter(t => Math.abs(t - avgTTK) > 2 * stdTTK);
    const pacingIssues: string[] = [];
    if (survivalRate < 0.5) {
      pacingIssues.push(`Survival rate too low: ${(survivalRate * 100).toFixed(1)}%`);
    }
    if (avgTTK > 60) {
      pacingIssues.push(`Average TTK too high: ${avgTTK.toFixed(1)}s`);
    }
    // Detect dominant strategies: we can't vary strategies here, but we can note if certain waves are too hard.
    // For now, we'll just report if any run had damageTaken > player health.
    const maxDamage = config.player.health;
    const highDamageRuns = results.filter(r => r.damageTaken > maxDamage * 0.8).length;
    if (highDamageRuns / totalRuns > 0.3) {
      pacingIssues.push(`High damage runs: ${(highDamageRuns / totalRuns * 100).toFixed(1)}% of runs took >80% max health damage`);
    }
    const dominantStrategies: string[] = [];
    // Since we have a fixed AI, we can't detect strategies. But we can note if the player config is too strong/weak.
    // We'll just add a placeholder.
    if (survivalRate > 0.95) {
      dominantStrategies.push('Player config appears dominant (survival rate >95%)');
    }
    if (survivalRate < 0.2) {
      dominantStrategies.push('Enemy config appears dominant (survival rate <20%)');
    }
    const summary = `Survival rate: ${(survivalRate*100).toFixed(1)}%, Avg TTK: ${avgTTK.toFixed(1)}s, Outliers: ${ttkOutliers.length}`;
    return {
      dominantStrategies,
      ttkOutliers,
      pacingIssues,
      summary,
    };
  }

  private stdDev(values: number[]): number {
    const avg = values.reduce((a,b)=>a+b,0)/values.length;
    const variance = values.reduce((a,b)=>a+Math.pow(b-avg,2),0)/values.length;
    return Math.sqrt(variance);
  }
}