/**
 * Tests for the enemy waves system. Run with a lightweight harness:
 *   node tests/enemy_waves.test.js
 * Uses a minimal Phaser-free harness: the spawner is exercised through its
 * pure logic (config validation, difficulty scaling, overlap checks).
 */
import { validateWaveConfig, validateWaveTable } from '../systems/enemy_waves/schema.js';
import { WAVE_CONSTANTS, scaleWave } from '../systems/enemy_waves/constants.js';
import { WaveSpawner } from '../systems/enemy_waves/wave_spawner.js';
import { EnemyWavesSystem } from '../systems/enemy_waves/index.js';

let passed = 0;
let failed = 0;
function assert(cond, msg) {
  if (cond) { passed++; }
  else { failed++; console.error('FAIL:', msg); }
}

// --- schema validation ---
const goodWave = { wave: 1, entries: [{ type: 'fighter', count: 5 }], spawnIntervalMs: 800 };
assert(validateWaveConfig(goodWave).valid === true, 'valid wave config accepted');

const badType = { wave: 1, entries: [{ type: 'dragon', count: 5 }] };
assert(validateWaveConfig(badType).valid === false, 'invalid enemy type rejected');

const badCount = { wave: 1, entries: [{ type: 'scout', count: 0 }] };
assert(validateWaveConfig(badCount).valid === false, 'count < 1 rejected');

const noEntries = { wave: 1, entries: [] };
assert(validateWaveConfig(noEntries).valid === false, 'empty entries rejected');

const badWaveNum = { wave: -3, entries: [{ type: 'scout', count: 2 }] };
assert(validateWaveConfig(badWaveNum).valid === false, 'negative wave number rejected');

const notObject = 'nope';
assert(validateWaveConfig(notObject).valid === false, 'non-object config rejected');

const table = [goodWave, { wave: 2, entries: [{ type: 'meteor_big', count: 3 }] }];
assert(validateWaveTable(table).valid === true, 'valid wave table accepted');
assert(validateWaveTable([goodWave, badType]).valid === false, 'table with bad wave rejected');

// --- difficulty scaling ---
assert(scaleWave(1).count >= 1, 'scaled wave has at least base count');
assert(scaleWave(5).count > scaleWave(1).count, 'later waves spawn more enemies');
assert(scaleWave(10).speed >= scaleWave(1).speed, 'later waves are not slower');
assert(WAVE_CONSTANTS.MAX_WAVE_COUNT > 0, 'constants define a max wave count');
assert(scaleWave(1).spawnIntervalMs >= WAVE_CONSTANTS.MIN_SPAWN_INTERVAL_MS, 'spawn interval respects minimum');

// --- spawner logic ---
const spawner = new WaveSpawner();
assert(spawner.loadWave(goodWave) === true, 'spawner accepts valid wave');
assert(spawner.loadWave(badType) === false, 'spawner rejects invalid wave');
assert(spawner.pendingCount === 5, 'spawner counts pending enemies');
assert(spawner.isComplete === false, 'spawner not complete while enemies pending');

let spawnedTypes = [];
for (let i = 0; i < 20; i++) {
  const t = spawner.tick(800);
  if (t !== null) spawnedTypes.push(t);
}
assert(spawnedTypes.length === 5, 'spawner emits exactly the configured count');
assert(spawnedTypes.every((t) => t === 'fighter'), 'spawner emits the configured type');
assert(spawner.isComplete === true, 'spawner completes after all enemies spawn');
assert(spawner.tick(800) === null, 'completed spawner emits nothing');

// --- system orchestration ---
const system = new EnemyWavesSystem();
assert(system.loadTable(table) === true, 'system accepts valid table');
assert(system.loadTable([badType]) === false, 'system rejects invalid table');
assert(system.startNextWave() === true, 'system starts first wave');
assert(system.progress.wave === 1, 'system tracks current wave');
const spawned = system.update(2000);
assert(spawned.length >= 1, 'system update spawns enemies');
assert(system.maxWaves === WAVE_CONSTANTS.MAX_WAVE_COUNT, 'system exposes max waves');
assert(system.preview(3).count > system.preview(1).count, 'system preview scales difficulty');

console.log(`enemy_waves tests: ${passed} passed, ${failed} failed`);
if (failed > 0) {
  process.exit(1);
}