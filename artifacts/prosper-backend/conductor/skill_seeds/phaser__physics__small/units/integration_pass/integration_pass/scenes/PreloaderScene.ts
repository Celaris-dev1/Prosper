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
    this.load.image('projectile', 'asset_manifest/assets/downloaded/projectile/blue_alien.png');
    this.load.image('enemy_alien', 'asset_manifest/assets/downloaded/enemy_alien/alien.png');
    this.load.image('slingshot', 'asset_manifest/assets/downloaded/slingshot/sling.png');
    this.load.image('ground', 'asset_manifest/assets/downloaded/ground/ground.png');
    this.load.image('background', 'asset_manifest/assets/downloaded/background/bg.png');
    this.load.image('star_filled', 'asset_manifest/assets/downloaded/star_filled/star.png');
    this.load.image('star_empty', 'asset_manifest/assets/downloaded/star_empty/star_empty.png');
    this.load.image('explosion', 'asset_manifest/assets/downloaded/explosion/explosion.png');
    this.load.image('trajectory_dot', 'asset_manifest/assets/downloaded/trajectory_dot/dot.png');
    this.load.image('debris_wood', 'asset_manifest/assets/downloaded/debris_wood/debris.png');
    this.load.image('debris_stone', 'asset_manifest/assets/downloaded/debris_stone/debris.png');
    this.load.image('wood_small', 'asset_manifest/assets/downloaded/wood_small/wood.png');
    this.load.image('wood_med', 'asset_manifest/assets/downloaded/wood_med/wood.png');
    this.load.image('wood_large', 'asset_manifest/assets/downloaded/wood_large/wood.png');
    this.load.image('wood_small_damaged', 'asset_manifest/assets/downloaded/wood_small_damaged/wood_damaged.png');
    this.load.image('wood_med_damaged', 'asset_manifest/assets/downloaded/wood_med_damaged/wood_damaged.png');
    this.load.image('wood_large_damaged', 'asset_manifest/assets/downloaded/wood_large_damaged/wood_damaged.png');
    this.load.image('stone_small', 'asset_manifest/assets/downloaded/stone_small/stone.png');
    this.load.image('stone_med', 'asset_manifest/assets/downloaded/stone_med/stone.png');
    this.load.image('stone_large', 'asset_manifest/assets/downloaded/stone_large/stone.png');
    this.load.image('stone_small_damaged', 'asset_manifest/assets/downloaded/stone_small_damaged/stone_damaged.png');
    this.load.image('stone_med_damaged', 'asset_manifest/assets/downloaded/stone_med_damaged/stone_damaged.png');
    this.load.image('stone_large_damaged', 'asset_manifest/assets/downloaded/stone_large_damaged/stone_damaged.png');
    this.load.image('glass_small', 'asset_manifest/assets/downloaded/glass_small/glass.png');
    this.load.image('glass_med', 'asset_manifest/assets/downloaded/glass_med/glass.png');
    this.load.image('glass_large', 'asset_manifest/assets/downloaded/glass_large/glass.png');
    this.load.image('glass_small_damaged', 'asset_manifest/assets/downloaded/glass_small_damaged/glass_damaged.png');
    this.load.image('glass_med_damaged', 'asset_manifest/assets/downloaded/glass_med_damaged/glass_damaged.png');
    this.load.image('glass_large_damaged', 'asset_manifest/assets/downloaded/glass_large_damaged/glass_damaged.png');
    this.load.image('wood_square', 'asset_manifest/assets/downloaded/element_wood/square.png');
    this.load.image('wood_square_damaged', 'asset_manifest/assets/downloaded/element_wood/square_damaged.png');
    this.load.image('wood_plank_med', 'asset_manifest/assets/downloaded/element_wood/plank_med.png');
    this.load.image('wood_plank_large', 'asset_manifest/assets/downloaded/element_wood/plank_large.png');
    this.load.image('wood_post', 'asset_manifest/assets/downloaded/element_wood/post.png');
    this.load.image('wood_plank_med_damaged', 'asset_manifest/assets/downloaded/element_wood/plank_med_damaged.png');
    this.load.image('wood_plank_large_damaged', 'asset_manifest/assets/downloaded/element_wood/plank_large_damaged.png');
    this.load.image('stone_square', 'asset_manifest/assets/downloaded/element_stone/square.png');
    this.load.image('stone_square_damaged', 'asset_manifest/assets/downloaded/element_stone/square_damaged.png');
    this.load.image('stone_plank_med', 'asset_manifest/assets/downloaded/element_stone/plank_med.png');
    this.load.image('stone_plank_large', 'asset_manifest/assets/downloaded/element_stone/plank_large.png');
    this.load.image('stone_post', 'asset_manifest/assets/downloaded/element_stone/post.png');
    this.load.image('stone_plank_med_damaged', 'asset_manifest/assets/downloaded/element_stone/plank_med_damaged.png');
    this.load.image('stone_plank_large_damaged', 'asset_manifest/assets/downloaded/element_stone/plank_large_damaged.png');
    this.load.image('glass_square', 'asset_manifest/assets/downloaded/element_glass/square.png');
    this.load.image('glass_square_damaged', 'asset_manifest/assets/downloaded/element_glass/square_damaged.png');
    this.load.image('glass_plank_med', 'asset_manifest/assets/downloaded/element_glass/plank_med.png');
    this.load.image('glass_plank_large', 'asset_manifest/assets/downloaded/element_glass/plank_large.png');

    this.load.image('glass_post', 'asset_manifest/assets/downloaded/element_glass/post.png');
    this.load.image('enemy_green', 'asset_manifest/assets/downloaded/element_wood/enemy_green.png');
    this.load.image('enemy_pink', 'asset_manifest/assets/downloaded/element_wood/enemy_pink.png');
    this.load.image('enemy_beige', 'asset_manifest/assets/downloaded/element_wood/enemy_beige.png');
    this.load.image('enemy_blue', 'asset_manifest/assets/downloaded/element_wood/enemy_blue.png');
    this.load.audio('sfx_launch', 'asset_manifest/assets/downloaded/sfx_launch/launch.ogg');
    this.load.audio('sfx_release', 'asset_manifest/assets/downloaded/sfx_release/release.ogg');
    this.load.audio('sfx_break', 'asset_manifest/assets/downloaded/sfx_break/break.ogg');
    this.load.audio('sfx_hit', 'asset_manifest/assets/downloaded/sfx_hit/hit.ogg');
    this.load.audio('sfx_die', 'asset_manifest/assets/downloaded/sfx_die/die.ogg');
    this.load.audio('sfx_win', 'asset_manifest/assets/downloaded/sfx_win/win.ogg');
    this.load.audio('sfx_lose', 'asset_manifest/assets/downloaded/sfx_lose/lose.ogg');
    this.load.audio('sfx_select', 'asset_manifest/assets/downloaded/sfx_select/select.ogg');
    this.load.audio('sfx_powerup', 'asset_manifest/assets/downloaded/sfx_powerup/powerup.ogg');
    this.load.audio('sfx_music', 'asset_manifest/assets/downloaded/sfx_music/music.ogg');
  }

  create() {
    applyKnobs(this.cache.json.get('config') || {});
    this.scene.start('main_menu');
  }

  update() {}
}
