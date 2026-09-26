// Every texture and sound the game uses, keyed by the asset_manifest
// entity_id. Paths are the URLs the merged game serves (units root).

export const ASSET_ROOT = 'asset_manifest/assets/downloaded';

export interface AssetEntry {
  key: string;
  path: string;
}

const img = (key: string, file: string): AssetEntry => ({ key, path: `${ASSET_ROOT}/${key}/${file}` });

export const IMAGE_ASSETS: AssetEntry[] = [
  img('player_idle', 'character_beige_idle.png'),
  img('player_walk_a', 'character_beige_walk_a.png'),
  img('player_walk_b', 'character_beige_walk_b.png'),
  img('player_jump', 'character_beige_jump.png'),
  img('player_hit', 'character_beige_hit.png'),
  img('enemy_walk_a', 'slime_normal_walk_a.png'),
  img('enemy_walk_b', 'slime_normal_walk_b.png'),
  img('enemy_flat', 'slime_normal_flat.png'),
  img('coin', 'coin_gold.png'),
  img('coin_side', 'coin_gold_side.png'),
  img('spikes', 'spikes.png'),
  img('ground_top', 'terrain_grass_block_top.png'),
  img('ground_fill', 'terrain_grass_block_center.png'),
  img('platform_left', 'terrain_grass_horizontal_left.png'),
  img('platform_mid', 'terrain_grass_horizontal_middle.png'),
  img('platform_right', 'terrain_grass_horizontal_right.png'),
  img('background', 'background_color_hills.png'),
  img('background_sky', 'background_solid_sky.png'),
  img('hud_heart', 'hud_heart.png'),
  img('hud_heart_empty', 'hud_heart_empty.png'),
  img('flag_a', 'flag_green_a.png'),
  img('flag_b', 'flag_green_b.png'),
];

export const AUDIO_ASSETS: AssetEntry[] = [
  { key: 'sfx_jump', path: `${ASSET_ROOT}/sfx_jump/sfx_jump.ogg` },
  { key: 'sfx_coin', path: `${ASSET_ROOT}/sfx_coin/sfx_coin.ogg` },
  { key: 'sfx_hurt', path: `${ASSET_ROOT}/sfx_hurt/sfx_hurt.ogg` },
  { key: 'sfx_bump', path: `${ASSET_ROOT}/sfx_bump/sfx_bump.ogg` },
  { key: 'sfx_select', path: `${ASSET_ROOT}/sfx_select/sfx_select.ogg` },
];

export const ANIMS = {
  PLAYER_WALK: 'player-walk',
  ENEMY_WALK: 'enemy-walk',
  COIN_SPIN: 'coin-spin',
  FLAG_WAVE: 'flag-wave',
} as const;
