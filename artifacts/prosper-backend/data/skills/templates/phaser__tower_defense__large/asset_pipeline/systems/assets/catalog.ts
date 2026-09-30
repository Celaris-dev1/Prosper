/**
 * Authoritative asset catalog for the asset pipeline.
 *
 * Every entry maps an in-game texture/audio key to a real downloaded file in
 * asset_manifest/assets/downloaded/. The loader consumes this catalog; nothing
 * else in this unit invents asset paths.
 */

export type AssetKind = 'image' | 'audio';

export interface CatalogEntry {
  key: string;
  kind: AssetKind;
  path: string;
  /** Approximate on-disk size in bytes; used for oversized-asset warnings. */
  approxBytes: number;
  license: string;
}

export const OVERSIZE_WARNING_BYTES = 1_500_000;

export const ASSET_CATALOG: CatalogEntry[] = [
  // Enemies
  { key: 'enemy_boss', kind: 'image', path: 'asset_manifest/assets/downloaded/enemy_boss/towerDefense_tile271.png', approxBytes: 4_096, license: 'CC0' },
  { key: 'enemy_brown', kind: 'image', path: 'asset_manifest/assets/downloaded/enemy_brown/towerDefense_tile247.png', approxBytes: 4_096, license: 'CC0' },
  { key: 'enemy_green', kind: 'image', path: 'asset_manifest/assets/downloaded/enemy_green/towerDefense_tile245.png', approxBytes: 4_096, license: 'CC0' },
  { key: 'enemy_grey', kind: 'image', path: 'asset_manifest/assets/downloaded/enemy_grey/towerDefense_tile248.png', approxBytes: 4_096, license: 'CC0' },
  { key: 'enemy_red', kind: 'image', path: 'asset_manifest/assets/downloaded/enemy_red/towerDefense_tile246.png', approxBytes: 4_096, license: 'CC0' },
  { key: 'enemy_tank_green', kind: 'image', path: 'asset_manifest/assets/downloaded/enemy_tank_green/towerDefense_tile268.png', approxBytes: 4_096, license: 'CC0' },
  { key: 'enemy_tank_sand', kind: 'image', path: 'asset_manifest/assets/downloaded/enemy_tank_sand/towerDefense_tile269.png', approxBytes: 4_096, license: 'CC0' },
  // Explosions
  { key: 'explosion_1', kind: 'image', path: 'asset_manifest/assets/downloaded/explosion_1/towerDefense_tile019.png', approxBytes: 4_096, license: 'CC0' },
  { key: 'explosion_2', kind: 'image', path: 'asset_manifest/assets/downloaded/explosion_2/towerDefense_tile020.png', approxBytes: 4_096, license: 'CC0' },
  { key: 'explosion_3', kind: 'image', path: 'asset_manifest/assets/downloaded/explosion_3/towerDefense_tile021.png', approxBytes: 4_096, license: 'CC0' },
  // Fire
  { key: 'fire_1', kind: 'image', path: 'asset_manifest/assets/downloaded/fire_1/towerDefense_tile295.png', approxBytes: 4_096, license: 'CC0' },
  { key: 'fire_2', kind: 'image', path: 'asset_manifest/assets/downloaded/fire_2/towerDefense_tile296.png', approxBytes: 4_096, license: 'CC0' },
  { key: 'fire_3', kind: 'image', path: 'asset_manifest/assets/downloaded/fire_3/towerDefense_tile297.png', approxBytes: 4_096, license: 'CC0' },
  { key: 'fire_4', kind: 'image', path: 'asset_manifest/assets/downloaded/fire_4/towerDefense_tile298.png', approxBytes: 4_096, license: 'CC0' },
  // Projectiles
  { key: 'projectile_bullet', kind: 'image', path: 'asset_manifest/assets/downloaded/projectile_bullet/towerDefense_tile272.png', approxBytes: 4_096, license: 'CC0' },
  { key: 'projectile_rocket', kind: 'image', path: 'asset_manifest/assets/downloaded/projectile_rocket/towerDefense_tile251.png', approxBytes: 4_096, license: 'CC0' },
  { key: 'projectile_shell', kind: 'image', path: 'asset_manifest/assets/downloaded/projectile_shell/towerDefense_tile274.png', approxBytes: 4_096, license: 'CC0' },
  // Turrets / towers
  { key: 'tank_turret_green', kind: 'image', path: 'asset_manifest/assets/downloaded/tank_turret_green/towerDefense_tile249.png', approxBytes: 4_096, license: 'CC0' },
  { key: 'tank_turret_sand', kind: 'image', path: 'asset_manifest/assets/downloaded/tank_turret_sand/towerDefense_tile250.png', approxBytes: 4_096, license: 'CC0' },
  { key: 'tower_base', kind: 'image', path: 'asset_manifest/assets/downloaded/tower_base/towerDefense_tile181.png', approxBytes: 4_096, license: 'CC0' },
  { key: 'turret_cannon', kind: 'image', path: 'asset_manifest/assets/downloaded/turret_cannon/towerDefense_tile205.png', approxBytes: 4_096, license: 'CC0' },
  { key: 'turret_frost', kind: 'image', path: 'asset_manifest/assets/downloaded/turret_frost/towerDefense_tile206.png', approxBytes: 4_096, license: 'CC0' },
  { key: 'turret_gun', kind: 'image', path: 'asset_manifest/assets/downloaded/turret_gun/towerDefense_tile203.png', approxBytes: 4_096, license: 'CC0' },
  // Terrain tiles
  { key: 'tile_build_pad', kind: 'image', path: 'asset_manifest/assets/downloaded/tile_build_pad/towerDefense_tile038.png', approxBytes: 4_096, license: 'CC0' },
  { key: 'tile_bush_a', kind: 'image', path: 'asset_manifest/assets/downloaded/tile_bush_a/towerDefense_tile130.png', approxBytes: 4_096, license: 'CC0' },
  { key: 'tile_bush_b', kind: 'image', path: 'asset_manifest/assets/downloaded/tile_bush_b/towerDefense_tile131.png', approxBytes: 4_096, license: 'CC0' },
  { key: 'tile_dirt_path', kind: 'image', path: 'asset_manifest/assets/downloaded/tile_dirt_path/towerDefense_tile050.png', approxBytes: 4_096, license: 'CC0' },
  { key: 'tile_grass', kind: 'image', path: 'asset_manifest/assets/downloaded/tile_grass/towerDefense_tile024.png', approxBytes: 4_096, license: 'CC0' },
  { key: 'tile_rock_a', kind: 'image', path: 'asset_manifest/assets/downloaded/tile_rock_a/towerDefense_tile135.png', approxBytes: 4_096, license: 'CC0' },
  { key: 'tile_rock_b', kind: 'image', path: 'asset_manifest/assets/downloaded/tile_rock_b/towerDefense_tile136.png', approxBytes: 4_096, license: 'CC0' },
  // Audio
  { key: 'sfx_click', kind: 'audio', path: 'asset_manifest/assets/downloaded/sfx_click/click_001.ogg', approxBytes: 20_000, license: 'CC0' },
  { key: 'sfx_confirm', kind: 'audio', path: 'asset_manifest/assets/downloaded/sfx_confirm/confirmation_001.ogg', approxBytes: 30_000, license: 'CC0' },
  { key: 'sfx_explode', kind: 'audio', path: 'asset_manifest/assets/downloaded/sfx_explode/glass_001.ogg', approxBytes: 40_000, license: 'CC0' },
  { key: 'sfx_gold', kind: 'audio', path: 'asset_manifest/assets/downloaded/sfx_gold/drop_001.ogg', approxBytes: 25_000, license: 'CC0' },
  { key: 'sfx_select', kind: 'audio', path: 'asset_manifest/assets/downloaded/sfx_select/select_001.ogg', approxBytes: 20_000, license: 'CC0' },
  { key: 'sfx_upgrade', kind: 'audio', path: 'asset_manifest/assets/downloaded/sfx_upgrade/maximize_002.ogg', approxBytes: 30_000, license: 'CC0' },
  // Hint art (attribution-required licenses)
  { key: 'hint_mountain_background', kind: 'image', path: 'asset_manifest/assets/downloaded/tile_dirt_path/towerDefense_tile050.png', approxBytes: 900_000, license: 'CC-BY 3.0' },
  { key: 'hint_keep_sprite', kind: 'image', path: 'asset_manifest/assets/downloaded/hint_keep_sprite/Walk_1.gif', approxBytes: 120_000, license: 'CC-BY-SA 4.0' },
];

/** Keys that MUST exist as loaded textures before gameplay starts. */
export const REQUIRED_TEXTURE_KEYS: string[] = ASSET_CATALOG
  .filter((e) => e.kind === 'image')
  .map((e) => e.key);

/** Keys that MUST exist as decoded/available audio before gameplay starts. */
export const REQUIRED_AUDIO_KEYS: string[] = ASSET_CATALOG
  .filter((e) => e.kind === 'audio')
  .map((e) => e.key);

const byKey = new Map<string, CatalogEntry>();
for (const entry of ASSET_CATALOG) {
  if (byKey.has(entry.key)) {
    throw new Error(`[catalog] duplicate asset key rejected: ${entry.key}`);
  }
  byKey.set(entry.key, entry);
}

export function getCatalogEntry(key: string): CatalogEntry | undefined {
  return byKey.get(key);
}

export function isCatalogKey(key: string): boolean {
  return byKey.has(key);
}

/** Attribution line for licenses that require credit (CC-BY family). */
export function attributionLine(): string {
  const credited = ASSET_CATALOG.filter((e) => e.license.startsWith('CC-BY'));
  if (credited.length === 0) return '';
  return credited.map((e) => `${e.key} (${e.license})`).join(', ');
}