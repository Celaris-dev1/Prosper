export { TOWERS, TOWER_TYPES, MAX_TOWER_TIER, validateTowers } from './towers';
export type { TowerType, TowerDefinition, TowerTierStats } from './towers';

export { ENEMIES, validateEnemies, validateEnemyData } from './enemies';
export type { EnemyType, EnemyStats } from './enemies';

export { WAVES, TOTAL_WAVES, BOSS_WAVE_INDEX, validateWaves } from './waves';
export type { WaveDefinition, WaveGroup } from './waves';

export { ECONOMY, SCORE_PER_BOUNTY, SCORE_PER_LIFE, clampGold, clampLives, validateEconomy, validateEconomyData } from './economy';
export type { EconomyValues } from './economy';

export {
  PATH_WAYPOINTS,
  BUILD_SPOTS,
  KEEP_POSITION,
  TILE_SIZE,
  WORLD_WIDTH,
  WORLD_HEIGHT,
  PATH_TEXTURE_KEY,
  BUILD_PAD_TEXTURE_KEY,
  KEEP_TEXTURE_KEY,
  pathLength,
  validatePath,
} from './path';
export type { Waypoint } from './path';

import { validateTowers } from './towers';
import { validateEnemies } from './enemies';
import { validateWaves } from './waves';
import { validateEconomy } from './economy';
import { validatePath } from './path';

export function validateAllConstants(): void {
  validateTowers();
  validateEnemies();
  validateWaves();
  validateEconomy();
  validatePath();
}

validateAllConstants();