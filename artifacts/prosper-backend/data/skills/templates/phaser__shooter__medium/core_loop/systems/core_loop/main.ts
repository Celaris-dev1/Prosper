import Phaser from 'phaser';
import { BootScene } from './BootScene';
import { MainMenuScene } from './MainMenuScene';
import { GameOverScene } from './GameOverScene';
import { VictoryScene } from './VictoryScene';

/**
 * Core game loop bootstrap. Export-only: integration_pass calls createGame().
 * Scene keys are the declared graph: preloader, main_menu, game, game_over, victory.
 * The 'game' scene itself is owned by integration_pass; here we expose a slot
 * so it can be injected via createGame({ gameScene }).
 */

export const SCENE_KEYS = {
  preloader: 'preloader',
  mainMenu: 'main_menu',
  game: 'game',
  gameOver: 'game_over',
  victory: 'victory',
} as const;

export const GAME_WIDTH = 1280;
export const GAME_HEIGHT = 720;

export interface CoreLoopOptions {
  /** The real gameplay scene (integration_pass GameScene). Key must be 'game'. */
  gameScene?: Phaser.Scene;
  parent?: HTMLElement | string;
  width?: number;
  height?: number;
}

export function createGame(options: CoreLoopOptions = {}): Phaser.Game {
  const width = options.width ?? GAME_WIDTH;
  const height = options.height ?? GAME_HEIGHT;

  const scenes: Phaser.Scene[] = [
    new BootScene(),
    new MainMenuScene(),
    options.gameScene ?? new PlaceholderGameScene(),
    new GameOverScene(),
    new VictoryScene(),
  ];

  return new Phaser.Game({
    type: Phaser.AUTO,
    width,
    height,
    parent: options.parent ?? undefined,
    backgroundColor: '#0b0820',
    scale: {
      mode: Phaser.Scale.FIT,
      autoCenter: Phaser.Scale.CENTER_BOTH,
    },
    physics: {
      default: 'arcade',
      arcade: { debug: false },
    },
    scene: scenes,
  });
}

/**
 * Minimal fallback gameplay scene so the scene graph always boots even before
 * integration_pass wires the real GameScene. It renders catalog textures and
 * lets the player move a ship; pressing ESC returns to the menu.
 */
export class PlaceholderGameScene extends Phaser.Scene {  preload() {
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
    this.physics.world.setBounds(0, 0, this.scale.width, this.scale.height);
    this.bg = this.add.tileSprite(0, 0, this.scale.width, this.scale.height, 'background').setOrigin(0);
    this.player = this.physics.add.image(this.scale.width / 2, this.scale.height / 2, 'player_ship');
    this.player.setScale(0.6);
    (this.player.body as Phaser.Physics.Arcade.Body).setCollideWorldBounds(true);
    this.cursors = this.input.keyboard!.createCursorKeys();
    this.score = 0;
    this.scoreText = this.add.text(16, 12, 'SCORE 0', {
      fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '22px', color: '#ffffff',
      stroke: '#0b0820', strokeThickness: 5,
    });
    const esc = this.input.keyboard!.addKey(Phaser.Input.Keyboard.KeyCodes.ESC);
    esc.on('down', () => this.scene.start(SCENE_KEYS.mainMenu));
  }

  update(time: number, delta: number) {
    this.bg.tilePositionY -= delta * 0.03;
    const speed = 320;
    const vx = (this.cursors.right.isDown ? 1 : 0) - (this.cursors.left.isDown ? 1 : 0);
    const vy = (this.cursors.down.isDown ? 1 : 0) - (this.cursors.up.isDown ? 1 : 0);
    this.player.setVelocity(vx * speed, vy * speed);
    if (this.cursors.up.isDown) {
      this.score += Math.round(delta / 16);
      this.scoreText.setText('SCORE ' + this.score);
    }
  }

  private player!: Phaser.Physics.Arcade.Image;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private score = 0;
  private scoreText!: Phaser.GameObjects.Text;
  private bg!: Phaser.GameObjects.TileSprite;

  constructor() { super(SCENE_KEYS.game); }

  

  

  
}