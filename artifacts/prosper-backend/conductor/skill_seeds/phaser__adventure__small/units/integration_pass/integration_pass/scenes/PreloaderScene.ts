import Phaser from 'phaser';
import { applyKnobs } from '../glue';

export class PreloaderScene extends Phaser.Scene {
  constructor() {
    super('preloader');
  }

  preload() {
    this.load.json('config', 'asset_manifest/config.json');
    const { width, height } = this.scale;
    const bar = this.add.rectangle(width / 2 - 150, height / 2, 4, 16, 0x8bc34a).setOrigin(0, 0.5);
    this.add.rectangle(width / 2, height / 2, 304, 20).setStrokeStyle(2, 0xffffff);
    this.load.on('progress', (p: number) => { bar.width = 4 + 296 * p; });
    this.load.on('loaderror', (f: any) => console.warn('[preloader] missing asset', f && f.key));

    // Environment
    this.load.image('floor_floor', 'asset_manifest/assets/downloaded/floor_floor/tile_0048.png');
    this.load.image('floor_floor_02', 'asset_manifest/assets/downloaded/floor_floor_02/tile_0049.png');
    this.load.image('floor_floor_03', 'asset_manifest/assets/downloaded/floor_floor_03/tile_0051.png');
    this.load.image('wall_tile', 'asset_manifest/assets/downloaded/wall_tile/tile_0040.png');
    this.load.image('door_open', 'asset_manifest/assets/downloaded/door_open/tile_0045.png');
    this.load.image('door_closed', 'asset_manifest/assets/downloaded/door_locked/tile_0033.png');
    this.load.image('chest', 'asset_manifest/assets/downloaded/chest/tile_0089.png');
    this.load.image('chest_open', 'asset_manifest/assets/downloaded/chest_open/tile_0090.png');
    this.load.image('stairs', 'asset_manifest/assets/downloaded/stairs/tile_0039.png');

    // Player
    this.load.image('player_character', 'asset_manifest/assets/downloaded/player_character/tile_0097.png');

    // Enemies
    this.load.image('enemy_slime', 'asset_manifest/assets/downloaded/enemy_slime/tile_0108.png');
    this.load.image('enemy_bat', 'asset_manifest/assets/downloaded/enemy_bat/tile_0120.png');
    this.load.image('enemy_spider', 'asset_manifest/assets/downloaded/enemy_spider/tile_0122.png');
    this.load.image('enemy_boss', 'asset_manifest/assets/downloaded/enemy_boss/tile_0110.png');

    // Weapon
    this.load.image('sword', 'asset_manifest/assets/downloaded/sword/tile_0104.png');

    // Pickups
    this.load.image('key', 'asset_manifest/assets/downloaded/key_gold/tile_0102.png');
    this.load.image('coin', 'asset_manifest/assets/downloaded/coin/tile_0101.png');

    // HUD - potions for health
    this.load.image('potion_life', 'asset_manifest/assets/downloaded/potion_life/tile_0115.png');
    this.load.image('potion_empty', 'asset_manifest/assets/downloaded/potion_empty/tile_0113.png');

    // Effects
    this.load.image('explosion', 'asset_manifest/assets/downloaded/explosion/tile_0062.png');

    // Audio
    this.load.audio('sfx_sword', 'asset_manifest/assets/downloaded/sfx_sword/bong_001.ogg');
    this.load.audio('sfx_hit', 'asset_manifest/assets/downloaded/sfx_hit/glass_001.ogg');
    this.load.audio('sfx_pickup', 'asset_manifest/assets/downloaded/sfx_pickup/drop_001.ogg');
    this.load.audio('sfx_select', 'asset_manifest/assets/downloaded/sfx_select/select_001.ogg');
    this.load.audio('sfx_door', 'asset_manifest/assets/downloaded/sfx_door/open_001.ogg');
    this.load.audio('sfx_death', 'asset_manifest/assets/downloaded/sfx_death/error_001.ogg');
    this.load.audio('sfx_win', 'asset_manifest/assets/downloaded/sfx_win/confirmation_001.ogg');
  }

  create() {
    applyKnobs(this.cache.json.get('config') || {});
    this.scene.start('main_menu');
  }

  update() {}
}
