/**
 * Projectile system tests. Plain ESM — run with any TS-capable runner, e.g.:
 *   npx tsx tests/projectile.test.js
 * or import from a browser module page. No external dependencies.
 */

import assert from 'node:assert';
import {
  applySplashDamage,
  clampSplashRadius,
  distanceSq,
  isDamageableTarget,
  SPLASH_DEFAULT_RADIUS,
} from '../systems/projectile/splash.ts';
import * as projectileSystem from '../systems/projectile/index.ts';

let passed = 0;
let failed = 0;

function test(name, fn) {
  try {
    fn();
    passed += 1;
    console.log(`PASS ${name}`);
  } catch (err) {
    failed += 1;
    console.error(`FAIL ${name}: ${err && err.message ? err.message : err}`);
  }
}

function makeEnemy(x, y, hp) {
  return { x, y, hp, alive: true, takeDamage(amount) { this.hp = Math.max(0, this.hp - amount); } };
}

test('dead enemies are ignored by splash', () => {
  const dead = makeEnemy(0, 0, 0);
  const alive = makeEnemy(10, 0, 50);
  const result = applySplashDamage([dead, alive], 0, 0, 10, { radius: 32 });
  assert.strictEqual(result.hits.length, 1);
  assert.strictEqual(result.hits[0].target, alive);
  assert.ok(result.hits[0].damage > 0);
});

test('alive=false enemies are ignored even with positive hp', () => {
  const flagged = { x: 0, y: 0, hp: 30, alive: false };
  const result = applySplashDamage([flagged], 0, 0, 10);
  assert.strictEqual(result.hits.length, 0);
  assert.strictEqual(result.totalDamage, 0);
});

test('enemies outside radius take no damage', () => {
  const far = makeEnemy(500, 500, 40);
  const near = makeEnemy(5, 5, 40);
  const result = applySplashDamage([far, near], 0, 0, 10, { radius: 32 });
  assert.strictEqual(result.hits.length, 1);
  assert.strictEqual(result.hits[0].target, near);
  assert.strictEqual(far.hp, 40);
  assert.ok(near.hp < 40);
});

test('falloff reduces damage with distance', () => {
  const close = makeEnemy(1, 0, 100);
  const rim = makeEnemy(31, 0, 100);
  const result = applySplashDamage([close, rim], 0, 0, 100, { radius: 32, falloff: true });
  const closeHit = result.hits.find((h) => h.target === close);
  const rimHit = result.hits.find((h) => h.target === rim);
  assert.ok(closeHit && rimHit);
  assert.ok(closeHit.damage > rimHit.damage);
  assert.ok(rimHit.damage > 0);
});

test('falloff can be disabled for flat splash', () => {
  const a = makeEnemy(1, 0, 100);
  const b = makeEnemy(30, 0, 100);
  const result = applySplashDamage([a, b], 0, 0, 50, { radius: 32, falloff: false });
  assert.strictEqual(result.hits.length, 2);
  const da = result.hits.find((h) => h.target === a).damage;
  const db = result.hits.find((h) => h.target === b).damage;
  assert.ok(Math.abs(da - db) < 1e-9);
});

test('invalid targets are skipped without throwing', () => {
  const junk = [null, undefined, 42, 'enemy', { x: 0 }, { x: 'a', y: 0, hp: 5 }, NaN];
  const good = makeEnemy(0, 0, 20);
  const result = applySplashDamage([...junk, good], 0, 0, 10);
  assert.strictEqual(result.hits.length, 1);
  assert.strictEqual(result.hits[0].target, good);
});

test('radius is clamped to sane bounds', () => {
  assert.strictEqual(clampSplashRadius(-5), 1);
  assert.strictEqual(clampSplashRadius(99999), 512);
  assert.strictEqual(clampSplashRadius(NaN), SPLASH_DEFAULT_RADIUS);
  assert.strictEqual(clampSplashRadius(80), 80);
});

test('distanceSq computes squared distance', () => {
  const e = { x: 3, y: 4, hp: 10 };
  assert.strictEqual(distanceSq(e, 0, 0), 25);
});

test('isDamageableTarget validates shape', () => {
  assert.ok(isDamageableTarget({ x: 1, y: 2, hp: 5 }));
  assert.ok(!isDamageableTarget(null));
  assert.ok(!isDamageableTarget({ x: 1 }));
  assert.ok(!isDamageableTarget({ x: 1, y: 2, hp: 0 }));
});

test('non-iterable target list returns empty result', () => {
  const result = applySplashDamage(null, 0, 0, 10);
  assert.strictEqual(result.hits.length, 0);
  assert.strictEqual(result.totalDamage, 0);
});

test('index re-exports the projectile system surface', () => {
  assert.ok(projectileSystem.applySplashDamage, 'applySplashDamage exported');
  assert.ok(projectileSystem.distanceSq, 'distanceSq exported');
  assert.ok(projectileSystem.clampSplashRadius, 'clampSplashRadius exported');
  assert.ok(projectileSystem.PROJECTILE_SYSTEM_VERSION, 'version exported');
});

console.log(`\n${passed} passed, ${failed} failed`);
if (failed > 0) {
  process.exitCode = 1;
}