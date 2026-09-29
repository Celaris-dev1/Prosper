import { BalanceValidator } from './validator';
import { BalanceIssue } from './models';
import { CombatSimulator } from './simulator';
import { SimulationConfig, SimulationSummary } from './models';

function run(config: Partial<SimulationConfig> = {}): SimulationSummary {
  const sim = new CombatSimulator(config);
  return sim.run();
}

function expectValidSummary(s: SimulationSummary): void {
  if (!(s.wins >= 0 && s.wins <= s.iterations)) throw new Error('wins out of range');
  if (!(s.timeToKillMs.length >= 0)) throw new Error('ttk array invalid');
  for (const t of s.timeToKillMs) {
    if (!(t >= 0)) throw new Error('negative TTK');
  }
  if (!(s.winRate >= 0 && s.winRate <= 1)) throw new Error('winRate out of range');
}

export function runBalanceValidatorTests(): boolean {
  // 1. Determinism: same seed -> same result.
  const a = run({ iterations: 50, seed: 1234 });
  const b = run({ iterations: 50, seed: 1234 });
  if (a.winRate !== b.winRate) throw new Error('simulator not deterministic for fixed seed');

  // 2. Baseline balance: default config should be roughly fair.
  const base = run({ iterations: 200, seed: 42 });
  expectValidSummary(base);
  if (base.winRate < 0.05 || base.winRate > 0.95) {
    throw new Error('baseline config wildly imbalanced: winRate=' + base.winRate);
  }

  // 3. TTK outliers: absurd player damage should produce a dominant-strategy issue.
  const godMode = run({ iterations: 100, seed: 7, playerDamage: 999, enemyDamage: 0.01 });
  const validator = new BalanceValidator();
  const issues: BalanceIssue[] = validator.validate(godMode);
  if (issues.length === 0) throw new Error('expected issues for god-mode config');
  const hasDominant = issues.some((i) => i.kind === 'dominant_strategy');
  if (!hasDominant) throw new Error('expected dominant_strategy issue for god-mode config');

  // 4. Hopeless config should flag TTK / difficulty issues.
  const hopeless = run({ iterations: 100, seed: 9, playerDamage: 0.05, enemyDamage: 50 });
  const issues2 = validator.validate(hopeless);
  if (issues2.length === 0) throw new Error('expected issues for hopeless config');

  // 5. Pacing: wave scaling should be flagged when it grows too fast.
  const steep = run({ iterations: 100, seed: 11, waveGrowthFactor: 3.5 });
  const issues3 = validator.validate(steep);
  if (!issues3.some((i) => i.kind === 'pacing')) {
    throw new Error('expected pacing issue for steep wave growth');
  }

  // 6. Balanced config should produce few or no issues.
  const fair = run({ iterations: 300, seed: 5, playerDamage: 1, enemyDamage: 1, waveGrowthFactor: 1.15 });
  const issues4 = validator.validate(fair);
  const critical = issues4.filter((i) => i.severity === 'critical');
  if (critical.length > 0) {
    throw new Error('fair config produced critical issues: ' + critical.map((c) => c.message).join('; '));
  }

  // 7. Validator handles edge cases without crashing.
  const empty = validator.validate(run({ iterations: 1, seed: 1 }));
  if (!Array.isArray(empty)) throw new Error('validate must return an array');

  return true;
}

// Self-run when executed directly (Node-style guard).
const maybeMain = typeof require !== 'undefined' ? require.main : undefined;
if (maybeMain && maybeMain === (typeof module !== 'undefined' ? module : undefined)) {
  runBalanceValidatorTests();
}