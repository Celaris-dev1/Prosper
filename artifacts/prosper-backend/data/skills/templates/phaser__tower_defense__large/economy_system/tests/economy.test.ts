/**
 * Economy system tests. Framework-free assertion harness so it runs in any
 * bundler/test-runner the integration pass wires up. Exported as default.
 */
import { GoldLedger } from '../systems/economy/GoldLedger';
import { LivesManager } from '../systems/economy/LivesManager';
import {
  canAfford,
  checkAffordability,
  isBossType,
  killPayoutFor,
  sanitizeAmount,
  sellRefundFor,
} from '../systems/economy/validators';

let passed = 0;
const failures: string[] = [];

function assert(condition: boolean, message: string): void {
  if (condition) {
    passed += 1;
  } else {
    failures.push(message);
  }
}

function assertEqual(actual: unknown, expected: unknown, message: string): void {
  assert(actual === expected, `${message} (expected ${String(expected)}, got ${String(actual)})`);
}

export default function economyTests(): { passed: number; failed: number; failures: string[] } {
  passed = 0;
  failures.length = 0;

  // --- Gold ledger: basic add/spend ---
  const ledger = new GoldLedger(100);
  assertEqual(ledger.getGold(), 100, 'ledger starts with starting gold');

  ledger.addGold(50, 'test-add');
  assertEqual(ledger.getGold(), 150, 'addGold increases balance');

  const spent = ledger.trySpend(60, 'test-spend');
  assert(spent === true, 'trySpend succeeds when funds suffice');
  assertEqual(ledger.getGold(), 90, 'trySpend deducts cost');

  // --- Insufficient funds ---
  const denied = ledger.trySpend(500, 'test-deny');
  assert(denied === false, 'trySpend rejects when funds insufficient');
  assertEqual(ledger.getGold(), 90, 'failed spend leaves balance untouched');

  // --- Negative gold is clamped, never goes below zero ---
  ledger.addGold(-1000, 'test-negative-add');
  assert(ledger.getGold() >= 0, 'gold never goes negative after negative add');

  // --- Simultaneous kill payouts in one frame: sum then mutate once ---
  const before = ledger.getGold();
  const batch = killPayoutFor('enemy_brown') + killPayoutFor('enemy_green') + killPayoutFor('enemy_red');
  ledger.addGold(batch, 'frame-kill-batch');
  assertEqual(ledger.getGold(), before + batch, 'batched kill payouts apply exactly once');

  // --- Boss bonus payout ---
  const bossPayout = killPayoutFor('enemy_boss', true);
  const normalPayout = killPayoutFor('enemy_brown', false);
  assert(bossPayout > normalPayout, 'boss payout exceeds normal payout');
  assert(isBossType('enemy_boss') === true, 'enemy_boss detected as boss type');

  // --- Validators ---
  assertEqual(sanitizeAmount('abc'), 0, 'sanitizeAmount coerces junk to 0');
  assertEqual(sanitizeAmount(-5), 0, 'sanitizeAmount clamps negatives to 0');
  assertEqual(sanitizeAmount(3.7), 4, 'sanitizeAmount rounds fractions');
  assertEqual(sanitizeAmount(12, 5), 12, 'sanitizeAmount keeps valid numbers');

  const aff = checkAffordancySafe(30, 45);
  assert(aff.canAfford === false, 'affordability check flags shortfall');
  assertEqual(aff.shortfall, 15, 'shortfall reported correctly');
  assert(canAfford(50, 50) === true, 'exact-balance purchase is affordable');

  // --- Sell refund ---
  const refund = sellRefundFor(100);
  assert(refund > 0 && refund <= 100, 'sell refund within invested bounds');
  assertEqual(sellRefundFor(0), 0, 'zero investment yields zero refund');

  // --- Lives manager ---
  const lives = new LivesManager(20);
  assertEqual(lives.getLives(), 20, 'lives start at configured value');
  lives.loseLives(3);
  assertEqual(lives.getLives(), 17, 'loseLives deducts lives');
  lives.loseLives(100);
  assert(lives.getLives() >= 0, 'lives never go negative');
  assert(lives.isDefeated() === true, 'defeat detected at zero lives');

  // --- Ledger reset ---
  ledger.reset(200);
  assertEqual(ledger.getGold(), 200, 'reset restores configured gold');

  return { passed, failed: failures.length, failures };
}

/** Small helper so the affordability test reads cleanly. */
function checkAffordancySafe(gold: number, cost: number) {
  return checkAffordability(gold, cost);
}

// Auto-run when executed directly under Node-style runners, if available.
const maybeGlobal = globalThis as Record<string, any>;
if (maybeGlobal.__RUN_ECONOMY_TESTS_NOW__ === true) {
  const result = economyTests();
  if (result.failed > 0) {
    console.error('economy tests FAILED:', result.failures);
  } else {
    console.log(`economy tests passed: ${result.passed}`);
  }
}