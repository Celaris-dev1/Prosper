import { CombatantStats, SimulationConfig, TrialResult, SimulationResult } from './types';

export class MonteCarloSimulator {
  simulate(config: SimulationConfig): SimulationResult {
    this.validateConfig(config);
    const timeStep = config.timeStep ?? 0.1;
    const maxDuration = config.maxDuration ?? 60;
    const trials: TrialResult[] = [];
    for (let i = 0; i < config.numTrials; i++) {
      trials.push(this.simulateTrial(config.player, config.enemy, timeStep, maxDuration));
    }
    return this.aggregateResults(config, trials);
  }

  private validateConfig(config: SimulationConfig): void {
    const stats = [config.player, config.enemy];
    for (const s of stats) {
      if (s.health <= 0 || s.damage <= 0 || s.fireRate <= 0 || s.accuracy < 0 || s.accuracy > 1) {
        throw new Error('Invalid combatant stats: health, damage, fireRate must be positive; accuracy must be between 0 and 1.');
      }
    }
    if (config.numTrials <= 0) {
      throw new Error('numTrials must be positive.');
    }
  }

  private simulateTrial(player: CombatantStats, enemy: CombatantStats, timeStep: number, maxDuration: number): TrialResult {
    let playerHealth = player.health;
    let enemyHealth = enemy.health;
    let time = 0;
    let playerNextShot = 0;
    let enemyNextShot = 0;
    while (time < maxDuration && playerHealth > 0 && enemyHealth > 0) {
      if (time >= playerNextShot) {
        if (Math.random() < player.accuracy) {
          enemyHealth -= player.damage;
        }
        playerNextShot = time + 1 / player.fireRate;
      }
      if (time >= enemyNextShot) {
        if (Math.random() < enemy.accuracy) {
          playerHealth -= enemy.damage;
        }
        enemyNextShot = time + 1 / enemy.fireRate;
      }
      time += timeStep;
    }
    const playerWon = enemyHealth <= 0 && playerHealth > 0;
    return {
      playerWon,
      timeToKill: time,
      playerHealthRemaining: Math.max(0, playerHealth),
      enemyHealthRemaining: Math.max(0, enemyHealth),
    };
  }

  private aggregateResults(config: SimulationConfig, trials: TrialResult[]): SimulationResult {
    const wins = trials.filter(t => t.playerWon).length;
    const winRate = wins / trials.length;
    const ttkValues = trials.map(t => t.timeToKill).sort((a, b) => a - b);
    const averageTTK = ttkValues.reduce((a, b) => a + b, 0) / ttkValues.length;
    const medianTTK = ttkValues[Math.floor(ttkValues.length / 2)];
    const p10 = ttkValues[Math.floor(ttkValues.length * 0.1)];
    const p90 = ttkValues[Math.floor(ttkValues.length * 0.9)];
    const playerAvgHealth = trials.reduce((a, t) => a + t.playerHealthRemaining, 0) / trials.length;
    const enemyAvgHealth = trials.reduce((a, t) => a + t.enemyHealthRemaining, 0) / trials.length;
    return {
      config,
      trials,
      winRate,
      averageTTK,
      medianTTK,
      ttkPercentiles: { p10, p90 },
      playerAverageHealthRemaining: playerAvgHealth,
      enemyAverageHealthRemaining: enemyAvgHealth,
    };
  }
}