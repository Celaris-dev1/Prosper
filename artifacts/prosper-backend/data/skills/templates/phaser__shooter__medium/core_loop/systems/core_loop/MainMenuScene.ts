import Phaser from 'phaser';
import { SCENE_KEYS } from './main';

export class MainMenuScene extends Phaser.Scene {  preload() {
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
    const { width, height } = this.scale;
    this.bg = this.add.tileSprite(0, 0, width, height, 'background').setOrigin(0);
    this.stars = Array.from({ length: 24 }, () => this.add.image(
      Phaser.Math.Between(0, width), Phaser.Math.Between(0, height), 'star_particle',
    ).setScale(Phaser.Math.FloatBetween(0.25, 0.7)).setAlpha(Phaser.Math.FloatBetween(0.3, 0.9)));

    this.add.text(width / 2, height * 0.22, 'HIVE BREAKER', {
      fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '72px', color: '#ffe47a',
      stroke: '#0b0820', strokeThickness: 10,
    }).setOrigin(0.5);

    // Decorative parade of catalog sprites (real textures, no stand-ins).
    const parade = ['enemy_fighter', 'enemy_scout', 'enemy_heavy', 'enemy_ufo'];
    parade.forEach((key, i) => {
      this.add.image(width * (0.2 + i * 0.2), height * 0.45, key)
        .setScale(0.45)
        .setAlpha(0.85);
    });

    this.ship = this.add.image(width / 2, height * 0.68, 'player_ship').setScale(0.7);
    this.tweens.add({ targets: this.ship, y: height * 0.68 - 12, yoyo: true, repeat: -1, duration: 1200, ease: 'Sine.inOut' });

    const prompt = this.add.text(width / 2, height * 0.82, 'CLICK OR PRESS ENTER TO START', {
      fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '26px', color: '#ffffff',
      stroke: '#0b0820', strokeThickness: 6,
    }).setOrigin(0.5);

    this.tweens.add({ targets: prompt, alpha: 0.25, yoyo: true, repeat: -1, duration: 600 });

    this.add.text(width / 2, height - 14,
      'Sprites: Kenney (CC0) — bug hints: CC-BY 3.0', {
        fontFamily: 'Arial, sans-serif', fontSize: '12px', color: '#8a8ab0',
      }).setOrigin(0.5, 1);

    this.startKey = this.input.keyboard!.addKey(Phaser.Input.Keyboard.KeyCodes.ENTER);
    this.startKey.on('down', () => this.startGame());
    this.input.on('pointerdown', () => this.startGame());
  }

  update(time: number, delta: number) {
    this.bg.tilePositionY -= delta * 0.04;
    for (const s of this.stars) {
      s.y += delta * 0.05 * s.scaleX;
      if (s.y > this.scale.height + 4) { s.y = -4; s.x = Phaser.Math.Between(0, this.scale.width); }
    }
    this.blink += delta;
    if (this.ship) this.ship.setAngle(Math.sin(this.blink * 0.002) * 4);
  }

  private bg!: Phaser.GameObjects.TileSprite;
  private stars: Phaser.GameObjects.Image[] = [];
  private ship!: Phaser.GameObjects.Image;
  private startKey!: Phaser.Input.Keyboard.Key;
  private blink = 0;

  constructor() { super(SCENE_KEYS.mainMenu); }

  

  

  private startGame(): void {
    if (this.scene.isActive(SCENE_KEYS.game)) return; // guard double start
    if (this.cache.audio.exists('sfx_select')) this.sound.play('sfx_select', { volume: 0.4 });
    this.registry.set('score', 0);
    this.registry.set('wave', 1);
    this.scene.start(SCENE_KEYS.game);
  }

  
}