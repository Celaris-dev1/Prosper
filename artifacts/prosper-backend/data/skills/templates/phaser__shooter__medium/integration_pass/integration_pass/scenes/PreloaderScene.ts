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
    this.load.image('player_ship', 'asset_manifest/assets/downloaded/player_ship/playerShip1_blue.png');
    this.load.image('player_ship_damaged', 'asset_manifest/assets/downloaded/player_ship_damaged/playerShip1_damage2.png');
    this.load.image('player_shield', 'asset_manifest/assets/downloaded/player_shield/shield1.png');
    this.load.image('thruster', 'asset_manifest/assets/downloaded/thruster/fire08.png');
    this.load.image('powerup_bolt', 'asset_manifest/assets/downloaded/powerup_bolt/powerupBlue_bolt.png');
    this.load.image('powerup_shield', 'asset_manifest/assets/downloaded/powerup_shield/powerupGreen_shield.png');
    this.load.image('powerup_star', 'asset_manifest/assets/downloaded/powerup_star/star_gold.png');
    this.load.image('enemy_fighter', 'asset_manifest/assets/downloaded/enemy_fighter/enemyBlack1.png');
    this.load.image('enemy_scout', 'asset_manifest/assets/downloaded/enemy_scout/enemyRed2.png');
    this.load.image('enemy_heavy', 'asset_manifest/assets/downloaded/enemy_heavy/enemyGreen4.png');
    this.load.image('enemy_ufo', 'asset_manifest/assets/downloaded/enemy_ufo/ufoRed.png');
    this.load.image('laser_player', 'asset_manifest/assets/downloaded/laser_player/laserBlue01.png');
    this.load.image('laser_enemy', 'asset_manifest/assets/downloaded/laser_enemy/laserRed01.png');
    this.load.image('laser_hit', 'asset_manifest/assets/downloaded/laser_hit/laserBlue08.png');
    this.load.image('meteor_big', 'asset_manifest/assets/downloaded/meteor_big/meteorBrown_big1.png');
    this.load.image('meteor_med', 'asset_manifest/assets/downloaded/meteor_med/meteorBrown_med1.png');
    this.load.image('meteor_small', 'asset_manifest/assets/downloaded/meteor_small/meteorBrown_small1.png');
    this.load.image('background', 'asset_manifest/assets/downloaded/background/darkPurple.png');
    this.load.image('background_alt', 'asset_manifest/assets/downloaded/background_alt/blue.png');
    this.load.image('star_particle', 'asset_manifest/assets/downloaded/star_particle/star1.png');
    this.load.image('explosion', 'asset_manifest/assets/downloaded/explosion/fire17.png');
    this.load.image('hud_life', 'asset_manifest/assets/downloaded/hud_life/playerLife1_blue.png');
    this.load.audio('sfx_laser', 'asset_manifest/assets/downloaded/sfx_laser/sfx_laser1.ogg');
    this.load.audio('sfx_enemy_laser', 'asset_manifest/assets/downloaded/sfx_enemy_laser/sfx_laser2.ogg');
    this.load.audio('sfx_explode', 'asset_manifest/assets/downloaded/sfx_explode/sfx_zap.ogg');
    this.load.audio('sfx_powerup', 'asset_manifest/assets/downloaded/sfx_powerup/sfx_shieldUp.ogg');
    this.load.audio('sfx_hurt', 'asset_manifest/assets/downloaded/sfx_hurt/sfx_shieldDown.ogg');
    this.load.audio('sfx_lose', 'asset_manifest/assets/downloaded/sfx_lose/sfx_lose.ogg');
    this.load.audio('sfx_select', 'asset_manifest/assets/downloaded/sfx_select/sfx_twoTone.ogg');
    this.load.image('hint_runner_bug', 'asset_manifest/assets/downloaded/hint_runner_bug/bug_ani.png');
    this.load.image('hint_tank_bug', 'asset_manifest/assets/downloaded/hint_tank_bug/bug_ani.png');
  }

  create() {
    this.scene.start('main_menu');
  }

  update() {}
}
