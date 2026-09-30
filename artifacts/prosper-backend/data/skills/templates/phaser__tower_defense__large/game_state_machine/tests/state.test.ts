import { GameState, resolveTerminalRequest, isGameState, STATE_SCHEMA } from '../systems/state/schema';
import { StateEventBus } from '../systems/state/events';
import { ResetManager, Resettable } from '../systems/state/reset_manager';

let passed = 0;
let failed = 0;

function assert(cond: boolean, msg: string): void {
  if (cond) {
    passed += 1;
  } else {
    failed += 1;
    console.error(`FAIL: ${msg}`);
  }
}

function test(name: string, fn: () => void): void {
  try {
    fn();
  } catch (err) {
    failed += 1;
    console.error(`FAIL (threw): ${name}: ${String(err)}`);
  }
}

// --- schema ---
test('isGameState accepts valid states and rejects junk', () => {
  assert(isGameState('playing'), 'playing is a state');
  assert(isGameState('menu'), 'menu is a state');
  assert(!isGameState('nonsense'), 'nonsense rejected');
  assert(!isGameState(42), 'number rejected');
  assert(!isGameState(null), 'null rejected');
});

test('defeat wins deterministically over victory on the same frame', () => {
  assert(resolveTerminalRequest(true, true) === GameState.Defeat, 'defeat beats victory');
  assert(resolveTerminalRequest(true, false) === GameState.Victory, 'victory alone');
  assert(resolveTerminalRequest(false, true) === GameState.Defeat, 'defeat alone');
  assert(resolveTerminalRequest(false, false) === null, 'no terminal request');
});

test('paused freezes simulation but keeps HUD interactive', () => {
  const paused = STATE_SCHEMA[GameState.Paused];
  assert(paused.simulationActive === false, 'paused: no simulation');
  assert(paused.hudInteractive === true, 'paused: HUD interactive');
  assert(paused.terminal === false, 'paused: not terminal');
  assert(STATE_SCHEMA[GameState.Playing].simulationActive === true, 'playing simulates');
  assert(STATE_SCHEMA[GameState.Defeat].terminal === true, 'defeat terminal');
  assert(STATE_SCHEMA[GameState.Victory].terminal === true, 'victory terminal');
});

// --- events ---
test('event bus emits to subscribers and supports off', () => {
  const bus = new StateEventBus();
  let hits = 0;
  const l = () => { hits += 1; };
  bus.on('pause_toggled', l);
  bus.emit('pause_toggled', { paused: true });
  bus.emit('pause_toggled', { paused: false });
  assert(hits === 2, 'listener called twice');
  bus.off('pause_toggled', l);
  bus.emit('pause_toggled', { paused: true });
  assert(hits === 2, 'listener removed');
  assert(bus.listenerCount('pause_toggled') === 0, 'count zero after off');
});

test('throwing listener is isolated and logged', () => {
  const bus = new StateEventBus();
  let good = 0;
  bus.on('restart', () => { throw new Error('boom'); });
  bus.on('restart', () => { good += 1; });
  bus.emit('restart', {});
  assert(good === 1, 'good listener still ran');
  assert(bus.recentLog().length === 1, 'failure logged');
});

test('once listeners fire exactly once', () => {
  const bus = new StateEventBus();
  let n = 0;
  bus.once('defeat', () => { n += 1; });
  bus.emit('defeat', { score: 10, reason: 'breach' });
  bus.emit('defeat', { score: 10, reason: 'breach' });
  assert(n === 1, 'once fired once');
});

// --- reset manager ---
test('resetAll resets every subsystem in order and reports success', () => {
  const bus = new StateEventBus();
  const mgr = new ResetManager(bus);
  const order: string[] = [];
  const mk = (name: string): Resettable => ({ name, reset: () => { order.push(name); } });
  mgr.register(mk('waves'));
  mgr.register(mk('enemies'));
  mgr.register(mk('projectiles'));
  let restartSeen = 0;
  bus.on('restart', () => { restartSeen += 1; });
  const report = mgr.resetAll();
  assert(report.restarted === true, 'report success');
  assert(report.resetCount === 3, 'three subsystems reset');
  assert(report.failures.length === 0, 'no failures');
  assert(order.join(',') === 'waves,enemies,projectiles', 'registration order kept');
  assert(restartSeen === 1, 'restart event emitted');
});

test('a failing subsystem does not block the others', () => {
  const mgr = new ResetManager();
  let secondReset = false;
  mgr.register({ name: 'broken', reset: () => { throw new Error('nope'); } });
  mgr.register({ name: 'ok', reset: () => { secondReset = true; } });
  const report = mgr.resetAll();
  assert(report.restarted === false, 'report flags failure');
  assert(secondReset === true, 'later subsystem still reset');
  assert(report.failures.length === 1 && report.failures[0].startsWith('broken:'), 'failure recorded with name');
});

test('register is idempotent by name and unregister works', () => {
  const mgr = new ResetManager();
  let a = 0;
  let b = 0;
  mgr.register({ name: 'eco', reset: () => { a += 1; } });
  mgr.register({ name: 'eco', reset: () => { b += 1; } });
  assert(mgr.registeredNames().length === 1, 'duplicate name replaced');
  mgr.resetAll();
  assert(a === 0 && b === 1, 'only latest registration runs');
  mgr.unregister('eco');
  assert(mgr.registeredNames().length === 0, 'unregistered');
});

test('restartRun resets everything and returns Menu state', () => {
  const mgr = new ResetManager();
  let reset = false;
  mgr.register({ name: 'all', reset: () => { reset = true; } });
  const state = mgr.restartRun();
  assert(reset === true, 'subsystem reset');
  assert(state === GameState.Menu, 'returns Menu');
});

export default function stateTests(): void {
  console.log(`state tests: ${passed} passed, ${failed} failed`);
  if (failed > 0) throw new Error(`${failed} state test(s) failed`);
}

stateTests();