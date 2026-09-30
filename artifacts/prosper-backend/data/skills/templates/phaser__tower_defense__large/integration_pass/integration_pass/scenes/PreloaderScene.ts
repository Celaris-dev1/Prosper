import Phaser from 'phaser';

export class PreloaderScene extends Phaser.Scene {
  constructor() {
    super('preloader');
  }

  preload() {
    const { width, height } = this.scale;
    const bar = this.add.rectangle(width / 2 - 150, height / 2, 4, 16, 0x7cfc00).setOrigin(0, 0.5);
    this.add.rectangle(width / 2, height / 2, 304, 20).setStrokeStyle(2, 0xffffff);
    this.load.on('progress', (p: number) => { bar.width = 4 + 296 * p; });
    this.load.on('loaderror', (f: any) => console.warn('[preloader] missing asset', f && f.key));
    this.load.image('enemy_boss', 'asset_manifest/assets/downloaded/enemy_boss/towerDefense_tile271.png');
    this.load.image('enemy_brown', 'asset_manifest/assets/downloaded/enemy_brown/towerDefense_tile247.png');
    this.load.image('enemy_green', 'asset_manifest/assets/downloaded/enemy_green/towerDefense_tile245.png');
    this.load.image('enemy_grey', 'asset_manifest/assets/downloaded/enemy_grey/towerDefense_tile248.png');
    this.load.image('enemy_red', 'asset_manifest/assets/downloaded/enemy_red/towerDefense_tile246.png');
    this.load.image('enemy_tank_green', 'asset_manifest/assets/downloaded/enemy_tank_green/towerDefense_tile268.png');
    this.load.image('enemy_tank_sand', 'asset_manifest/assets/downloaded/enemy_tank_sand/towerDefense_tile269.png');
    this.load.image('explosion_1', 'asset_manifest/assets/downloaded/explosion_1/towerDefense_tile019.png');
    this.load.image('explosion_2', 'asset_manifest/assets/downloaded/explosion_2/towerDefense_tile020.png');
    this.load.image('explosion_3', 'asset_manifest/assets/downloaded/explosion_3/towerDefense_tile021.png');
    this.load.image('fire_1', 'asset_manifest/assets/downloaded/fire_1/towerDefense_tile295.png');
    this.load.image('fire_2', 'asset_manifest/assets/downloaded/fire_2/towerDefense_tile296.png');
    this.load.image('fire_3', 'asset_manifest/assets/downloaded/fire_3/towerDefense_tile297.png');
    this.load.image('fire_4', 'asset_manifest/assets/downloaded/fire_4/towerDefense_tile298.png');
    this.load.image('projectile_bullet', 'asset_manifest/assets/downloaded/projectile_bullet/towerDefense_tile272.png');
    this.load.image('projectile_rocket', 'asset_manifest/assets/downloaded/projectile_rocket/towerDefense_tile251.png');
    this.load.image('projectile_shell', 'asset_manifest/assets/downloaded/projectile_shell/towerDefense_tile274.png');
    this.load.image('tank_turret_green', 'asset_manifest/assets/downloaded/tank_turret_green/towerDefense_tile249.png');
    this.load.image('tank_turret_sand', 'asset_manifest/assets/downloaded/tank_turret_sand/towerDefense_tile250.png');
    this.load.image('tile_build_pad', 'asset_manifest/assets/downloaded/tile_build_pad/towerDefense_tile038.png');
    this.load.image('tile_bush_a', 'asset_manifest/assets/downloaded/tile_bush_a/towerDefense_tile130.png');
    this.load.image('tile_bush_b', 'asset_manifest/assets/downloaded/tile_bush_b/towerDefense_tile131.png');
    this.load.image('tile_dirt_path', 'asset_manifest/assets/downloaded/tile_dirt_path/towerDefense_tile050.png');
    this.load.image('tile_grass', 'asset_manifest/assets/downloaded/tile_grass/towerDefense_tile024.png');
    this.load.image('tile_rock_a', 'asset_manifest/assets/downloaded/tile_rock_a/towerDefense_tile135.png');
    this.load.image('tile_rock_b', 'asset_manifest/assets/downloaded/tile_rock_b/towerDefense_tile136.png');
    this.load.image('tower_base', 'asset_manifest/assets/downloaded/tower_base/towerDefense_tile181.png');
    this.load.image('turret_cannon', 'asset_manifest/assets/downloaded/turret_cannon/towerDefense_tile205.png');
    this.load.image('turret_frost', 'asset_manifest/assets/downloaded/turret_frost/towerDefense_tile206.png');
    this.load.image('turret_gun', 'asset_manifest/assets/downloaded/turret_gun/towerDefense_tile203.png');
    this.load.audio('sfx_click', 'asset_manifest/assets/downloaded/sfx_click/click_001.ogg');
    this.load.audio('sfx_confirm', 'asset_manifest/assets/downloaded/sfx_confirm/confirmation_001.ogg');
    this.load.audio('sfx_explode', 'asset_manifest/assets/downloaded/sfx_explode/glass_001.ogg');
    this.load.audio('sfx_gold', 'asset_manifest/assets/downloaded/sfx_gold/drop_001.ogg');
    this.load.audio('sfx_select', 'asset_manifest/assets/downloaded/sfx_select/select_001.ogg');
    this.load.audio('sfx_upgrade', 'asset_manifest/assets/downloaded/sfx_upgrade/maximize_002.ogg');
    this.load.image('hint_mountain_background', 'asset_manifest/assets/downloaded/hint_mountain_background/Mountains.jpg');
    this.load.image('hint_keep_sprite', 'asset_manifest/assets/downloaded/hint_keep_sprite/Walk_1.gif');
  }

  create() {
    this.scene.start('main_menu');
  }

  update() {}
}
