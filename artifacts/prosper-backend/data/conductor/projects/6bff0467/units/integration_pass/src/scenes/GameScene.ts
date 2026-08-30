import Phaser from 'phaser';
import { Player, Enemy, Asteroid, Bullet } from 'core-gameplay';
import { UI } from 'ui-system';
import { ScoreManager } from 'score-persistence';
import { ASSET_KEYS } from 'asset-manifest';
import { DESIGN_CONSTANTS } from 'design-subagent';

export class GameScene extends Phaser.Scene {
  private player!: Player;
  private enemies!: Phaser.Physics.Arcade.Group;
  private asteroids!: Phaser.Physics.Arcade.Group;
  private bullets!: Phaser.Physics.Arcade.Group;
  private ui!: UI;
  private scoreManager!: ScoreManager;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private spaceKey!: Phaser.Input.Keyboard.Key;

  constructor() {
    super('GameScene');
  }

  preload(): void {
    // Load assets using keys from asset-manifest
    this.load.image(ASSET_KEYS.PLAYER, ASSET_KEYS.PLAYER_PATH);
    this.load.image(ASSET_KEYS.ENEMY, ASSET_KEYS.ENEMY_PATH);
    this.load.image(ASSET_KEYS.ASTEROID, ASSET_KEYS.ASTEROID_PATH);
    this.load.image(ASSET_KEYS.BULLET, ASSET_KEYS.BULLET_PATH);
  }

  create(): void {
    this.scoreManager = new ScoreManager();
    this.ui = new UI(this);
    this.player = new Player(this, DESIGN_CONSTANTS.GAME_WIDTH / 2, DESIGN_CONSTANTS.GAME_HEIGHT - 50);
    this.enemies = this.physics.add.group();
    this.asteroids = this.physics.add.group();
    this.bullets = this.physics.add.group();

    // Set up collisions
    this.physics.add.collider(this.bullets, this.enemies, this.handleBulletEnemyCollision, undefined, this);
    this.physics.add.collider(this.bullets, this.asteroids, this.handleBulletAsteroidCollision, undefined, this);
    this.physics.add.collider(this.player, this.enemies, this.handlePlayerEnemyCollision, undefined, this);
    this.physics.add.collider(this.player, this.asteroids, this.handlePlayerAsteroidCollision, undefined, this);

    // Input
    this.cursors = this.input.keyboard!.createCursorKeys();
    this.spaceKey = this.input.keyboard!.addKey(Phaser.Input.Keyboard.KeyCodes.SPACE);

    // Spawn enemies and asteroids periodically
    this.time.addEvent({
      delay: DESIGN_CONSTANTS.ENEMY_SPAWN_INTERVAL,
      callback: this.spawnEnemy,
      callbackScope: this,
      loop: true
    });
    this.time.addEvent({
      delay: DESIGN_CONSTANTS.ASTEROID_SPAWN_INTERVAL,
      callback: this.spawnAsteroid,
      callbackScope: this,
      loop: true
    });
  }

  update(time: number, delta: number): void {
    this.player.update(this.cursors);
    if (Phaser.Input.Keyboard.JustDown(this.spaceKey)) {
      this.player.fire(this.bullets);
    }
    this.enemies.children.each((enemy: Enemy) => enemy.update());
    this.asteroids.children.each((asteroid: Asteroid) => asteroid.update());
    this.ui.update(this.scoreManager.getScore());
  }

  private spawnEnemy(): void {
    const x = Phaser.Math.Between(0, DESIGN_CONSTANTS.GAME_WIDTH);
    const enemy = new Enemy(this, x, 0);
    this.enemies.add(enemy);
  }

  private spawnAsteroid(): void {
    const x = Phaser.Math.Between(0, DESIGN_CONSTANTS.GAME_WIDTH);
    const asteroid = new Asteroid(this, x, 0);
    this.asteroids.add(asteroid);
  }

  private handleBulletEnemyCollision(bullet: Phaser.Physics.Arcade.Image, enemy: Phaser.Physics.Arcade.Image): void {
    bullet.destroy();
    enemy.destroy();
    this.scoreManager.addScore(DESIGN_CONSTANTS.ENEMY_SCORE);
  }

  private handleBulletAsteroidCollision(bullet: Phaser.Physics.Arcade.Image, asteroid: Phaser.Physics.Arcade.Image): void {
    bullet.destroy();
    asteroid.destroy();
    this.scoreManager.addScore(DESIGN_CONSTANTS.ASTEROID_SCORE);
  }

  private handlePlayerEnemyCollision(player: Phaser.Physics.Arcade.Image, enemy: Phaser.Physics.Arcade.Image): void {
    this.scene.restart();
  }

  private handlePlayerAsteroidCollision(player: Phaser.Physics.Arcade.Image, asteroid: Phaser.Physics.Arcade.Image): void {
    this.scene.restart();
  }
}