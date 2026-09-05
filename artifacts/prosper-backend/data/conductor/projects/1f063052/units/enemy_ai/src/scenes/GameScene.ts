import * as Phaser from 'phaser';
import { EnemyAI, EnemyConfig, Enemy } from '../services/EnemyAI';

export class GameScene extends Phaser.Scene {  preload() {
    this.load.image('hint_player_sprite', 'asset_manifest/assets/downloaded/hint_player_sprite/Walk_1.gif');
    this.load.image('hint_bullet_sprite', 'asset_manifest/assets/downloaded/hint_bullet_sprite/preview.gif');
    this.load.image('hint_background_starfield', 'asset_manifest/assets/downloaded/hint_background_starfield/bg_1_1.png');
  }

  create() {
    this.player = this.add.rectangle(400, 550, 32, 32, 0x66ccff);
    this.cursors = this.input.keyboard.createCursorKeys();
    this.bullets = this.add.group();

    const enemyConfig: EnemyConfig = {
      pattern: 'sine',
      speed: 100,
      health: 1,
      aggroRadius: 200,
      attackCooldown: 1000,
      damage: 1
    };
    this.enemyAI = new EnemyAI(this, enemyConfig, 20);

    this.score = 0;
    this.gameOver = false;
    this.lastFired = 0;
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) return;

    // Move player
    const speed = 300;
    if (this.cursors.left.isDown) {
      this.player.x -= speed * _delta / 1000;
    } else if (this.cursors.right.isDown) {
      this.player.x += speed * _delta / 1000;
    }
    this.player.x = Phaser.Math.Clamp(this.player.x, 20, 780);

    // Fire bullets
    if (this.cursors.space.isDown && _time - this.lastFired > 200) {
      this.lastFired = _time;
      const bullet = this.add.rectangle(this.player.x, this.player.y - 20, 4, 10, 0xffff00);
      this.bullets.add(bullet);
    }

    // Update bullets
    this.bullets.children.each((bullet: Phaser.GameObjects.Rectangle) => {
      bullet.y -= 500 * _delta / 1000;
      if (bullet.y < -20) {
        bullet.destroy();
      }
    });

    // Update enemy AI
    this.enemyAI.update(_time, _delta, this.player.x, this.player.y);

    // Check collisions between bullets and enemies
    const enemies = this.enemyAI.getActiveEnemies();
    this.bullets.children.each((bullet: Phaser.GameObjects.Rectangle) => {
      enemies.forEach(enemy => {
        if (enemy.active && Phaser.Geom.Intersects.RectangleToRectangle(
          bullet.getBounds(),
          enemy.sprite.getBounds()
        )) {
          bullet.destroy();
          enemy.deactivate();
          this.score += 10;
        }
      });
    });
  }

  private player!: Phaser.GameObjects.Rectangle;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private enemyAI!: EnemyAI;
  private bullets!: Phaser.GameObjects.Group;
  private score: number = 0;
  private gameOver: boolean = false;
  private lastFired: number = 0;

  constructor() {
    super('GameScene');
  }

  

  

  
}