import Phaser from 'phaser';
import { SCENE_KEYS } from './main';

const A = 'asset_manifest/assets/downloaded';

/** Catalog of every downloadable asset, keyed by entity id. */
export const ASSET_CATALOG: Record<string, { type: 'image' | 'audio'; path: string }> = {
  player_ship: { type: 'image', path: `${A}/player_ship/playerShip1_blue.png` },
  player_ship_damaged: { type: 'image', path: `${A}/player_ship_damaged/playerShip1_damage2.png` },
  player_shield: { type: 'image', path: `${A}/player_shield/shield1.png` },
  thruster: { type: 'image', path: `${A}/thruster/fire08.png` },
  powerup_bolt: { type: 'image', path: `${A}/powerup_bolt/powerupBlue_bolt.png` },
  powerup_shield: { type: 'image', path: `${A}/powerup_shield/powerupGreen_shield.png` },
  powerup_star: { type: 'image', path: `${A}/powerup_star/star_gold.png` },
  enemy_fighter: { type: 'image', path: `${A}/enemy_fighter/enemyBlack1.png` },
  enemy_scout: { type: 'image', path: `${A}/enemy_scout/enemyRed2.png` },
  enemy_heavy: { type: 'image', path: `${A}/enemy_heavy/enemyGreen4.png` },
  enemy_ufo: { type: 'image', path: `${A}/enemy_ufo/ufoRed.png` },
  laser_player: { type: 'image', path: `${A}/laser_player/laserBlue01.png` },
  laser_enemy: { type: 'image', path: `${A}/laser_enemy/laserRed01.png` },
  laser_hit: { type: 'image', path: `${A}/laser_hit/laserBlue08.png` },
  meteor_big: { type: 'image', path: `${A}/meteor_big/meteorBrown_big1.png` },
  meteor_med: { type: 'image', path: `${A}/meteor_med/meteorBrown_med1.png` },
  meteor_small: { type: 'image', path: `${A}/meteor_small/meteorBrown_small1.png` },
  background: { type: 'image', path: `${A}/background/darkPurple.png` },
  background_alt: { type: 'image', path: `${A}/background_alt/blue.png` },
  star_particle: { type: 'image', path: `${A}/star_particle/star1.png` },
  explosion: { type: 'image', path: `${A}/explosion/fire17.png` },
  hud_life: { type: 'image', path: `${A}/hud_life/playerLife1_blue.png` },
  hint_runner_bug: { type: 'image', path: `${A}/hint_runner_bug/bug%20ani.png` },
  hint_tank_bug: { type: 'image', path: `${A}/hint_tank_bug/bug%20ani.png` },
  sfx_laser: { type: 'audio', path: `${A}/sfx_laser/sfx_laser1.ogg` },
  sfx_enemy_laser: { type: 'audio', path: `${A}/sfx_enemy_laser/sfx_laser2.ogg` },
  sfx_explode: { type: 'audio', path: `${A}/sfx_explode/sfx_zap.ogg` },
  sfx_powerup: { type: 'audio', path: `${A}/sfx_powerup/sfx_shieldUp.ogg` },
  sfx_hurt: { type: 'audio', path: `${A}/sfx_hurt/sfx_shieldDown.ogg` },
  sfx_lose: { type: 'audio', path: `${A}/sfx_lose/sfx_lose.ogg` },
  sfx_select: { type: 'audio', path: `${A}/sfx_select/sfx_twoTone.ogg` },
};

export class BootScene extends Phaser.Scene {  preload() {
    const { width, height } = this.scale;
    this.add.tileSprite(0, 0, width, height, 'background').setOrigin(0);
    this.add.text(width / 2, height / 2 - 40, 'HIVE BREAKER', {
      fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '48px', color: '#ffe47a',
      stroke: '#0b0820', strokeThickness: 8,
    }).setOrigin(0.5);
    const barText = this.add.text(width / 2, height / 2 + 30, 'LOADING 0%', {
      fontFamily: 'Arial, sans-serif', fontSize: '20px', color: '#ffffff',
    }).setOrigin(0.5);

    this.load.on('progress', (p: number) => {
      barText.setText('LOADING ' + Math.round(p * 100) + '%');
    });

    for (const [key, entry] of Object.entries(ASSET_CATALOG)) {
      if (this.textures.exists(key) || this.cache.audio.exists(key)) continue;
      if (entry.type === 'image') this.load.image(key, entry.path);
      else this.load.audio(key, entry.path);
    }
    this.load.on('filecomplete', () => { this.loadedCount += 1; });
    this.load.on('loaderror', (file: any) => {
      this.failedKeys.push(String(file?.key ?? 'unknown'));
    });
  }

  create() {
    // Guard: if critical textures failed, still proceed — scenes must check
    // texture existence before use, but log the failure for diagnostics.
    if (this.failedKeys.length) {
      console.warn('[BootScene] failed assets:', this.failedKeys.join(', '));
    }
    this.registry.set('assetsFailed', this.failedKeys);
    this.scene.start(SCENE_KEYS.mainMenu);
  }

  update(time: number, delta: number) {
    // Preloader has no per-frame logic beyond Phaser's own loader; keep the
    // tick minimal but real (loader progress is event-driven above).
    if (this.load && this.load.isLoading) {
      this.registry.set('loadProgress', this.load.progress);
    }
  }

  private loadedCount = 0;
  private failedKeys: string[] = [];

  constructor() { super(SCENE_KEYS.preloader); }

  

  

  
}