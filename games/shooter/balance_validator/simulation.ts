export interface CombatantConfig {
  id: string;
  health: number;
  damage: number;
  fireRate: number; // shots per second
  accuracy: number; // 0-1
  dodge?: number; // 0-1 chance to avoid hit
}

export interface SimulationConfig {
  player: CombatantConfig;
  enemy: CombatantConfig;
  simulations: number;
  maxTimeSeconds: number;
}

export interface SimulationResult {
  winner: 'player' | 'enemy' | 'draw';
  ttk: number;
  playerHealthRemaining: number;
  enemyHealthRemaining: number;
}

interface CombatantState {
  config: CombatantConfig;
  health: number;
  nextFireTime: number;
}

function createState(config: CombatantConfig): CombatantState {
  return {
    config,
    health: config.health,
    nextFireTime: 0
  };
}

function fire(state: CombatantState, target: CombatantState, time: number): boolean {
  if (time < state.nextFireTime) return false;
  state.nextFireTime = time + 1 / state.config.fireRate;
  if (Math.random() < state.config.accuracy) {
    const dodge = target.config.dodge || 0;
    if (Math.random() >= dodge) {
      target.health -= state.config.damage;
      return true;
    }
  }
  return false;
}

export function runSimulation(config: SimulationConfig): SimulationResult {
  const player = createState(config.player);
  const enemy = createState(config.enemy);
  const dt = 0.01; // 10ms steps
  let time = 0;
  while (time < config.maxTimeSeconds) {
    fire(player, enemy, time);
    if (enemy.health <= 0) {
      return {
        winner: 'player',
        ttk: time,
        playerHealthRemaining: player.health,
        enemyHealthRemaining: 0
      };
    }
    fire(enemy, player, time);
    if (player.health <= 0) {
      return {
        winner: 'enemy',
        ttk: time,
        playerHealthRemaining: 0,
        enemyHealthRemaining: enemy.health
      };
    }
    time += dt;
  }
  return {
    winner: 'draw',
    ttk: config.maxTimeSeconds,
    playerHealthRemaining: player.health,
    enemyHealthRemaining: enemy.health
  };
}

export function runMonteCarlo(config: SimulationConfig): SimulationResult[] {
  const results: SimulationResult[] = [];
  for (let i = 0; i < config.simulations; i++) {
    results.push(runSimulation(config));
  }
  return results;
}