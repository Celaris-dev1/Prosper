/**
 * Asset key registry for the Hive Breaker asset pipeline.
 * Keys are the single source of truth shared by the loader, the placeholder
 * factory, the audio manager, and the Boot (preloader) scene.
 */

export const FALLBACK_TEXTURE_KEY = '__hive_fallback__';

/** Texture keys — must match the asset_manifest catalog entity ids exactly. */
export const TEXTURE_KEYS = [
  'player_ship',
  'player_ship_damaged',
  'player_shield',
  'thruster',
  'powerup_bolt',
  'powerup_shield',
  'powerup_star',
  'enemy_fighter',
  'enemy_scout',
  'enemy_heavy',
  'enemy_ufo',
  'laser_player',
  'laser_enemy',
  'laser_hit',
  'meteor_big',
  'meteor_med',
  'meteor_small',
  'background',
  'background_alt',
  'star_particle',
  'explosion',
  'hud_life',
  'hint_runner_bug',
  'hint_tank_bug',
] as const;

export type TextureKey = (typeof TEXTURE_KEYS)[number];

/** Audio keys. */
export const AUDIO_KEYS = [
  'sfx_laser',
  'sfx_enemy_laser',
  'sfx_explode',
  'sfx_powerup',
  'sfx_hurt',
  'sfx_lose',
  'sfx_select',
] as const;

export type AudioKey = (typeof AUDIO_KEYS)[number];

/** Authoritative file paths from the asset_manifest catalog (CC0 / CC-BY). */
export const ASSET_PATHS: Record<string, string> = {
  player_ship: 'asset_manifest/assets/downloaded/player_ship/playerShip1_blue.png',
  player_ship_damaged: 'asset_manifest/assets/downloaded/player_ship_damaged/playerShip1_damage2.png',
  player_shield: 'asset_manifest/assets/downloaded/player_shield/shield1.png',
  thruster: 'asset_manifest/assets/downloaded/thruster/fire08.png',
  powerup_bolt: 'asset_manifest/assets/downloaded/powerup_bolt/powerupBlue_bolt.png',
  powerup_shield: 'asset_manifest/assets/downloaded/powerup_shield/powerupGreen_shield.png',
  powerup_star: 'asset_manifest/assets/downloaded/powerup_star/star_gold.png',
  enemy_fighter: 'asset_manifest/assets/downloaded/enemy_fighter/enemyBlack1.png',
  enemy_scout: 'asset_manifest/assets/downloaded/enemy_scout/enemyRed2.png',
  enemy_heavy: 'asset_manifest/assets/downloaded/enemy_heavy/enemyGreen4.png',
  enemy_ufo: 'asset_manifest/assets/downloaded/enemy_ufo/ufoRed.png',
  laser_player: 'asset_manifest/assets/downloaded/laser_player/laserBlue01.png',
  laser_enemy: 'asset_manifest/assets/downloaded/laser_enemy/laserRed01.png',
  laser_hit: 'asset_manifest/assets/downloaded/laser_hit/laserBlue08.png',
  meteor_big: 'asset_manifest/assets/downloaded/meteor_big/meteorBrown_big1.png',
  meteor_med: 'asset_manifest/assets/downloaded/meteor_med/meteorBrown_med1.png',
  meteor_small: 'asset_manifest/assets/downloaded/meteor_small/meteorBrown_small1.png',
  background: 'asset_manifest/assets/downloaded/background/darkPurple.png',
  background_alt: 'asset_manifest/assets/downloaded/background_alt/blue.png',
  star_particle: 'asset_manifest/assets/downloaded/star_particle/star1.png',
  explosion: 'asset_manifest/assets/downloaded/explosion/fire17.png',
  hud_life: 'asset_manifest/assets/downloaded/hud_life/playerLife1_blue.png',
  hint_runner_bug: 'asset_manifest/assets/downloaded/hint_runner_bug/bug%20ani.png',
  hint_tank_bug: 'asset_manifest/assets/downloaded/hint_tank_bug/bug%20ani.png',
  sfx_laser: 'asset_manifest/assets/downloaded/sfx_laser/sfx_laser1.ogg',
  sfx_enemy_laser: 'asset_manifest/assets/downloaded/sfx_enemy_laser/sfx_laser2.ogg',
  sfx_explode: 'asset_manifest/assets/downloaded/sfx_explode/sfx_zap.ogg',
  sfx_powerup: 'asset_manifest/assets/downloaded/sfx_powerup/sfx_shieldUp.ogg',
  sfx_hurt: 'asset_manifest/assets/downloaded/sfx_hurt/sfx_shieldDown.ogg',
  sfx_lose: 'asset_manifest/assets/downloaded/sfx_lose/sfx_lose.ogg',
  sfx_select: 'asset_manifest/assets/downloaded/sfx_select/sfx_twoTone.ogg',
};

/** Attribution line required for the CC-BY 3.0 hint sprites. */
export const ATTRIBUTION_LINE =
  'Bug sprites (hint_runner_bug, hint_tank_bug) — CC-BY 3.0; all other art/audio CC0.';

/** Scene key this unit's boot scene registers under (per declared scene graph). */
export const BOOT_SCENE_KEY = 'preloader';

/**
 * Pure helper: returns true when `key` was already registered in `seen`.
 * Used for duplicate-key detection during loading.
 */
export function isDuplicateKey(seen: Set<string>, key: string): boolean {
  return seen.has(key);
}

/**
 * Pure helper: resolve a texture key to a safe key. If the texture is not
 * present in the manager (unloaded / failed load), returns the fallback key
 * so callers never crash on a missing texture.
 */
export function resolveTextureKey(
  key: string,
  textureExists: (k: string) => boolean,
  fallback: string = FALLBACK_TEXTURE_KEY,
): string {
  if (key && textureExists(key)) return key;
  return fallback;
}