/**
 * Shared Constants & Balance Data — Wave definitions.
 * Single source of truth for wave composition, spawn pacing, and rewards.
 */

import { EnemyType, validateEnemyData, ENEMIES } from './enemies';

export interface WaveGroup {
  /** Enemy type key (must exist in ENEMIES). */
  enemy: EnemyType;
  /** Number of enemies in this group. */
  count: number;
  /** Delay in ms between spawns within the group. */
  intervalMs: number;
  /** Delay in ms before this group starts (after previous group ends). */
  delayMs: number;
}

export interface WaveDefinition {
  /** 1-based wave number. */
  wave: number;
  /** Enemy groups spawned in order. */
  groups: WaveGroup[];
  /** Gold bonus awarded on wave clear. */
  bonusGold: number;
  /** True only for the boss wave. */
  isBoss: boolean;
}

const W = (
  wave: number,
  bonusGold: number,
  isBoss: boolean,
  ...groups: WaveGroup[]
): WaveDefinition => ({ wave, groups, bonusGold, isBoss });

const g = (enemy: EnemyType, count: number, intervalMs: number, delayMs = 0): WaveGroup => ({
  enemy,
  count,
  intervalMs,
  delayMs,
});

export const WAVES: WaveDefinition[] = [
  W(1, 20, false, g('green', 8, 900)),
  W(2, 25, false, g('green', 10, 800), g('brown', 3, 1000, 500)),
  W(3, 30, false, g('brown', 8, 800), g('green', 6, 600, 400)),
  W(4, 35, false, g('grey', 6, 1000), g('brown', 5, 800, 600)),
  W(5, 45, false, g('red', 6, 700), g('grey', 5, 900, 500)),
  W(6, 50, false, g('grey', 8, 800), g('red', 5, 700, 400)),
  W(7, 60, false, g('tank_green', 3, 1500), g('grey', 6, 800, 800)),
  W(8, 70, false, g('red', 10, 600), g('tank_green', 3, 1400, 600)),
  W(9, 85, false, g('tank_green', 5, 1200), g('red', 8, 600, 500)),
  W(10, 100, false, g('tank_sand', 3, 1600), g('grey', 8, 700, 700)),
  W(11, 110, false, g('tank_sand', 4, 1500), g('red', 10, 550, 600)),
  W(12, 130, false, g('tank_green', 6, 1000), g('tank_sand', 4, 1400, 500)),
  W(13, 150, false, g('red', 14, 500), g('tank_sand', 5, 1300, 600)),
  W(14, 175, false, g('tank_sand', 6, 1200), g('tank_green', 6, 900, 700)),
  W(15, 400, true, g('boss', 1, 0, 0), g('tank_sand', 4, 1500, 2000)),
];

export const TOTAL_WAVES: number = WAVES.length;

/** 0-based index of the boss wave within WAVES. */
export const BOSS_WAVE_INDEX: number = WAVES.findIndex((w) => w.isBoss);

/** Validates wave data; throws descriptive errors on malformed entries. */
export function validateWaves(): void {
  validateEnemyData();
  if (!Array.isArray(WAVES) || WAVES.length === 0) {
    throw new Error('[constants/waves] WAVES must be a non-empty array');
  }
  WAVES.forEach((w, i) => {
    const label = `[constants/waves] wave ${i + 1}`;
    if (w.wave !== i + 1) {
      throw new Error(`${label}: wave field must equal its 1-based position, got ${w.wave}`);
    }
    if (!Array.isArray(w.groups) || w.groups.length === 0) {
      throw new Error(`${label}: must contain at least one group`);
    }
    if (!Number.isFinite(w.bonusGold) || w.bonusGold < 0) {
      throw new Error(`${label}: bonusGold must be non-negative, got ${w.bonusGold}`);
    }
    if (typeof w.isBoss !== 'boolean') {
      throw new Error(`${label}: isBoss must be a boolean`);
    }
    w.groups.forEach((grp, gi) => {
      const gLabel = `${label} group ${gi + 1}`;
      if (!(grp.enemy in ENEMIES)) {
        throw new Error(`${gLabel}: unknown enemy type '${String(grp.enemy)}'`);
      }
      if (!Number.isInteger(grp.count) || grp.count <= 0) {
        throw new Error(`${gLabel}: count must be a positive integer, got ${grp.count}`);
      }
      if (!Number.isFinite(grp.intervalMs) || grp.intervalMs < 0) {
        throw new Error(`${gLabel}: intervalMs must be non-negative, got ${grp.intervalMs}`);
      }
      if (!Number.isFinite(grp.delayMs) || grp.delayMs < 0) {
        throw new Error(`${gLabel}: delayMs must be non-negative, got ${grp.delayMs}`);
      }
    });
  });
  const bossWaves = WAVES.filter((w) => w.isBoss);
  if (bossWaves.length !== 1) {
    throw new Error(`[constants/waves] exactly one boss wave must exist, got ${bossWaves.length}`);
  }
  if (BOSS_WAVE_INDEX < 0 || BOSS_WAVE_INDEX !== WAVES.length - 1) {
    throw new Error('[constants/waves] the boss wave must be the final wave');
  }
}