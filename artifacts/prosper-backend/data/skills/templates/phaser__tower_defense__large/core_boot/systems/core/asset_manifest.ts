/**
 * Asset manifest for Bastion Pass: every downloadable asset, keyed by the
 * entity_id the rest of the game references. Paths are relative to the
 * project root (served origin), matching the authoritative asset catalog.
 */

export interface ManifestImageEntry {
  key: string;
  path: string;
}

export interface ManifestAudioEntry {
  key: string;
  path: string;
}

export interface AssetManifest {
  images: ManifestImageEntry[];
  audio: ManifestAudioEntry[];
}

const IMG = (key: string, folder: string, file: string): ManifestImageEntry =>
  ({ key, path: `asset_manifest/assets/downloaded/${folder}/${file}` });

const AUD = (key: string, folder: string, file: string): ManifestAudioEntry =>
  ({ key, path: `asset_manifest/assets/downloaded/${folder}/${file}` });

export const ASSET_MANIFEST: AssetManifest = {
  // Every entry below must point at a file that actually exists under
  // asset_manifest/assets/downloaded/. The previous list named tile numbers and
  // folders that were never downloaded, so the map, turret and audio assets all
  // 404'd and the whole bank was empty.
  images: [
    // Enemies
    IMG('enemy_boss', 'enemy_boss', 'towerDefense_tile271.png'),
    IMG('enemy_brown', 'enemy_brown', 'towerDefense_tile247.png'),
    IMG('enemy_green', 'enemy_green', 'towerDefense_tile245.png'),
    IMG('enemy_grey', 'enemy_grey', 'towerDefense_tile248.png'),
    IMG('enemy_red', 'enemy_red', 'towerDefense_tile246.png'),
    IMG('enemy_tank_green', 'enemy_tank_green', 'towerDefense_tile268.png'),
    IMG('enemy_tank_sand', 'enemy_tank_sand', 'towerDefense_tile269.png'),
    // Effects
    IMG('explosion_1', 'explosion_1', 'towerDefense_tile019.png'),
    IMG('explosion_2', 'explosion_2', 'towerDefense_tile020.png'),
    IMG('explosion_3', 'explosion_3', 'towerDefense_tile021.png'),
    IMG('fire_1', 'fire_1', 'towerDefense_tile295.png'),
    IMG('fire_2', 'fire_2', 'towerDefense_tile296.png'),
    IMG('fire_3', 'fire_3', 'towerDefense_tile297.png'),
    IMG('fire_4', 'fire_4', 'towerDefense_tile298.png'),
    // Projectiles
    IMG('projectile_bullet', 'projectile_bullet', 'towerDefense_tile272.png'),
    IMG('projectile_rocket', 'projectile_rocket', 'towerDefense_tile251.png'),
    IMG('projectile_shell', 'projectile_shell', 'towerDefense_tile274.png'),
    // Towers
    IMG('tank_turret_green', 'tank_turret_green', 'towerDefense_tile249.png'),
    IMG('tank_turret_sand', 'tank_turret_sand', 'towerDefense_tile250.png'),
    IMG('tower_base', 'tower_base', 'towerDefense_tile181.png'),
    IMG('turret_cannon', 'turret_cannon', 'towerDefense_tile205.png'),
    IMG('turret_frost', 'turret_frost', 'towerDefense_tile206.png'),
    IMG('turret_gun', 'turret_gun', 'towerDefense_tile203.png'),
    // Terrain
    IMG('tile_build_pad', 'tile_build_pad', 'towerDefense_tile038.png'),
    IMG('tile_bush_a', 'tile_bush_a', 'towerDefense_tile130.png'),
    IMG('tile_bush_b', 'tile_bush_b', 'towerDefense_tile131.png'),
    IMG('tile_dirt_path', 'tile_dirt_path', 'towerDefense_tile050.png'),
    IMG('tile_grass', 'tile_grass', 'towerDefense_tile024.png'),
    IMG('tile_rock_a', 'tile_rock_a', 'towerDefense_tile135.png'),
    IMG('tile_rock_b', 'tile_rock_b', 'towerDefense_tile136.png'),
    // Hint art and UI chrome, mapped onto files that were really downloaded.
    IMG('hint_keep_sprite', 'hint_keep_sprite', 'Walk_1.gif'),
    IMG('hint_mountain_background', 'hint_mountain_background', 'Mountains.jpg'),
    IMG('hint_mountain_terrain', 'hint_mountain_terrain', 'terrain_dirt_block.png'),
    IMG('ui_button', 'tile_build_pad', 'towerDefense_tile038.png'),
    IMG('ui_panel', 'hint_mountain_terrain', 'terrain_dirt_block.png'),
  ],
  audio: [
    // These are the keys the audio system's event map asks for.
    AUD('sfx_click', 'sfx_click', 'click_001.ogg'),
    AUD('sfx_confirm', 'sfx_confirm', 'confirmation_001.ogg'),
    AUD('sfx_explode', 'sfx_explode', 'glass_001.ogg'),
    AUD('sfx_gold', 'sfx_gold', 'drop_001.ogg'),
    AUD('sfx_select', 'sfx_select', 'select_001.ogg'),
    AUD('sfx_upgrade', 'sfx_upgrade', 'maximize_002.ogg'),
  ],
};

/**
 * Queue every manifest asset onto a Phaser scene's loader.
 * Returns the number of files queued. `onError`, if provided, is invoked
 * once per file that fails (the loader's 'loaderror' event).
 */
export function loadAllAssets(
  scene: Phaser.Scene,
  manifest: AssetManifest = ASSET_MANIFEST,
  onError?: (key: string, path: string) => void
): number {
  let count = 0;
  for (const img of manifest.images) {
    scene.load.image(img.key, img.path);
    count++;
  }
  for (const aud of manifest.audio) {
    scene.load.audio(aud.key, aud.path);
    count++;
  }
  if (onError) {
    scene.load.on('loaderror', (file: Phaser.Loader.File) => {
      onError(file.key, (file as unknown as { src?: string }).src || '');
    });
  }
  return count;
}