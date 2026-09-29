/**
 * Tests for CombatSystem and CombatValidator.
 * Run with: npx tsx combat_system/CombatSystem.test.ts
 * (or any TS runner; no external test framework required).
 */
import { CombatValidator, COMBAT_LIMITS } from './CombatValidator';
import { CombatApiClient } from './api';

let passed = 0;
let failed = 0;

function assert(cond: boolean, label: string): void {
  if (cond) {
    passed++;
    console.log(`  ok - ${label}`);
  } else {
    failed++;
    console.error(`  FAIL - ${label}`);
  }
}

function testValidator(): void {
  console.log('CombatValidator');
  const v = new CombatValidator();
  const now = 1_000_000;

  assert(v.validateFire({ playerId: 'p1', x: 100, y: 200, timestamp: now }, now).valid, 'valid fire accepted');
  const early = v.validateFire({ playerId: 'p1', x: 100, y: 200, timestamp: now + 10 }, now);
  assert(!early.valid && early.reason === 'fire rate exceeded', 'rapid fire rejected');
  assert(v.validateFire({ playerId: 'p2', x: 100, y: 200, timestamp: now + 10 }, now).valid, 'other player unaffected by rate limit');
  assert(!v.validateFire({ playerId: 'p3', x: NaN, y: 0, timestamp: now }, now).valid, 'NaN position rejected');
  assert(!v.validateFire({ playerId: 'p3', x: 0, y: 0, timestamp: now - 999_999 }, now).valid, 'stale event rejected');
  assert(!v.validateFire({ playerId: '<script>', x: 0, y: 0, timestamp: now }, now).valid, 'malicious id sanitized/rejected');

  assert(v.validateHit({ attackerId: 'a', victimId: 'b', damage: 5, timestamp: now }, now).valid, 'valid hit accepted');
  assert(!v.validateHit({ attackerId: 'a', victimId: 'a', damage: 5, timestamp: now }, now).valid, 'self-hit rejected');
  assert(!v.validateHit({ attackerId: 'a', victimId: 'b', damage: 999, timestamp: now }, now).valid, 'over-cap damage rejected');
  assert(!v.validateHit({ attackerId: 'a', victimId: 'b', damage: -1, timestamp: now }, now).valid, 'negative damage rejected');

  assert(v.clampDamage(999) === COMBAT_LIMITS.maxDamagePerHit, 'damage clamped to cap');
  assert(v.clampDamage(-5) === 0, 'negative clamp is 0');
  const vit = v.clampVitals(99, -3);
  assert(vit.health === COMBAT_LIMITS.maxHealth && vit.shield === 0, 'vitals clamped');
  v.reset();
  assert(v.validateFire({ playerId: 'p1', x: 0, y: 0, timestamp: now }, now).valid, 'reset clears rate limits');
}

function testApiClient(): void {
  console.log('CombatApiClient');
  const client = new CombatApiClient({ baseUrl: 'http://localhost:8000' });
  assert(typeof client.submitFireEvent === 'function', 'fire event method exists');
  assert(typeof client.submitHitEvent === 'function', 'hit event method exists');
  assert(typeof client.submitVitals === 'function', 'vitals method exists');
  client.setToken('test-token');
  // Network call will fail fast offline and resolve null — must not throw.
  const p = client.submitVitals({ playerId: 'p1', health: 3, shield: 100 });
  p.then((r) => {
    assert(r === null || typeof r === 'object', 'offline submission resolves safely');
    finish();
  }).catch(() => {
    assert(false, 'submission must never throw');
    finish();
  });
}

function finish(): void {
  console.log(`\n${passed} passed, ${failed} failed`);
  if (failed > 0) process.exit(1);
}

testValidator();
testApiClient();