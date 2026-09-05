import { BalanceValidator, BalanceValidatorConfig } from './balance_validator';
import { CombatantConfig } from './simulation';

describe('BalanceValidator', () => {
  const player: CombatantConfig = {
    id: 'player',
    health: 100,
    damage: 10,
    fireRate: 2,
    accuracy: 0.8
  };

  const weakEnemy: CombatantConfig = {
    id: 'weak',
    health: 50,
    damage: 5,
    fireRate: 1,
    accuracy: 0.5
  };

  const strongEnemy: CombatantConfig = {
    id: 'strong',
    health: 200,
    damage: 20,
    fireRate: 3,
    accuracy: 0.9
  };

  it('should detect dominant strategy against weak enemy', () => {
    const config: BalanceValidatorConfig = {
      player,
      enemies: [weakEnemy],
      simulationsPerMatchup: 100,
      maxTimeSeconds: 30,
      dominantStrategyWinRate: 0.8
    };
    const validator = new BalanceValidator(config);
    const report = validator.validate();
    expect(report.matchups[0].winRate).toBeGreaterThan(0.8);
    expect(report.matchups[0].dominantStrategy).toBe(true);
  });

  it('should not flag dominant strategy against strong enemy', () => {
    const config: BalanceValidatorConfig = {
      player,
      enemies: [strongEnemy],
      simulationsPerMatchup: 100,
      maxTimeSeconds: 30,
      dominantStrategyWinRate: 0.8
    };
    const validator = new BalanceValidator(config);
    const report = validator.validate();
    expect(report.matchups[0].winRate).toBeLessThan(0.8);
    expect(report.matchups[0].dominantStrategy).toBe(false);
  });

  it('should detect pacing issues with outliers', () => {
    const erraticEnemy: CombatantConfig = {
      id: 'erratic',
      health: 100,
      damage: 10,
      fireRate: 1,
      accuracy: 0.1
    };
    const config: BalanceValidatorConfig = {
      player,
      enemies: [erraticEnemy],
      simulationsPerMatchup: 200,
      maxTimeSeconds: 30,
      ttkOutlierThreshold: 1.5
    };
    const validator = new BalanceValidator(config);
    const report = validator.validate();
    expect(report.matchups[0].pacingIssue).toBe(true);
  });
});