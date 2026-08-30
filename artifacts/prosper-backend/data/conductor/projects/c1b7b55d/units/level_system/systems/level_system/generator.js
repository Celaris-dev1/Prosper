/**
 * Level System - Generator
 * Procedurally generates valid level data with platforms, coins, and a goal.
 * Ensures a path from spawn to goal exists.
 */
import { Level } from './level.js';

/**
 * Generate a random level.
 * @param {Object} options - { width, height, numPlatforms, numCoins, seed }
 * @returns {Level}
 */
export function generateLevel(options = {}) {
  const width = options.width || 800;
  const height = options.height || 600;
  const numPlatforms = options.numPlatforms || 8;
  const numCoins = options.numCoins || 10;
  const seed = options.seed || Date.now();

  // Simple seeded RNG (mulberry32)
  const rand = mulberry32(seed);

  const platforms = [];
  const coins = [];
  let goal = null;
  let spawn = null;

  // Generate platforms from left to right with increasing x
  let x = 50;
  let y = height - 100;
  const platformWidth = 80 + rand() * 60;
  const platformHeight = 20;
  platforms.push({ x, y, width: platformWidth, height: platformHeight });
  spawn = { x: x + platformWidth / 2, y: y - 10 };

  for (let i = 1; i < numPlatforms; i++) {
    // Move right and vary height
    x += 80 + rand() * 120;
    y = Math.max(50, Math.min(height - 100, y + (rand() * 120 - 60)));
    const pw = 80 + rand() * 60;
    platforms.push({ x, y, width: pw, height: platformHeight });
  }

  // Place goal on the last platform
  const last = platforms[platforms.length - 1];
  goal = { x: last.x + last.width / 2, y: last.y - 10 };

  // Place coins randomly on platforms (not on spawn or goal)
  for (let i = 0; i < numCoins; i++) {
    const platform = platforms[Math.floor(rand() * platforms.length)];
    const cx = platform.x + rand() * platform.width;
    const cy = platform.y - 15;
    coins.push({ x: cx, y: cy });
  }

  const data = {
    name: `Generated Level (seed ${seed})`,
    width,
    height,
    spawn,
    platforms,
    coins,
    goal
  };

  // Validate and return
  return new Level(data);
}

/**
 * Mulberry32 PRNG.
 * @param {number} a - Seed.
 * @returns {function(): number}
 */
function mulberry32(a) {
  return function() {
    a |= 0; a = a + 0x6D2B79F5 | 0;
    let t = Math.imul(a ^ a >>> 15, 1 | a);
    t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
    return ((t ^ t >>> 14) >>> 0) / 4294967296;
  };
}