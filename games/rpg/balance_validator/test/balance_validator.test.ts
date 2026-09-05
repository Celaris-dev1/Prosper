import { CombatSimulator } from '../src/simulation';
import { SimulationConfig } from '../src/types';

function assert(condition: boolean, message: string): void {
  if (!condition) throw new Error(message);
}

const basePlayer = {
  health: 100,
  attack: 15,
  defense: 5,
  speed: 10,
  critChance: 0.1,
  missChance: 0.05
};

const baseEnemy = {
  name: 'Slime',
  health: 50,
  attack: 8,
  defense: 2,
  speed: 5,
  critChance: 0.05,
  missChance: 0.1
};

const config: SimulationConfig = {
  player: basePlayer,
  enemy: baseEnemy,
  trials: 1000,
  seed: 42
};

const sim = new CombatSimulator(42);
const result = sim.runSimulation(config);

assert(result.winRate >= 0 && result.winRate <= 1, 'winRate out of range');
assert(result.averageTtk > 0, 'averageTtk should be positive');
assert(result.averagePlayerHealthRemaining >= 0, 'health remaining cannot be negative');
assert(result.averageDamageTaken >= 0, 'damage taken cannot be negative');

// Determinism check
const sim2 = new CombatSimulator(42);
const result2 = sim2.runSimulation(config);
assert(result.winRate === result2.winRate, 'results should be deterministic with same seed');

// Invalid config should throw
let threw = false;
try {
  sim.runSimulation({ ...config, trials: 0 });
} catch (e) {
  threw = true;
}
assert(threw, 'trials=0 should throw');

console.log('All balance validator tests passed.');