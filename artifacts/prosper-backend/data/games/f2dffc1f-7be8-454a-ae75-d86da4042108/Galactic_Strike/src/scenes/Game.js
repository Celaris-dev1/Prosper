import Phaser from 'phaser';
import Player from '../entities/Player.js';
import Enemy from '../entities/Enemy.js';
import { GAME_WIDTH, GAME_HEIGHT, LEVEL_CONFIG, COLORS, PLAYER_LIVES, PLAYER_HEALTH } from '../utils/Constants.js';

export default class Game extends Phaser.Scene {
  constructor() {
    super('Game');
  }

  init(data) {
    this.score = 0;
    this.lives = PLAYER_LIVES;
    this.currentLevel = 0;
    this.wave = 0;
    this.levelConfig = LEVEL_CONFIG[this.currentLevel];
    this.waveActive = false;
    this.bossActive = false;
    this.gameOver = false;
  }

  create() {
    // Background
    this.add.image(400, 300, 'starfield').setAlpha(0.3);

    // Player
    this.player = new Player(this, 400, 500);

    // Groups
    this.enemies = this.physics.add.group();
    this.playerBullets = this.physics.add.group();
    this.enemyBullets = this.physics.add.group();
    this.explosions = this.physics.add.group();

    // Colliders
    this.physics.add.collider(this.playerBullets, this.enemies, this.hitEnemy, null, this);
    this.physics.add.collider(this.enemyBullets, this.player, this.hitPlayer, null, this);
    this.physics.add.collider(this.enemies, this.player, this.hitPlayer, null, this);

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();
    this.spaceKey = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.SPACE);

    // UI events
    this.events.on('updateHUD', this.updateHUD, this);

    // Start first wave
    this.startWave();

    // Emit initial HUD
    this.events.emit('updateHUD', {
      score: this.score,
      lives: this.lives,
      wave: this.wave,
      level: this.currentLevel + 1
    });
  }

  update(time, delta) {
    if (this.gameOver) return;

    this.player.update(this.cursors, this.spaceKey, this.playerBullets, delta);

    // Update enemies
    this.enemies.children.iterate((enemy) => {
      if (enemy.active) {
        enemy.update(time, delta);
      }
    });

    // Check wave completion
    if (this.waveActive && this.enemies.countActive(true) === 0) {
      this.waveActive = false;
      this.wave++;

      if (this.wave >= this.levelConfig.waves) {
        this.advanceLevel();
      } else {
        this.time.delayedCall(2000, () => this.startWave(), [], this);
      }
    }

    // Boss logic
    if (this.bossActive && this.boss) {
      this.updateBoss(time, delta);
    }
  }

  startWave() {
    this.waveActive = true;
    const enemiesToSpawn = this.levelConfig.enemyCountPerWave;
    const interval = this.levelConfig.spawnInterval;
    let spawned = 0;

    const spawnEvent = this.time.addEvent({
      delay: interval,
      repeat: enemiesToSpawn - 1,
      callback: () => {
        const x = Phaser.Math.Between(50, GAME_WIDTH - 50);
        const y = -50;
        const type = this.levelConfig.enemyType;
        const speed = this.levelConfig.enemySpeed;
        const health = this.levelConfig.enemyHealth;

        const enemy = new Enemy(this, x, y, type, speed, health);
        this.enemies.add(enemy);
        spawned++;
      },
      callbackScope: this
    });

    if (this.levelConfig.boss && this.wave === this.levelConfig.waves - 1) {
      spawnEvent.destroy();
      this.time.delayedCall(interval * enemiesToSpawn, () => this.spawnBoss(), [], this);
    }
  }

  spawnBoss() {
    this.bossActive = true;
    this.boss = new Enemy(this, GAME_WIDTH / 2, -100, 'boss', 50, 50);
    this.enemies.add(this.boss);
    this.boss.setScale(3);
    this.boss.health = 50;
    this.boss.maxHealth = 50;
    this.boss.attackPhase = 0;
    this.boss.lastAttack = 0;

    this.events.emit('updateHUD', {
      score: this.score,
      lives: this.lives,
      wave: this.wave,
      level: this.currentLevel + 1,
      bossHealth: this.boss.health,
      bossMaxHealth: this.boss.maxHealth
    });
  }

  updateBoss(time, delta) {
    if (!this.boss || !this.boss.active) return;

    // Simple boss movement - side to side
    if (this.boss.x < 100 || this.boss.x > GAME_WIDTH - 100) {
      this.boss.setVelocityX(-this.boss.body.velocity.x);
    }

    // Attack patterns
    if (time > this.boss.lastAttack + 1500) {
      this.boss.lastAttack = time;
      this.bossAttack();
    }
  }

  bossAttack() {
    if (!this.boss || !this.boss.active) return;

    const phase = this.boss.attackPhase % 3;

    if (phase === 0) {
      // Spread shot
      for (let i = -2; i <= 2; i++) {
        const bullet = this.enemyBullets.create(this.boss.x, this.boss.y + 50, 'enemy_bullet');
        bullet.setVelocity(i * 100, 200);
      }
    } else if (phase === 1) {
      // Aimed shot
      const angle = Phaser.Math.Angle.Between(this.boss.x, this.boss.y, this.player.x, this.player.y);
      const bullet = this.enemyBullets.create(this.boss.x, this.boss.y + 50, 'enemy_bullet');
      bullet.setVelocity(Math.cos(angle) * 300, Math.sin(angle) * 300);
    } else {
      // Charge attack - move fast toward player
      const angle = Phaser.Math.Angle.Between(this.boss.x, this.boss.y, this.player.x, this.player.y);
      this.boss.setVelocity(Math.cos(angle) * 400, Math.sin(angle) * 400);
      this.time.delayedCall(1000, () => {
        if (this.boss && this.boss.active) {
          this.boss.setVelocity(0, 0);
        }
      }, [], this);
    }

    this.boss.attackPhase++;
  }

  hitEnemy(bullet, enemy) {
    bullet.destroy();
    enemy.health--;

    if (enemy.health <= 0) {
      enemy.destroy();
      this.score += 10;
      this.events.emit('updateHUD', { score: this.score });

      // Explosion effect
      this.add.sprite(enemy.x, enemy.y, 'explosion').play('explode');
    }

    if (enemy === this.boss) {
      this.events.emit('updateHUD', {
        bossHealth: enemy.health,
        bossMaxHealth: enemy.maxHealth
      });
    }
  }

  hitPlayer(bullet, player) {
    if (bullet !== player) {
      bullet.destroy();
    }
    this.player.takeDamage(25);

    if (this.player.health <= 0) {
      this.lives--;
      this.player.resetHealth();
      this.player.setInvincible(2000);

      if (this.lives <= 0) {
        this.gameOver = true;
        this.scene.start('GameOver', { score: this.score });
      } else {
        this.events.emit('updateHUD', { lives: this.lives });
      }
    }
  }

  advanceLevel() {
    this.currentLevel++;
    this.wave = 0;

    if (this.currentLevel >= LEVEL_CONFIG.length) {
      // Game won!
      this.scene.start('GameOver', { score: this.score, won: true });
    } else {
      this.levelConfig = LEVEL_CONFIG[this.currentLevel];
      this.time.delayedCall(3000, () => this.startWave(), [], this);
    }
  }

  updateHUD(data) {
    // Called from UI scene to update HUD
  }
}