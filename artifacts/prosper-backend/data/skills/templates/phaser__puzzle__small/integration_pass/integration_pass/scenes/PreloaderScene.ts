import Phaser from 'phaser';
import { applyKnobs } from '../glue';

export class PreloaderScene extends Phaser.Scene {
  constructor() {
    super('preloader');
  }

  preload() {
    this.load.json('config', 'asset_manifest/config.json');
    const { width, height } = this.scale;
    const bar = this.add.rectangle(width / 2 - 150, height / 2, 4, 16, 0xffd83d).setOrigin(0, 0.5);
    this.add.rectangle(width / 2, height / 2, 304, 20).setStrokeStyle(2, 0xffffff);
    this.load.on('progress', (p: number) => { bar.width = 4 + 296 * p; });
    this.load.on('loaderror', (f: any) => console.warn('[preloader] missing asset', f && f.key));
    this.load.image('tile_blue', 'asset_manifest/assets/downloaded/tile_blue/element_blue_square.png');
    this.load.image('tile_green', 'asset_manifest/assets/downloaded/tile_green/element_green_square.png');
    this.load.image('tile_grey', 'asset_manifest/assets/downloaded/tile_grey/element_grey_square.png');
    this.load.image('tile_purple', 'asset_manifest/assets/downloaded/tile_purple/element_purple_square.png');
    this.load.image('tile_red', 'asset_manifest/assets/downloaded/tile_red/element_red_square.png');
    this.load.image('tile_yellow', 'asset_manifest/assets/downloaded/tile_yellow/element_yellow_square.png');
    this.load.image('background', 'asset_manifest/assets/downloaded/background/hud_board_bg.png');
    this.load.image('particle', 'asset_manifest/assets/downloaded/particle/particleStar.png');
    this.load.audio('sfx_match', 'asset_manifest/assets/downloaded/sfx_match/pluck_001.ogg');
    this.load.audio('sfx_drop', 'asset_manifest/assets/downloaded/sfx_drop/drop_001.ogg');
    this.load.audio('sfx_select', 'asset_manifest/assets/downloaded/sfx_select/select_003.ogg');
    this.load.audio('sfx_win', 'asset_manifest/assets/downloaded/sfx_win/confirmation_002.ogg');
    this.load.audio('sfx_lose', 'asset_manifest/assets/downloaded/sfx_lose/error_006.ogg');
  }

  create() {
    applyKnobs(this.cache.json.get('config') || {});
    this.scene.start('main_menu');
  }

  update() {}
}
