/**
 * Unit tests for Level System.
 * Run with: node --test systems/level_system/tests.js
 */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { Level, loadLevelFromJSON } from './level.js';
import { generateLevel } from './generator.js';

test('Level constructor accepts valid data', () => {
  const data = {
    name: 'Test',
    width: 800,
    height: 600,
    spawn: { x: 100, y: 500 },
    platforms: [
      { x: 0, y: 500, width: 200, height: 20 },
      { x: 300, y: 400, width: 200, height: 20 },
      { x: 600, y: 300, width: 200, height: 20 }
    ],
    coins: [{ x: 150, y: 490 }],
    goal: { x: 700, y: 290 }
  };
  const level = new Level(data);
  assert.equal(level.name, 'Test');
  assert.equal(level.platforms.length, 3);
});

test('Level rejects missing platforms', () => {
  const data = {
    name: 'Bad',
    width: 800,
    height: 600,
    spawn: { x: 100, y: 500 },
    platforms: [],
    coins: [],
    goal: { x: 700, y: 290 }
  };
  assert.throws(() => new Level(data), /at least one platform/);
});

test('Level rejects out-of-bounds platform', () => {
  const data = {
    name: 'Bad',
    width: 800,
    height: 600,
    spawn: { x: 100, y: 500 },
    platforms: [{ x: 0, y: 500, width: 900, height: 20 }],
    coins: [],
    goal: { x: 700, y: 290 }
  };
  assert.throws(() => new Level(data), /out of bounds/);
});

test('Level rejects no path to goal', () => {
  const data = {
    name: 'Bad',
    width: 800,
    height: 600,
    spawn: { x: 100, y: 500 },
    platforms: [
      { x: 0, y: 500, width: 200, height: 20 },
      { x: 600, y: 100, width: 200, height: 20 } // too far and high
    ],
    coins: [],
    goal: { x: 700, y: 90 }
  };
  assert.throws(() => new Level(data), /No path/);
});

test('loadLevelFromJSON parses and validates', () => {
  const json = JSON.stringify({
    name: 'JSON Level',
    width: 800,
    height: 600,
    spawn: { x: 100, y: 500 },
    platforms: [
      { x: 0, y: 500, width: 200, height: 20 },
      { x: 300, y: 400, width: 200, height: 20 }
    ],
    coins: [],
    goal: { x: 400, y: 390 }
  });
  const level = loadLevelFromJSON(json);
  assert.equal(level.name, 'JSON Level');
});

test('generateLevel produces valid level', () => {
  const level = generateLevel({ seed: 42 });
  assert.ok(level instanceof Level);
  assert.ok(level.platforms.length > 0);
  assert.ok(level.coins.length > 0);
  assert.ok(level.goal);
});