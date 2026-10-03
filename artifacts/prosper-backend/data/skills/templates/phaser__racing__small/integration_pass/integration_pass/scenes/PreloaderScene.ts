import Phaser from 'phaser';
import { applyKnobs } from '../glue';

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
    this.load.image('player_car', 'asset_manifest/assets/downloaded/player_car/car_blue_1.png');
    this.load.image('ai_car', 'asset_manifest/assets/downloaded/ai_car/car_red_1.png');
    this.load.image('ai_car2', 'asset_manifest/assets/downloaded/ai_car2/car_yellow_1.png');
    this.load.image('ai_car3', 'asset_manifest/assets/downloaded/ai_car3/car_black_1.png');
    this.load.image('background', 'asset_manifest/assets/downloaded/background/land_grass11.png');
    this.load.image('road_straight_v', 'asset_manifest/assets/downloaded/road_straight_v/road_asphalt01.png');
    this.load.image('road_straight_h', 'asset_manifest/assets/downloaded/road_straight_h/road_asphalt02.png');
    this.load.image('road_corner_tl', 'asset_manifest/assets/downloaded/road_corner_tl/road_asphalt05.png');
    this.load.image('road_finish_h', 'asset_manifest/assets/downloaded/road_finish_h/road_asphalt43.png');
    this.load.image('grass_tile', 'asset_manifest/assets/downloaded/grass_tile/land_grass11.png');
    this.load.image('grass_var', 'asset_manifest/assets/downloaded/grass_tile/land_grass04.png');
    this.load.image('checkpoint', 'asset_manifest/assets/downloaded/checkpoint/arrow_white.png');
    this.load.image('barrier', 'asset_manifest/assets/downloaded/barrier/barrier_red_race.png');
    this.load.image('cone', 'asset_manifest/assets/downloaded/cone/cone_straight.png');
    this.load.image('skid_particle', 'asset_manifest/assets/downloaded/skid_particle/skidmark_long_1.png');
    this.load.image('dust_particle', 'asset_manifest/assets/downloaded/dust_particle/tires_white.png');
    this.load.image('finish_flag', 'asset_manifest/assets/downloaded/finish_flag/arrow_yellow.png');
    this.load.image('hud_position', 'asset_manifest/assets/downloaded/hud_position/arrow_white.png');
    this.load.image('hud_lap', 'asset_manifest/assets/downloaded/hud_lap/car_blue_small_1.png');
    this.load.image('hud_timer', 'asset_manifest/assets/downloaded/hud_timer/arrow_white.png');
    this.load.image('hud_minimap', 'asset_manifest/assets/downloaded/hud_minimap/arrow_white.png');
    this.load.image('hud_best_lap', 'asset_manifest/assets/downloaded/hud_best_lap/arrow_white.png');
    this.load.audio('sfx_engine', 'asset_manifest/assets/downloaded/sfx_engine/drop_001.ogg');
    this.load.audio('sfx_crash', 'asset_manifest/assets/downloaded/sfx_crash/click_001.ogg');
    this.load.audio('sfx_horn', 'asset_manifest/assets/downloaded/sfx_horn/click_002.ogg');
    this.load.audio('sfx_select', 'asset_manifest/assets/downloaded/sfx_select/select_001.ogg');
  }

  create() {
    applyKnobs(this.cache.json.get('config') || {});
    this.scene.start('main_menu');
  }

  update() {}
}
