import { Phaser } from 'phaser';
import PlayerController from './player-controller';
import LevelSystem from './level-system';
import EnemyAI from './enemy-ai';

const config = {
  type: Phaser.CANVAS,
  width: 800,
  height: 600,
  physics: {
    default: 'arcade',
    arcade: {
      gravity: { y: 300 },
      debug: false
    }
  },
  scene: [GameScene]
};

class GameScene extends Phaser.Scene {
  private playerController: PlayerController;
  private levelSystem: LevelSystem;
  private enemyAI: EnemyAI;

  constructor() {
    super('GameScene');
  }

  preload() {
    // Load assets as defined in asset_manifest
    this.load.image('coin', 'assets/coin.png');
    this.load.image('platform', 'assets/platform.png');
    this.load.image('flag', 'assets/flag.png');
    this.load.spritesheet('player', 'assets/player_spritesheet.png', { frameWidth: 32, frameHeight: 48 });
    this.load.spritesheet('enemy', 'assets/enemy_spritesheet.png', { frameWidth: 32, frameHeight: 32 });
  }

  create() {
    this.levelSystem = new LevelSystem(this);
    this.playerController = new PlayerController(this);
    this.enemyAI = new EnemyAI(this, this.levelSystem.getPlatforms());

    this.physics.add.collider(this.playerController.player, this.levelSystem.platforms);
    this.physics.add.collider(this.enemyAI.enemies, this.levelSystem.platforms);
    this.physics.add.collider(this.playerController.player, this.enemyAI.enemies, (player, enemy) => {
      // Handle collision with enemy
      console.log('Player hit by enemy!');
    });
  }

  update(time, delta) {
    this.playerController.update(delta);
    this.enemyAI.update(delta);
  }
}

const game = new Phaser.Game(config);