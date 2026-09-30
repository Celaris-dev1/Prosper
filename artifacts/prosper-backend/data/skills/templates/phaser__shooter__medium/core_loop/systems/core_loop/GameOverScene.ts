import Phaser from 'phaser';
import { SCENE_KEYS } from './main';

export interface RunResult {
  score: number;
  wave: number;
  won: boolean;
}

export function readBestScore(): number {
  try { return Number(localStorage.getItem('hive_breaker_best')) || 0; } catch { return 0; }
}

export function saveBestScore(score: number): void {
  try { if (score > readBestScore()) localStorage.setItem('hive_breaker_best', String(score)); } catch { /* storage blocked */ }
}

/** Shared result-scene body: score/wave display, retry + menu actions. */
export function buildResultUi(
  scene: Phaser.Scene,
  opts: { title: string; titleColor: string; result: RunResult },
): void {
  const { width, height } = scene.scale;
  scene.add.tileSprite(0, 0, width, height, 'background_alt').setOrigin(0).setAlpha(0.6).setDepth(-10);

  scene.add.text(width / 2, height * 0.24, opts.title, {
    fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '64px', color: opts.titleColor,
    stroke: '#0b0820', strokeThickness: 10,
  }).setOrigin(0.5).setDepth(10);

  const style = {
    fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '30px', color: '#ffffff',
    stroke: '#0b0820', strokeThickness: 6,
  };
  scene.add.text(width / 2, height * 0.42, 'SCORE  ' + opts.result.score, style).setOrigin(0.5).setDepth(10);
  scene.add.text(width / 2, height * 0.50, 'WAVE  ' + opts.result.wave, style).setOrigin(0.5).setDepth(10);
  scene.add.text(width / 2, height * 0.58, 'BEST  ' + readBestScore(), { ...style, fontSize: '20px', color: '#ffe47a' }).setOrigin(0.5).setDepth(10);

  const mkButton = (label: string, y: number, onClick: () => void) => {
    const txt = scene.add.text(width / 2, y, label, {
      fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '26px', color: '#0b0820',
      backgroundColor: '#ffe47a', padding: { x: 24, y: 10 },
    }).setOrigin(0.5).setDepth(10).setInteractive({ useHandCursor: true });
    txt.on('pointerover', () => txt.setScale(1.08));
    txt.on('pointerout', () => txt.setScale(1));
    txt.on('pointerdown', () => {
      if (scene.cache.audio.exists('sfx_select')) scene.sound.play('sfx_select', { volume: 0.4 });
      onClick();
    });
    return txt;
  };

  mkButton('RETRY', height * 0.72, () => {
    if (scene.scene.isActive(SCENE_KEYS.game)) return;
    scene.registry.set('score', 0);
    scene.registry.set('wave', 1);
    scene.scene.start(SCENE_KEYS.game);
  });
  mkButton('MAIN MENU', height * 0.82, () => scene.scene.start(SCENE_KEYS.mainMenu));
}

export class GameOverScene extends Phaser.Scene {  preload() {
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
    this.load.image('hint_runner_bug', 'asset_manifest/assets/downloaded/hint_runner_bug/bug%20ani.png');
    this.load.image('hint_tank_bug', 'asset_manifest/assets/downloaded/hint_tank_bug/bug%20ani.png');
  }

  create() {
    if (this.cache.audio.exists('sfx_lose')) this.sound.play('sfx_lose', { volume: 0.5 });
    buildResultUi(this, { title: 'HIVE OVERRUN', titleColor: '#ff6a6a', result: this.result });

    // Drifting wreckage rendered with catalog textures.
    const { width, height } = this.scale;
    this.debris = Array.from({ length: 8 }, () => {
      const key = Phaser.Utils.Array.GetRandom(['meteor_small', 'meteor_med', 'explosion']);
      const img = this.add.image(Phaser.Math.Between(0, width), Phaser.Math.Between(0, height), key)
        .setScale(Phaser.Math.FloatBetween(0.3, 0.8)).setAlpha(0.7).setDepth(-5);
      this.tweens.add({ targets: img, y: img.y + Phaser.Math.Between(60, 160), duration: Phaser.Math.Between(4000, 9000), repeat: -1, yoyo: true });
      return img;
    });
  }

  update(time: number, delta: number) {
    for (const d of this.debris) {
      d.x -= delta * 0.02 * d.scaleX;
      if (d.x < -40) d.x = this.scale.width + 40;
    }
  }

  private result: RunResult = { score: 0, wave: 1, won: false };
  private debris: Phaser.GameObjects.Image[] = [];

  constructor() { super(SCENE_KEYS.gameOver); }

  

  init(data: Partial<RunResult>): void {
    const score = Number(data?.score);
    const wave = Number(data?.wave);
    this.result = {
      score: Number.isFinite(score) ? Math.max(0, Math.floor(score)) : Number(this.registry.get('score')) || 0,
      wave: Number.isFinite(wave) ? Math.max(1, Math.floor(wave)) : Number(this.registry.get('wave')) || 1,
      won: false,
    };
    saveBestScore(this.result.score);
  }

  

  
}