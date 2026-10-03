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

    // Map tiles
    this.load.image('tile_grass', 'asset_manifest/assets/downloaded/tile_grass/towerDefense_tile024.png');
    this.load.image('tile_dirt_path', 'asset_manifest/assets/downloaded/tile_dirt_path/towerDefense_tile050.png');
    this.load.image('tile_build_pad', 'asset_manifest/assets/downloaded/tile_build_pad/towerDefense_tile038.png');
    this.load.image('tile_bush_a', 'asset_manifest/assets/downloaded/tile_bush_a/towerDefense_tile130.png');
    this.load.image('tile_bush_b', 'asset_manifest/assets/downloaded/tile_bush_b/towerDefense_tile131.png');
    this.load.image('tile_rock_a', 'asset_manifest/assets/downloaded/tile_rock_a/towerDefense_tile135.png');
    this.load.image('tile_rock_b', 'asset_manifest/assets/downloaded/tile_rock_b/towerDefense_tile136.png');

    // Towers: base + rotating turrets
    this.load.image('tower_base', 'asset_manifest/assets/downloaded/tower_base/towerDefense_tile181.png');
    this.load.image('turret_gun', 'asset_manifest/assets/downloaded/turret_gun/towerDefense_tile203.png');
    this.load.image('turret_cannon', 'asset_manifest/assets/downloaded/turret_cannon/towerDefense_tile205.png');
    this.load.image('turret_frost', 'asset_manifest/assets/downloaded/turret_frost/towerDefense_tile206.png');

    // Enemies: soldiers
    this.load.image('enemy_green', 'asset_manifest/assets/downloaded/enemy_green/towerDefense_tile245.png');
    this.load.image('enemy_red', 'asset_manifest/assets/downloaded/enemy_red/towerDefense_tile246.png');
    this.load.image('enemy_brown', 'asset_manifest/assets/downloaded/enemy_brown/towerDefense_tile247.png');
    this.load.image('enemy_grey', 'asset_manifest/assets/downloaded/enemy_grey/towerDefense_tile248.png');

    // Enemies: tanks (body + turret)
    this.load.image('enemy_tank_green', 'asset_manifest/assets/downloaded/enemy_tank_green/towerDefense_tile268.png');
    this.load.image('enemy_tank_sand', 'asset_manifest/assets/downloaded/enemy_tank_sand/towerDefense_tile269.png');
    this.load.image('tank_turret_green', 'asset_manifest/assets/downloaded/tank_turret_green/towerDefense_tile249.png');
    this.load.image('tank_turret_sand', 'asset_manifest/assets/downloaded/tank_turret_sand/towerDefense_tile250.png');

    // Enemies: boss
    this.load.image('enemy_boss', 'asset_manifest/assets/downloaded/enemy_boss/towerDefense_tile271.png');

    // Projectiles
    this.load.image('projectile_bullet', 'asset_manifest/assets/downloaded/projectile_bullet/towerDefense_tile272.png');
    this.load.image('projectile_shell', 'asset_manifest/assets/downloaded/projectile_shell/towerDefense_tile274.png');
    this.load.image('projectile_rocket', 'asset_manifest/assets/downloaded/projectile_rocket/towerDefense_tile251.png');

    // Effects: explosions + fire
    this.load.image('explosion_1', 'asset_manifest/assets/downloaded/explosion_1/towerDefense_tile019.png');
    this.load.image('explosion_2', 'asset_manifest/assets/downloaded/explosion_2/towerDefense_tile020.png');
    this.load.image('explosion_3', 'asset_manifest/assets/downloaded/explosion_3/towerDefense_tile021.png');
    this.load.image('fire_1', 'asset_manifest/assets/downloaded/fire_1/towerDefense_tile295.png');
    this.load.image('fire_2', 'asset_manifest/assets/downloaded/fire_2/towerDefense_tile296.png');
    this.load.image('fire_3', 'asset_manifest/assets/downloaded/fire_3/towerDefense_tile297.png');
    this.load.image('fire_4', 'asset_manifest/assets/downloaded/fire_4/towerDefense_tile298.png');

    // SFX
    this.load.audio('sfx_click', 'asset_manifest/assets/downloaded/sfx_click/sfx_click_001.ogg');
    this.load.audio('sfx_confirm', 'asset_manifest/assets/downloaded/sfx_confirm/sfx_confirm_001.ogg');
    this.load.audio('sfx_explode', 'asset_manifest/assets/downloaded/sfx_explode/sfx_explode_001.ogg');
    this.load.audio('sfx_gold', 'asset_manifest/assets/downloaded/sfx_gold/sfx_gold_001.ogg');
    this.load.audio('sfx_upgrade', 'asset_manifest/assets/downloaded/sfx_upgrade/sfx_upgrade_001.ogg');
    this.load.audio('sfx_select', 'asset_manifest/assets/downloaded/sfx_select/sfx_select_001.ogg');
  }

   create() {
    applyKnobs(this.cache.json.get('config') || {});
    this.anims.create({
      key: 'explosion',
      frames: [
        { key: 'explosion_1' }, { key: 'explosion_2' }, { key: 'explosion_3' },
      ],
      frameRate: 15,
      repeat: 0,
    });
    this.anims.create({
      key: 'fire',
      frames: [
        { key: 'fire_1' }, { key: 'fire_2' }, { key: 'fire_3' }, { key: 'fire_4' },
      ],
      frameRate: 10,
      repeat: -1,
    });
    this.scene.start('main_menu');
  }

  update() {}
}
