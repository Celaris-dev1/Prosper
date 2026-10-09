import Phaser from 'phaser';
import { applyKnobs } from '../glue';
import { applyHero } from '../../../player_controller/systems/player/hero';

export class PreloaderScene extends Phaser.Scene {
  constructor() {
    super('preloader');
  }

  preload() {
    this.load.json('config', 'asset_manifest/config.json');
    const { width, height } = this.scale;
    const bar = this.add.rectangle(width / 2 - 150, height / 2, 4, 16, 0x7cfc00).setOrigin(0, 0.5);
    this.add.rectangle(width / 2, height / 2, 304, 20).setStrokeStyle(2, 0xffffff);
    this.load.on('progress', (p: number) => { bar.width = 4 + 296 * p; });
    this.load.on('loaderror', (f: any) => console.warn('[preloader] missing asset', f && f.key));
    this.load.image('player_idle', 'asset_manifest/assets/downloaded/player_idle/character_beige_idle.png');
    this.load.image('player_walk_a', 'asset_manifest/assets/downloaded/player_walk_a/character_beige_walk_a.png');
    this.load.image('player_walk_b', 'asset_manifest/assets/downloaded/player_walk_b/character_beige_walk_b.png');
    this.load.image('player_jump', 'asset_manifest/assets/downloaded/player_jump/character_beige_jump.png');
    this.load.image('player_hit', 'asset_manifest/assets/downloaded/player_hit/character_beige_hit.png');
    this.load.image('enemy_walk_a', 'asset_manifest/assets/downloaded/enemy_walk_a/slime_normal_walk_a.png');
    this.load.image('enemy_walk_b', 'asset_manifest/assets/downloaded/enemy_walk_b/slime_normal_walk_b.png');
    this.load.image('enemy_flat', 'asset_manifest/assets/downloaded/enemy_flat/slime_normal_flat.png');
    this.load.image('background', 'asset_manifest/assets/downloaded/background/background_color_hills.png');
    this.load.image('background_sky', 'asset_manifest/assets/downloaded/background_sky/background_solid_sky.png');
    this.load.image('coin', 'asset_manifest/assets/downloaded/coin/coin_gold.png');
    this.load.image('coin_side', 'asset_manifest/assets/downloaded/coin_side/coin_gold_side.png');
    this.load.image('spikes', 'asset_manifest/assets/downloaded/spikes/spikes.png');
    this.load.image('ground_top', 'asset_manifest/assets/downloaded/ground_top/terrain_grass_block_top.png');
    this.load.image('ground_fill', 'asset_manifest/assets/downloaded/ground_fill/terrain_grass_block_center.png');
    this.load.image('platform_left', 'asset_manifest/assets/downloaded/platform_left/terrain_grass_horizontal_left.png');
    this.load.image('platform_mid', 'asset_manifest/assets/downloaded/platform_mid/terrain_grass_horizontal_middle.png');
    this.load.image('platform_right', 'asset_manifest/assets/downloaded/platform_right/terrain_grass_horizontal_right.png');
    this.load.image('hud_heart', 'asset_manifest/assets/downloaded/hud_heart/hud_heart.png');
    this.load.image('hud_heart_empty', 'asset_manifest/assets/downloaded/hud_heart_empty/hud_heart_empty.png');
    this.load.audio('sfx_jump', 'asset_manifest/assets/downloaded/sfx_jump/sfx_jump.ogg');
    this.load.audio('sfx_coin', 'asset_manifest/assets/downloaded/sfx_coin/sfx_coin.ogg');
    this.load.audio('sfx_hurt', 'asset_manifest/assets/downloaded/sfx_hurt/sfx_hurt.ogg');
    this.load.audio('sfx_bump', 'asset_manifest/assets/downloaded/sfx_bump/sfx_bump.ogg');
    this.load.audio('sfx_select', 'asset_manifest/assets/downloaded/sfx_select/sfx_select.ogg');
    this.load.image('flag_a', 'asset_manifest/assets/downloaded/flag_a/flag_green_a.png');
    this.load.image('flag_b', 'asset_manifest/assets/downloaded/flag_b/flag_green_b.png');
  }

  create() {
    applyKnobs(this.cache.json.get('config') || {});
    applyHero(this, String((this.cache.json.get('config') || {}).hero || 'kenney'));
    this.scene.start('main_menu');
  }

  update() {}
}
