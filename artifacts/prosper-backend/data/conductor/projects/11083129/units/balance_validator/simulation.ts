import { CombatResult, SimulationConfig, CombatantConfig, CharacterStats, Ability } from './types';

/**
 * Deterministic seeded RNG (mulberry32).
 */
function mulberry32(seed: number): () => number {
  let a = seed >>> 0;
  return function () {
    a |= 0;
    a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/**
 * Simulates a single fight between player and enemy.
 * Uses a tick-based system where each combatant attacks based on speed.
 */
function simulateFight(player: CombatantConfig, enemy: CombatantConfig, rng: () => number): CombatResult {
  const playerStats = { ...player.stats };
  const enemyStats = { ...enemy.stats };

  // Track ability cooldowns (seconds remaining)
  const playerAbilityCooldowns = new Map<string, number>();
  const enemyAbilityCooldowns = new Map<string, number>();

  // Initialize cooldowns to 0 (ready)
  if (player.abilities) {
    for (const ability of player.abilities) {
      playerAbilityCooldowns.set(ability.name, 0);
    }
  }
  if (enemy.abilities) {
    for (const ability of enemy.abilities) {
      enemyAbilityCooldowns.set(ability.name, 0);
    }
  }

  let time = 0;
  const maxTime = 120; // safety cap (seconds)

  // Attack timers (seconds until next attack)
  let playerNextAttack = 1 / playerStats.speed;
  let enemyNextAttack = 1 / enemyStats.speed;

  while (time < maxTime) {
    // Advance time to the next attack event
    const nextEventTime = Math.min(playerNextAttack, enemyNextAttack);
    time += nextEventTime;
    playerNextAttack -= nextEventTime;
    enemyNextAttack -= nextEventTime;

    // Reduce ability cooldowns
    for (const [name, cd] of playerAbilityCooldowns) {
      playerAbilityCooldowns.set(name, Math.max(0, cd - nextEventTime));
    }
    for (const [name, cd] of enemyAbilityCooldowns) {
      enemyAbilityCooldowns.set(name, Math.max(0, cd - nextEventTime));
    }

    // Player attacks
    if (playerNextAttack <= 0) {
      const damage = computeDamage(playerStats, enemyStats, rng, player.abilities, playerAbilityCooldowns);
      enemyStats.health -= damage;
      playerNextAttack = 1 / playerStats.speed;
      if (enemyStats.health <= 0) {
        return {
          winner: 'player',
          ttk: time,
          playerHealthRemaining: playerStats.health,
          enemyHealthRemaining: 0,
        };
      }
    }

    // Enemy attacks
    if (enemyNextAttack <= 0) {
      const damage = computeDamage(enemyStats, playerStats, rng, enemy.abilities, enemyAbilityCooldowns);
      playerStats.health -= damage;
      enemyNextAttack = 1 / enemyStats.speed;
      if (playerStats.health <= 0) {
        return {
          winner: 'enemy',
          ttk: time,
          playerHealthRemaining: 0,
          enemyHealthRemaining: enemyStats.health,
        };
      }
    }
  }

  // Timeout: decide by remaining health
  if (playerStats.health > enemyStats.health) {
    return {
      winner: 'player',
      ttk: maxTime,
      playerHealthRemaining: playerStats.health,
      enemyHealthRemaining: enemyStats.health,
    };
  } else {
    return {
      winner: 'enemy',
      ttk: maxTime,
      playerHealthRemaining: playerStats.health,
      enemyHealthRemaining: enemyStats.health,
    };
  }
}

/**
 * Computes damage dealt by attacker to defender, considering crit, dodge, and abilities.
 */
function computeDamage(
  attacker: CharacterStats,
  defender: CharacterStats,
  rng: () => number,
  abilities?: Ability[],
  cooldowns?: Map<string, number>
): number {
  // Dodge check
  if (rng() < defender.dodgeChance) {
    return 0;
  }

  let damageMultiplier = 1;
  // Use an ability if available (first one off cooldown)
  if (abilities && cooldowns) {
    for (const ability of abilities) {
      if (cooldowns.get(ability.name) === 0) {
        damageMultiplier = ability.damageMultiplier;
        cooldowns.set(ability.name, ability.cooldown);
        break;
      }
    }
  }

  let baseDamage = attacker.attack * damageMultiplier - defender.defense;
  if (baseDamage < 1) baseDamage = 1; // minimum damage

  // Crit roll
  if (rng() < attacker.critChance) {
    baseDamage *= attacker.critMultiplier;
  }

  return Math.floor(baseDamage);
}

/**
 * Runs a Monte Carlo simulation of the given combat configuration.
 * Returns an array of CombatResult objects.
 */
export function runMonteCarlo(config: SimulationConfig): CombatResult[] {
  const rng = mulberry32(config.seed ?? Date.now());
  const results: CombatResult[] = [];

  for (let i = 0; i < config.iterations; i++) {
    results.push(simulateFight(config.player, config.enemy, rng));
  }

  return results;
}