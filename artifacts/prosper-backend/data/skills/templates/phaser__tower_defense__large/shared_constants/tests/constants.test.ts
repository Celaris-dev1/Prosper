import {
  TOWERS,
  MAX_TOWER_TIER,
  ENEMIES,
  WAVES,
  TOTAL_WAVES,
  BOSS_WAVE_INDEX,
  ECONOMY,
  PATH_WAYPOINTS,
  BUILD_SPOTS,
  pathLength,
  validateAllConstants,
} from '../systems/constants/index';

describe('shared constants', () => {
  it('loads and validates all balance data without throwing', () => {
    expect(() => validateAllConstants()).not.toThrow();
  });

  it('defines all three tower types with monotonic tier progression', () => {
    for (const type of ['archer', 'cannon', 'frost'] as const) {
      const def = TOWERS[type];
      expect(def.baseCost).toBeGreaterThan(0);
      expect(def.tiers.length).toBe(MAX_TOWER_TIER + 1);
      for (let i = 1; i < def.tiers.length; i++) {
        expect(def.tiers[i].damage).toBeGreaterThan(def.tiers[i - 1].damage);
        expect(def.tiers[i].range).toBeGreaterThanOrEqual(def.tiers[i - 1].range);
        expect(def.tiers[i].fireRate).toBeGreaterThanOrEqual(def.tiers[i - 1].fireRate);
        expect(def.tiers[i].upgradeCost).toBeGreaterThan(def.tiers[i - 1].upgradeCost);
      }
    }
  });

  it('gives every enemy positive hp, speed and bounty', () => {
    for (const key of Object.keys(ENEMIES) as (keyof typeof ENEMIES)[]) {
      const e = ENEMIES[key];
      expect(e.hp).toBeGreaterThan(0);
      expect(e.speed).toBeGreaterThan(0);
      expect(e.bounty).toBeGreaterThan(0);
    }
  });

  it('has consistent wave count with exactly one boss wave', () => {
    expect(WAVES.length).toBe(TOTAL_WAVES);
    const bossWaves = WAVES.filter((w) => w.isBoss);
    expect(bossWaves.length).toBe(1);
    expect(WAVES[BOSS_WAVE_INDEX].isBoss).toBe(true);
    for (const wave of WAVES) {
      expect(wave.entries.length).toBeGreaterThan(0);
      for (const entry of wave.entries) {
        expect(entry.count).toBeGreaterThan(0);
        expect(ENEMIES[entry.enemyType]).toBeDefined();
      }
    }
  });

  it('keeps economy values in sane ranges', () => {
    expect(ECONOMY.startingGold).toBeGreaterThan(0);
    expect(ECONOMY.startingLives).toBeGreaterThan(0);
    expect(ECONOMY.waveClearBonus).toBeGreaterThanOrEqual(0);
  });

  it('builds a winding path with positive length and valid build spots', () => {
    expect(PATH_WAYPOINTS.length).toBeGreaterThanOrEqual(2);
    expect(pathLength()).toBeGreaterThan(0);
    expect(BUILD_SPOTS.length).toBeGreaterThan(0);
  });
});