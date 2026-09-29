import {
  PlayerLogic,
  type PlayerAnimationState,
} from '../PlayerController.js';

interface TestResult { name: string; passed: boolean; error?: string; }

function assert(condition: boolean, message: string): void {
  if (!condition) throw new Error(message);
}

function runTest(name: string, fn: () => void): TestResult {
  try {
    fn();
    return { name, passed: true };
  } catch (err) {
    return { name, passed: false, error: err instanceof Error ? err.message : String(err) };
  }
}

const tests: TestResult[] = [];

tests.push(runTest('buildDirection normalizes diagonal input', () => {
  const d = PlayerLogic.buildDirection(true, false, true, false);
  assert(Math.abs(d.length() - 1) < 1e-6, 'diagonal direction must be unit length');
  assert(d.x < 0 && d.y < 0, 'diagonal direction must point up-left');
}));

tests.push(runTest('buildDirection is zero when no keys held', () => {
  const d = PlayerLogic.buildDirection(false, false, false, false);
  assert(d.lengthSq() === 0, 'no input must yield zero vector');
}));

tests.push(runTest('clampToBounds clamps inside range', () => {
  assert(PlayerLogic.clampToBounds(5, 10, 100) === 10, 'below min clamps to min');
  assert(PlayerLogic.clampToBounds(500, 10, 100) === 100, 'above max clamps to max');
  assert(PlayerLogic.clampToBounds(50, 10, 100) === 50, 'in-range value unchanged');
}));

tests.push(runTest('nextAnimationState transitions correctly', () => {
  const s = (c: PlayerAnimationState, m: boolean, f: boolean, du: number, now: number) =>
    PlayerLogic.nextAnimationState(c, m, f, du, now);
  assert(s('idle', false, false, 0, 0) === 'idle', 'no input stays idle');
  assert(s('idle', true, false, 0, 0) === 'moving', 'movement yields moving');
  assert(s('moving', false, true, 0, 0) === 'firing', 'firing overrides moving');
  assert(s('damaged', false, false, 1000, 500) === 'damaged', 'damage persists until expiry');
  assert(s('damaged', false, false, 1000, 1000) === 'idle', 'damage expires to idle');
  assert(s('dead', true, true, 0, 0) === 'dead', 'dead is terminal');
}));

tests.push(runTest('validPositive rejects bad values', () => {
  let threw = false;
  try { PlayerLogic.validPositive(0, 'speed'); } catch { threw = true; }
  assert(threw, 'zero must throw');
  threw = false;
  try { PlayerLogic.validPositive(Number.NaN, 'speed'); } catch { threw = true; }
  assert(threw, 'NaN must throw');
  assert(PlayerLogic.validPositive(42, 'speed') === 42, 'valid value passes through');
}));

const failed = tests.filter((t) => !t.passed);
const report = { total: tests.length, failed: failed.length, tests };
(window as unknown as Record<string, unknown>).__PLAYER_CONTROLLER_TESTS__ = report;
console.log('[player_controller tests]', JSON.stringify(report));
if (failed.length > 0) {
  throw new Error(`player_controller tests failed: ${failed.map((f) => f.name).join(', ')}`);
}