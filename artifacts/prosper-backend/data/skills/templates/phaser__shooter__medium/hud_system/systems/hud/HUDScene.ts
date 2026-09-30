import Phaser from 'phaser';

import {
  clampDisplay,
  formatNumber,
  HUD_COLORS,
  HUD_DEPTH,
  HUD_LAYOUT,
  HUD_TIMING,
} from './constants';
import { HealthBar } from './health_bar';
import { ScoreDisplay, createScoreTextStyle } from './score_display';
import { WaveDisplay, createWaveTextStyle } from './wave_display';
import {
  flashScreen,
  shakeCamera,
  spawnFloatingText,
  pulseOverlay,
  HUDEffectContext,
} from './effects';

export class HUDScene extends Phaser.Scene {  preload() {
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
    const graphics = this.add.graphics();
    this.healthBar = new HealthBar(graphics, 100);

    const scoreText = this.add.text(0, 0, '', createScoreTextStyle());
    this.scoreDisplay = new ScoreDisplay(scoreText);

    const waveText = this.add.text(0, 0, '', createWaveTextStyle());
    this.waveDisplay = new WaveDisplay(waveText);

    const bg = this.add.rectangle(
      HUD_LAYOUT.margin / 2,
      HUD_LAYOUT.margin / 2,
      HUD_LAYOUT.healthBarWidth + HUD_LAYOUT.margin,
      HUD_LAYOUT.waveY + 24,
      HUD_COLORS.background,
      0.4
    );
    bg.setOrigin(0, 0);
    bg.setDepth(HUD_DEPTH.background);
  }

  update(_time: number, _delta: number) {
    // Deterministic scaffold (v1.txt §1.2). Replace with per-frame logic.
    // The body MUST do real work — input polling, movement, collision, scoring,
    // or wired helper calls. An empty body is rejected at merge as a dead stub.
  }

  private healthBar!: HealthBar;
  private scoreDisplay!: ScoreDisplay;
  private waveDisplay!: WaveDisplay;

  constructor() {
    super({ key: 'game' });
  }

  

  setHealth(value: number, maximum?: number): void {
    if (maximum !== undefined && maximum > 0) {
      this.healthBar.setMaximum(maximum);
    }
    this.healthBar.setValue(clampDisplay(value, 0, this.healthBar.getValue() + Math.abs(value)));
  }

  addScore(points: number): void {
    this.scoreDisplay.add(points);
    if (points > 0) {
      const ctx = this.effectContext();
      spawnFloatingText(
        ctx,
        this.scale.width / 2,
        this.scale.height / 2,
        '+' + formatNumber(points),
        HUD_COLORS.score
      );
    }
  }

  setWave(wave: number, totalWaves?: number): void {
    if (totalWaves !== undefined) {
      this.waveDisplay.setTotalWaves(totalWaves);
    }
    this.waveDisplay.setWave(wave);
  }

  onDamage(): void {
    const ctx = this.effectContext();
    flashScreen(ctx);
    shakeCamera(ctx);
  }

  onWaveStart(wave: number): void {
    this.setWave(wave);
    const ctx = this.effectContext();
    spawnFloatingText(
      ctx,
      this.scale.width / 2,
      this.scale.height / 3,
      'WAVE ' + formatNumber(wave),
      HUD_COLORS.wave
    );
  }

  onDanger(): void {
    pulseOverlay(this.effectContext(), this.scale.width, this.scale.height);
  }

  private effectContext(): HUDEffectContext {
    return {
      addRectangle: (x, y, w, h, color, alpha) =>
        this.add.rectangle(x, y, w, h, color, alpha),
      addText: (x, y, t, style) => this.add.text(x, y, t, style),
      tweens: this.tweens,
      cameras: this.cameras,
    };
  }
}