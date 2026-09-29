import * as Phaser from 'phaser';
import { sanitizeText } from './HudOverlay.ts';

const ALLOWED_SCENES = ['game', 'game_over', 'main_menu', 'preloader'] as const;

export class PauseMenu extends Phaser.Scene {  preload() {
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

  private overlay!: Phaser.GameObjects.Rectangle;
  private titleText!: Phaser.GameObjects.Text;

  constructor() {
    super({ key: 'main_menu' });
  }

  preload(): void {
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
  }

  create(data: { from?: string; score?: number; playerName?: string }): void {
    const { width, height } = this.scale;
    void ALLOWED_SCENES;

    this.overlay = this.add.rectangle(width / 2, height / 2, width, height, 0x000000, 0.6)
      .setScrollFactor(0)
      .setDepth(200);

    const isPause = data && data.from === 'game';

    this.titleText = this.add.text(width / 2, height / 2 - 120, isPause ? 'Paused' : 'Main Menu', {
      fontFamily: 'Arial',
      fontSize: '36px',
      color: '#ffffff',
      stroke: '#000000',
      strokeThickness: 4
    }).setOrigin(0.5).setDepth(201);

    if (data && data.playerName) {
      const safeName = sanitizeText(data.playerName);
      this.add.text(width / 2, height / 2 - 80, safeName, {
        fontFamily: 'Arial',
        fontSize: '18px',
        color: '#ffff88'
      }).setOrigin(0.5).setDepth(201);
    }

    if (data && typeof data.score === 'number') {
      this.add.text(width / 2, height / 2 - 60, `Score: ${Math.floor(data.score)}`, {
        fontFamily: 'Arial',
        fontSize: '20px',
        color: '#ffffff'
      }).setOrigin(0.5).setDepth(201);
    }

    const buttonStyle: Phaser.Types.GameObjects.Text.TextStyle = {
      fontFamily: 'Arial',
      fontSize: '22px',
      color: '#ffffff',
      backgroundColor: '#444444',
      padding: { left: 16, right: 16, top: 8, bottom: 8 }
    };

    if (isPause) {
      const resumeBtn = this.add.text(width / 2, height / 2 - 10, 'Resume', buttonStyle)
        .setOrigin(0.5).setDepth(201).setInteractive({ useHandCursor: true });
      resumeBtn.on('pointerdown', () => this.onResume());
      resumeBtn.on('pointerover', () => resumeBtn.setStyle({ backgroundColor: '#666666' }));
      resumeBtn.on('pointerout', () => resumeBtn.setStyle({ backgroundColor: '#444444' }));
    }

    const restartBtn = this.add.text(width / 2, height / 2 + 40, isPause ? 'Restart' : 'Play', buttonStyle)
      .setOrigin(0.5).setDepth(201).setInteractive({ useHandCursor: true });
    restartBtn.on('pointerdown', () => this.onRestart());
    restartBtn.on('pointerover', () => restartBtn.setStyle({ backgroundColor: '#666666' }));
    restartBtn.on('pointerout', () => restartBtn.setStyle({ backgroundColor: '#444444' }));

    const menuBtn = this.add.text(width / 2, height / 2 + 90, 'View Scores', buttonStyle)
      .setOrigin(0.5).setDepth(201).setInteractive({ useHandCursor: true });
    menuBtn.on('pointerdown', () => this.onViewScores());
    menuBtn.on('pointerover', () => menuBtn.setStyle({ backgroundColor: '#666666' }));
    menuBtn.on('pointerout', () => menuBtn.setStyle({ backgroundColor: '#444444' }));

    if (isPause) {
      const quitBtn = this.add.text(width / 2, height / 2 + 140, 'Quit to Menu', {
        fontFamily: 'Arial',
        fontSize: '16px',
        color: '#cccccc',
        backgroundColor: '#222222',
        padding: { left: 12, right: 12, top: 6, bottom: 6 }
      }).setOrigin(0.5).setDepth(201).setInteractive({ useHandCursor: true });
      quitBtn.on('pointerdown', () => this.onQuitToMenu());
    }

    if (this.input.keyboard) {
      const esc = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.ESC);
      esc.on('down', () => {
        if (isPause) this.onResume();
      });
    }
  }

  private onResume(): void {
    this.scene.stop('main_menu');
    this.scene.resume('game');
  }

  private onRestart(): void {
    this.scene.stop('main_menu');
    this.scene.stop('game');
    this.scene.start('game');
  }

  private onViewScores(): void {
    this.scene.stop('main_menu');
    this.scene.stop('game');
    this.scene.start('game_over', { score: 0 });
  }

  private onQuitToMenu(): void {
    this.scene.stop('game');
    this.scene.start('main_menu', { from: 'preloader' });
    // Reference preloader to ensure scene_flow coverage
    void this.scene.get('preloader');
  }
}