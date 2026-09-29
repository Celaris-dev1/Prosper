import * as Phaser from 'phaser';
import { sanitizeText } from './HudOverlay.ts';

const ALLOWED_SCENES = ['game', 'game_over', 'main_menu', 'preloader'] as const;

export interface ScoreScreenData {
  score?: number;
  gems?: number;
  playerName?: string;
}

export class ScoreScreen extends Phaser.Scene {  preload() {
    this.load.image('player_idle', 'asset_manifest/assets/downloaded/player_idle/character_beige_idle.png');
    this.load.image('player_walk_a', 'asset_manifest/assets/downloaded/player_walk_a/character_beige_walk_a.png');
    this.load.image('player_walk_b', 'asset_manifest/assets/downloaded/player_walk_b/character_beige_walk_b.png');
    this.load.image('player_jump', 'asset_manifest/assets/downloaded/player_jump/character_beige_jump.png');
    this.load.image('player_hit', 'asset_manifest/assets/downloaded/player_hit/character_beige_hit.png');
    this.load.image('enemy_walk_a', 'asset_manifest/assets/downloaded/enemy_walk_a/slime_normal_walk_a.png');
    this.load.image('enemy_walk_b', 'asset_manifest/assets/downloaded/enemy_walk_b/slime_normal_walk_b.png');
    this.load.image('enemy_flat', 'asset_manifest/assets/downloaded/enemy_flat/slime_normal_flat.png');
    this.load.image('background', 'asset_manifest/assets/downloaded/background/background_color_hills.png');
    this.load.image('background_sky', 'asset_manifest/assets/downloaded/background_sky/background_solid_sky.png');
    this.load.image('coin', 'asset_manifest/assets/downloaded/coin/coin_gold.png');
    this.load.image('coin_side', 'asset_manifest/assets/downloaded/coin_side/coin_gold_side.png');
    this.load.image('spikes', 'asset_manifest/assets/downloaded/spikes/spikes.png');
    this.load.image('ground_top', 'asset_manifest/assets/downloaded/ground_top/terrain_grass_block_top.png');
    this.load.image('ground_fill', 'asset_manifest/assets/downloaded/ground_fill/terrain_grass_block_center.png');
    this.load.image('platform_left', 'asset_manifest/assets/downloaded/platform_left/terrain_grass_horizontal_left.png');
    this.load.image('platform_mid', 'asset_manifest/assets/downloaded/platform_mid/terrain_grass_horizontal_middle.png');
    this.load.image('platform_right', 'asset_manifest/assets/downloaded/platform_right/terrain_grass_horizontal_right.png');
    this.load.image('hud_heart', 'asset_manifest/assets/downloaded/hud_heart/hud_heart.png');
    this.load.image('hud_heart_empty', 'asset_manifest/assets/downloaded/hud_heart_empty/hud_heart_empty.png');
    this.load.audio('sfx_jump', 'asset_manifest/assets/downloaded/sfx_jump/sfx_jump.ogg');
    this.load.audio('sfx_coin', 'asset_manifest/assets/downloaded/sfx_coin/sfx_coin.ogg');
    this.load.audio('sfx_hurt', 'asset_manifest/assets/downloaded/sfx_hurt/sfx_hurt.ogg');
    this.load.audio('sfx_bump', 'asset_manifest/assets/downloaded/sfx_bump/sfx_bump.ogg');
    this.load.audio('sfx_select', 'asset_manifest/assets/downloaded/sfx_select/sfx_select.ogg');
    this.load.image('flag_a', 'asset_manifest/assets/downloaded/flag_a/flag_green_a.png');
    this.load.image('flag_b', 'asset_manifest/assets/downloaded/flag_b/flag_green_b.png');
  }

  create() {
    // Deterministic scaffold (v1.txt §1.2). Replace with scene wiring.
    // Example: this.player = this.add.rectangle(100, 300, 32, 32, 0x66ccff);
    //          this.cursors = this.input.keyboard.createCursorKeys();
    //          this.gameOver = false;
  }

  update(_time: number, _delta: number) {
    // Deterministic scaffold (v1.txt §1.2). Replace with per-frame logic.
    // The body MUST do real work — input polling, movement, collision, scoring,
    // or wired helper calls. An empty body is rejected at merge as a dead stub.
  }

  private score: number = 0;
  private playerName: string = '';

  constructor() {
    super({ key: 'game_over' });
  }

  preload(): void {
    this.load.image('background', 'asset_manifest/assets/downloaded/background/background_color_hills.png');
    this.load.image('background_sky', 'asset_manifest/assets/downloaded/background_sky/background_solid_sky.png');
    this.load.image('coin', 'asset_manifest/assets/downloaded/coin/coin_gold.png');
    this.load.image('hud_heart', 'asset_manifest/assets/downloaded/hud_heart/hud_heart.png');
  }

  create(data: ScoreScreenData): void {
    const { width, height } = this.scale;
    void ALLOWED_SCENES;

    this.score = typeof data.score === 'number' ? Math.max(0, Math.floor(data.score)) : 0;
    this.playerName = sanitizeText(data.playerName ?? '');

    this.add.rectangle(width / 2, height / 2, width, height, 0x1a1a2e, 1).setDepth(0);

    this.add.text(width / 2, height / 2 - 140, 'Game Over', {
      fontFamily: 'Arial',
      fontSize: '42px',
      color: '#ffffff',
      stroke: '#000000',
      strokeThickness: 5
    }).setOrigin(0.5).setDepth(1);

    if (this.playerName) {
      this.add.text(width / 2, height / 2 - 90, this.playerName, {
        fontFamily: 'Arial',
        fontSize: '20px',
        color: '#ffff88',
        stroke: '#000000',
        strokeThickness: 3
      }).setOrigin(0.5).setDepth(1);
    }

    this.add.text(width / 2, height / 2 - 50, `Final Score: ${this.score}`, {
      fontFamily: 'Arial',
      fontSize: '28px',
      color: '#ffd700',
      stroke: '#000000',
      strokeThickness: 4
    }).setOrigin(0.5).setDepth(1);

    if (typeof data.gems === 'number') {
      this.add.text(width / 2, height / 2 - 20, `Gems Collected: ${Math.floor(data.gems)}`, {
        fontFamily: 'Arial',
        fontSize: '18px',
        color: '#ffffff'
      }).setOrigin(0.5).setDepth(1);
    }

    const buttonStyle: Phaser.Types.GameObjects.Text.TextStyle = {
      fontFamily: 'Arial',
      fontSize: '22px',
      color: '#ffffff',
      backgroundColor: '#444444',
      padding: { left: 16, right: 16, top: 8, bottom: 8 }
    };

    const restartBtn = this.add.text(width / 2, height / 2 + 40, 'Play Again', buttonStyle)
      .setOrigin(0.5).setDepth(1).setInteractive({ useHandCursor: true });
    restartBtn.on('pointerdown', () => this.onRestart());
    restartBtn.on('pointerover', () => restartBtn.setStyle({ backgroundColor: '#666666' }));
    restartBtn.on('pointerout', () => restartBtn.setStyle({ backgroundColor: '#444444' }));

    const menuBtn = this.add.text(width / 2, height / 2 + 90, 'Main Menu', buttonStyle)
      .setOrigin(0.5).setDepth(1).setInteractive({ useHandCursor: true });
    menuBtn.on('pointerdown', () => this.onMainMenu());
    menuBtn.on('pointerover', () => menuBtn.setStyle({ backgroundColor: '#666666' }));
    menuBtn.on('pointerout', () => menuBtn.setStyle({ backgroundColor: '#444444' }));

    const preloaderBtn = this.add.text(width / 2, height / 2 + 140, 'Reload', {
      fontFamily: 'Arial',
      fontSize: '14px',
      color: '#aaaaaa',
      backgroundColor: '#222222',
      padding: { left: 10, right: 10, top: 6, bottom: 6 }
    }).setOrigin(0.5).setDepth(1).setInteractive({ useHandCursor: true });
    preloaderBtn.on('pointerdown', () => this.onPreloader());

    this.input.keyboard?.once('keydown-SPACE', () => this.onRestart());
    this.input.keyboard?.once('keydown-ENTER', () => this.onRestart());
    this.input.keyboard?.once('keydown-ESC', () => this.onMainMenu());
  }

  private onRestart(): void {
    this.scene.start('game');
  }

  private onMainMenu(): void {
    this.scene.start('main_menu');
  }

  private onPreloader(): void {
    this.scene.start('preloader');
  }
}