import { simulateCombat, runMonteCarlo, EntityStats } from '../src/combatSimulator';
import { analyzeBalance, ConfigEntry } from '../src/balanceAnalyzer';

describe('Combat Simulator', () => {
  const player: EntityStats = {
    health: 100,
    damage: 10,
    fireRate: 2,
    accuracy: 0.8,
    criticalChance: 0.1,
    criticalMultiplier: 2,
  };
  const enemy: EntityStats = {
    health: 50,
    damage: 5,
    fireRate: 1,
    accuracy: 0.5,
    criticalChance: 0.05,
    criticalMultiplier: 1.5,
  };

  test('simulateCombat returns a valid result', () => {
    const result = simulateCombat(player, enemy, { seed: 42 });
    expect(result).toHaveProperty('winner');
    expect(['player', 'enemy', 'draw']).toContain(result.winner);
    expect(result.timeToKill).toBeGreaterThan(0);
  });

  test('runMonteCarlo aggregates results', () => {
    const result = runMonteCarlo(player, enemy, 100, { seed: 123 });
    expect(result.iterations).toBe(100);
    expect(result.playerWinRate).toBeGreaterThanOrEqual(0);
    expect(result.playerWinRate).toBeLessThanOrEqual(1);
    expect(result.averageTimeToKill).toBeGreaterThan(0);
  });
});

describe('Balance Analyzer', () => {
  const basePlayer: EntityStats = {
    health: 100,
    damage: 10,
    fireRate: 2,
    accuracy: 0.8,
    criticalChance: 0.1,
    criticalMultiplier: 2,
  };
  const weakEnemy: EntityStats = {
    health: 30,
    damage: 2,
    fireRate: 0.5,
    accuracy: 0.3,
    criticalChance: 0,
    criticalMultiplier: 1,
  };
  const strongEnemy: EntityStats = {
    health: 200,
    damage: 20,
    fireRate: 3,
    accuracy: 0.9,
    criticalChance: 0.2,
    criticalMultiplier: 2,
  };

  test('detects dominant strategy when one config always wins', () => {
    const configs: ConfigEntry[] = [
      { name: 'weak', player: basePlayer, enemy: weakEnemy },
      { name: 'strong', player: basePlayer, enemy: strongEnemy },
    ];
    const report = analyzeBalance(configs, { iterations: 200, dominanceThreshold: 0.8 });
    expect(report.issues.some(i => i.type === 'dominant_strategy')).toBe(true);
  });

  test('detects TTK outlier', () => {
    const configs: ConfigEntry[] = [
      { name: 'fast', player: { ...basePlayer, damage: 100 }, enemy: weakEnemy },
    ];
    const report = analyzeBalance(configs, { iterations: 100, ttkTarget: { min: 2, max: 10 } });
    expect(report.issues.some(i => i.type === 'ttk_outlier')).toBe(true);
  });
});