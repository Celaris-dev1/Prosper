import { CombatSimulator, SimulationConfig } from './combat_simulator';
import { BalanceAnalyzer } from './balance_analyzer';

function assert(condition: boolean, message: string): void {
  if (!condition) throw new Error(message);
}

// Test 1: Deterministic simulation with seed
const sim = new CombatSimulator(12345);
const config: SimulationConfig = {
  attacker: {
    name: 'Warden',
    stats: { health: 100, attack: 15, defense: 10, speed: 2, critChance: 0.2, critMultiplier: 1.5, dodgeChance: 0.1 },
  },
  defender: {
    name: 'Goblin',
    stats: { health: 50, attack: 8, defense: 5, speed: 1.5, critChance: 0.1, critMultiplier: 1.2, dodgeChance: 0.05 },
  },
  iterations: 100,
  seed: 12345,
};
const results1 = sim.simulate(config);
const results2 = sim.simulate(config);
assert(results1.length === 100, 'Should produce 100 results');
assert(JSON.stringify(results1) === JSON.stringify(results2), 'Seeded simulation should be deterministic');

// Test 2: Damage calculation sanity (no negative damage)
for (const r of results1) {
  assert(r.damageDealt >= 0, 'Damage dealt cannot be negative');
  assert(r.damageTaken >= 0, 'Damage taken cannot be negative');
  assert(r.timeToKill > 0, 'TTK must be positive');
}

// Test 3: Win rate is between 0 and 1
const wins = results1.filter(r => r.attackerWins).length;
const winRate = wins / results1.length;
assert(winRate >= 0 && winRate <= 1, 'Win rate must be in [0,1]');

// Test 4: BalanceAnalyzer produces a report
const analyzer = new BalanceAnalyzer();
const report = analyzer.analyze([results1], [config]);
assert(report.summary.length > 0, 'Summary should not be empty');
assert(Array.isArray(report.dominantStrategies), 'dominantStrategies should be an array');
assert(Array.isArray(report.ttkOutliers), 'ttkOutliers should be an array');
assert(Array.isArray(report.progressionPacingIssues), 'progressionPacingIssues should be an array');

// Test 5: Invalid config throws
let threw = false;
try {
  sim.simulate({ ...config, iterations: 0 });
} catch (e) {
  threw = true;
}
assert(threw, 'Should throw on invalid iterations');

console.log('All tests passed.');