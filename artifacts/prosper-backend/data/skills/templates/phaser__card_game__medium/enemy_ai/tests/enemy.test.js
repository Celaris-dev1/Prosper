/**
 * Tests for the enemy_ai unit. Run with: node --experimental-strip-types tests/enemy.test.js
 * (or via ts-node/tsx). Uses a tiny assertion harness — no external deps.
 */

import {
  IntentPicker,
  SeededRng,
  BASIC_ATTACK_FALLBACK,
  validateIntentEntry,
} from '../src/systems/enemy/IntentPicker.ts';
import { EnemyFactory, ENEMY_DEFINITIONS, scaleForBattleIndex } from '../src/systems/enemy/EnemyFactory.ts';
import { BossPatterns, BOSS_DEFINITION } from '../src/systems/enemy/BossPatterns.ts';
import { EnemyAI } from '../src/systems/enemy/EnemyAI.ts';

let passed = 0;
let failed = 0;

function assert(cond, message) {
  if (cond) {
    passed += 1;
  } else {
    failed += 1;
    console.error(`FAIL: ${message}`);
  }
}

function assertEqual(actual, expected, message) {
  assert(
    JSON.stringify(actual) === JSON.stringify(expected),
    `${message} (expected ${JSON.stringify(expected)}, got ${JSON.stringify(actual)})`
  );
}

// --- IntentPicker ---

const rng = new SeededRng(42);
const picker = new IntentPicker(rng);
const picked = picker.pick(ENEMY_DEFINITIONS.crypt_rat.pattern);
assert(['attack', 'block'].includes(picked.kind), 'picker returns a kind from the pattern');
assert(typeof picked.value === 'number', 'picked intent has numeric value');
assert(typeof picked.label === 'string' && picked.label.length > 0, 'picked intent has a label');
assert(picked.isFallback === false, 'valid pattern pick is not a fallback');

const badPick = picker.pick([]);
assertEqual(badPick.kind, BASIC_ATTACK_FALLBACK.kind, 'empty pattern falls back to attack');
assert(badPick.isFallback === true, 'empty pattern pick is flagged as fallback');
assert(picker.getWarnings().length > 0, 'empty pattern records a warning');

const entry = validateIntentEntry({ kind: 'attack', weight: 2, value: 3, label: 'X' });
assertEqual(entry, { kind: 'attack', weight: 2, value: 3, label: 'X' }, 'valid entry normalizes');
assert(validateIntentEntry({ kind: 'attack', weight: -1, value: 3 }) === null, 'negative weight rejected');

// Determinism: same seed, same sequence.
const r1 = new SeededRng(7);
const r2 = new SeededRng(7);
assertEqual(r1.next(), r2.next(), 'SeededRng is deterministic');

// --- EnemyFactory ---

const factory = new EnemyFactory();
const rat = factory.create('crypt_rat', 0);
assertEqual(rat.name, 'Crypt Rat', 'factory builds crypt rat by id');
assertEqual(rat.hp, rat.maxHp, 'enemy starts at full HP');
assert(rat.isBoss === false, 'crypt rat is not a boss');

const scaled = factory.create('crypt_rat', 5);
assert(scaled.maxHp > rat.maxHp, 'battle index scaling increases HP');
assertEqual(scaleForBattleIndex(0), 1, 'battle 0 has scale 1');
assert(scaleForBattleIndex(100) <= 2, 'scale capped at 2');

const malformed = factory.create({ id: 'x', name: 5, maxHp: -1, baseAttack: 0, pattern: [] }, 0);
assertEqual(malformed.name, 'Crypt Rat', 'malformed definition falls back to crypt rat');
assert(factory.getWarnings().length > 0, 'malformed definition records a warning');

const forBattle = factory.createForBattle(1);
assertEqual(forBattle.id, 'bone_archer', 'createForBattle picks roster by index');

// --- BossPatterns ---

const bossPatterns = new BossPatterns();
const phases = bossPatterns.validateBoss(BOSS_DEFINITION);
assertEqual(phases.length, 3, 'boss has 3 valid phases');

const phase1 = bossPatterns.activePhase(BOSS_DEFINITION, 1.0);
assertEqual(phase1.name, 'Awakening', 'full HP is Awakening phase');
const phase2 = bossPatterns.activePhase(BOSS_DEFINITION, 0.5);
assertEqual(phase2.name, 'Fury', 'half HP is Fury phase');
const phase3 = bossPatterns.activePhase(BOSS_DEFINITION, 0.1);
assertEqual(phase3.name, 'Last Stand', 'low HP is Last Stand phase');
assert(bossPatterns.activePhase({ id: 'bad', name: 'Bad', maxHp: 1, phases: [] }, 1) === null, 'no-phase boss yields null');

// --- EnemyAI ---

const ai = new EnemyAI(new SeededRng(1234));
const enemy = ai.createEnemy(ENEMY_DEFINITIONS.wraith, 0);
const telegraphed = ai.telegraphNextIntent(enemy);
assertEqual(enemy.telegraphedIntent, telegraphed, 'telegraph stored on enemy instance');
const result = ai.resolveTurn(enemy);
assert(result.mismatch === false, 'resolved action matches telegraph');
assertEqual(result.action.kind, telegraphed.kind, 'resolved kind equals telegraphed kind');
assertEqual(result.action.value, telegraphed.value, 'resolved value equals telegraphed value');
assertEqual(result.action.label, telegraphed.label, 'resolved label equals telegraphed label');

const turn = ai.takeTurn(enemy);
assert(turn.mismatch === false, 'takeTurn keeps telegraph/resolve consistent');
assert(ai.getTurnCount() === 2, 'turn counter advances');

const battleEnemy = ai.createEnemyForBattle(2);
assertEqual(battleEnemy.id, 'grave_slime', 'createEnemyForBattle picks by index');

console.log(`\n${passed} passed, ${failed} failed`);
if (failed > 0) {
  process.exit(1);
}