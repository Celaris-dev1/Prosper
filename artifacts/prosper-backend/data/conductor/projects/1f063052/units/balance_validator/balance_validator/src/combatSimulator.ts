export interface EntityStats {
  health: number;
  damage: number;
  fireRate: number; // shots per second
  accuracy: number; // 0-1 chance to hit
  criticalChance: number; // 0-1
  criticalMultiplier: number; // e.g., 2 for double damage
}

export interface CombatOptions {
  seed?: number;
  maxDuration?: number; // seconds, if combat exceeds, draw?
}

export interface CombatResult {
  winner: 'player' | 'enemy' | 'draw';
  timeToKill: number; // seconds
  playerDamageDealt: number;
  enemyDamageDealt: number;
  playerHealthRemaining: number;
  enemyHealthRemaining: number;
}

export class Random {
  private state: number;
  constructor(seed: number) {
    this.state = seed >>> 0;
  }
  next(): number {
    // LCG
    this.state = (this.state * 1664525 + 1013904223) >>> 0;
    return this.state / 4294967296;
  }
  range(min: number, max: number): number {
    return min + (max - min) * this.next();
  }
  chance(p: number): boolean {
    return this.next() < p;
  }
}

export function simulateCombat(
  player: EntityStats,
  enemy: EntityStats,
  options: CombatOptions = {}
): CombatResult {
  const seed = options.seed ?? 12345;
  const rng = new Random(seed);
  const maxDuration = options.maxDuration ?? 60;

  let playerHealth = player.health;
  let enemyHealth = enemy.health;
  let time = 0;
  let playerDamageDealt = 0;
  let enemyDamageDealt = 0;

  // Simulate in discrete time steps (e.g., 1/60 second)
  const dt = 1 / 60;
  const maxSteps = Math.ceil(maxDuration / dt);

  for (let step = 0; step < maxSteps; step++) {
    time += dt;

    // Player fires
    if (rng.chance(player.fireRate * dt)) {
      if (rng.chance(player.accuracy)) {
        let dmg = player.damage;
        if (rng.chance(player.criticalChance)) {
          dmg *= player.criticalMultiplier;
        }
        enemyHealth -= dmg;
        playerDamageDealt += dmg;
      }
    }

    // Enemy fires
    if (rng.chance(enemy.fireRate * dt)) {
      if (rng.chance(enemy.accuracy)) {
        let dmg = enemy.damage;
        if (rng.chance(enemy.criticalChance)) {
          dmg *= enemy.criticalMultiplier;
        }
        playerHealth -= dmg;
        enemyDamageDealt += dmg;
      }
    }

    if (playerHealth <= 0 || enemyHealth <= 0) {
      break;
    }
  }

  let winner: CombatResult['winner'] = 'draw';
  if (playerHealth <= 0 && enemyHealth <= 0) winner = 'draw';
  else if (playerHealth <= 0) winner = 'enemy';
  else if (enemyHealth <= 0) winner = 'player';
  else winner = 'draw'; // timeout

  return {
    winner,
    timeToKill: time,
    playerDamageDealt,
    enemyDamageDealt,
    playerHealthRemaining: Math.max(0, playerHealth),
    enemyHealthRemaining: Math.max(0, enemyHealth),
  };
}

export interface MonteCarloResult {
  iterations: number;
  playerWinRate: number;
  enemyWinRate: number;
  drawRate: number;
  averageTimeToKill: number;
  medianTimeToKill: number;
  ttkPercentiles: { p10: number; p50: number; p90: number };
  averagePlayerHealthRemaining: number;
  averageEnemyHealthRemaining: number;
}

export function runMonteCarlo(
  player: EntityStats,
  enemy: EntityStats,
  iterations: number,
  options: CombatOptions = {}
): MonteCarloResult {
  const results: CombatResult[] = [];
  for (let i = 0; i < iterations; i++) {
    const seed = (options.seed ?? 12345) + i;
    results.push(simulateCombat(player, enemy, { ...options, seed }));
  }

  const playerWins = results.filter(r => r.winner === 'player').length;
  const enemyWins = results.filter(r => r.winner === 'enemy').length;
  const draws = results.filter(r => r.winner === 'draw').length;

  const ttkValues = results.map(r => r.timeToKill).sort((a, b) => a - b);
  const avgTTK = ttkValues.reduce((a, b) => a + b, 0) / ttkValues.length;
  const medianTTK = ttkValues[Math.floor(ttkValues.length / 2)];
  const p10 = ttkValues[Math.floor(ttkValues.length * 0.1)];
  const p90 = ttkValues[Math.floor(ttkValues.length * 0.9)];

  const avgPlayerHealth = results.reduce((a, r) => a + r.playerHealthRemaining, 0) / results.length;
  const avgEnemyHealth = results.reduce((a, r) => a + r.enemyHealthRemaining, 0) / results.length;

  return {
    iterations,
    playerWinRate: playerWins / iterations,
    enemyWinRate: enemyWins / iterations,
    drawRate: draws / iterations,
    averageTimeToKill: avgTTK,
    medianTimeToKill: medianTTK,
    ttkPercentiles: { p10, p50: medianTTK, p90 },
    averagePlayerHealthRemaining: avgPlayerHealth,
    averageEnemyHealthRemaining: avgEnemyHealth,
  };
}