import Phaser from 'phaser';
import api from './api.js';

// ============================================================
// Enemy AI Classes
// ============================================================

/**
 * Base enemy class with patrol and aggro behavior.
 */
class Enemy extends Phaser.Physics.Arcade.Sprite {
  constructor(scene, x, y, texture, config = {}) {
    super(scene, x, y, texture);
    scene.add.existing(this);
    scene.physics.add.existing(this);

    this.patrolDistance = config.patrolDistance || 100;
    this.patrolSpeed = config.patrolSpeed || 50;
    this.aggroRadius = config.aggroRadius || 150;
    this.attackDamage = config.attackDamage || 10;
    this.attackCooldown = config.attackCooldown || 1000;
    this.lastAttackTime = 0;

    this.startX = x;
    this.direction = 1; // 1 = right, -1 = left
    this.state = 'patrol'; // 'patrol' | 'aggro' | 'attack'
    this.target = null;

    this.setCollideWorldBounds(true);
    this.body.setSize(this.width, this.height);
  }

  /**
   * Update enemy behavior.
   * @param {number} time - current time
   * @param {number} delta - delta time in ms
   * @param {Phaser.GameObjects.Sprite} player - player reference
   */
  update(time, delta, player) {
    if (!player || !player.active) {
      this.state = 'patrol';
      this.target = null;
    } else {
      const distance = Phaser.Math.Distance.Between(this.x, this.y, player.x, player.y);
      if (distance <= this.aggroRadius) {
        this.state = 'aggro';
        this.target = player;
      } else {
        this.state = 'patrol';
        this.target = null;
      }
    }

    switch (this.state) {
      case 'patrol':
        this.patrol();
        break;
      case 'aggro':
        this.chase();
        break;
      case 'attack':
        this.attack();
        break;
    }
  }

  patrol() {
    this.setVelocityX(this.direction * this.patrolSpeed);
    if (this.x >= this.startX + this.patrolDistance) {
      this.direction = -1;
    } else if (this.x <= this.startX - this.patrolDistance) {
      this.direction = 1;
    }
    this.setFlipX(this.direction < 0);
  }

  chase() {
    if (!this.target) return;
    const dx = this.target.x - this.x;
    const direction = dx > 0 ? 1 : -1;
    this.setVelocityX(direction * this.patrolSpeed * 2);
    this.setFlipX(direction < 0);
  }

  attack() {
    // Overridden in subclasses
  }
}

/**
 * Patrol enemy that moves back and forth.
 */
class PatrolEnemy extends Enemy {
  constructor(scene, x, y, config) {
    super(scene, x, y, 'enemy', config);
    this.setTint(0xff0000);
  }

  attack() {
    if (!this.target) return;
    const time = this.scene.time.now;
    if (time - this.lastAttackTime > this.attackCooldown) {
      this.lastAttackTime = time;
      // Simple melee attack: reduce player lives
      this.scene.events.emit('playerHit', this.attackDamage);
    }
  }
}

/**
 * Boss enemy with multiple phases.
 */
class BossEnemy extends Enemy {
  constructor(scene, x, y, config) {
    super(scene, x, y, 'boss', config);
    this.setTint(0x00ff00);
    this.phase = 1;
    this.maxHealth = config.maxHealth || 100;
    this.health = this.maxHealth;
    this.phaseThresholds = config.phaseThresholds || [0.7, 0.4]; // health fractions for phase changes
    this.attackPattern = 'spread'; // 'spread' | 'aimed' | 'burst'
  }

  update(time, delta, player) {
    super.update(time, delta, player);
    this.updatePhase();
  }

  updatePhase() {
    const healthFraction = this.health / this.maxHealth;
    if (healthFraction <= this.phaseThresholds[1] && this.phase < 3) {
      this.phase = 3;
      this.attackPattern = 'burst';
      this.setTint(0x0000ff);
    } else if (healthFraction <= this.phaseThresholds[0] && this.phase < 2) {
      this.phase = 2;
      this.attackPattern = 'aimed';
      this.setTint(0xffff00);
    }
  }

  attack() {
    if (!this.target) return;
    const time = this.scene.time.now;
    if (time - this.lastAttackTime > this.attackCooldown) {
      this.lastAttackTime = time;
      switch (this.attackPattern) {
        case 'spread':
          this.spreadAttack();
          break;
        case 'aimed':
          this.aimedAttack();
          break;
        case 'burst':
          this.burstAttack();
          break;
      }
    }
  }

  spreadAttack() {
    // Fire projectiles in a spread
    for (let i = -2; i <= 2; i++) {
      const angle = i * 15 * Phaser.Math.DEG_TO_RAD;
      this.scene.fireProjectile(this.x, this.y, angle, 200);
    }
  }

  aimedAttack() {
    const angle = Phaser.Math.Angle.Between(this.x, this.y, this.target.x, this.target.y);
    this.scene.fireProjectile(this.x, this.y, angle, 300);
  }

  burstAttack() {
    // Rapid fire aimed shots
    for (let i = 0; i < 5; i++) {
      const angle = Phaser.Math.Angle.Between(this.x, this.y, this.target.x, this.target.y) + (i - 2) * 0.1;
      this.scene.fireProjectile(this.x, this.y, angle, 350);
    }
  }

  takeDamage(amount) {
    this.health -= amount;
    if (this.health <= 0) {
      this.destroy();
      this.scene.events.emit('bossDefeated');
    }
  }
}

/**
 * Object pool for enemies to reduce garbage collection.
 */
class EnemyPool {
  constructor(scene, enemyClass, config = {}) {
    this.scene = scene;
    this.enemyClass = enemyClass;
    this.config = config;
    this.pool = [];
    this.active = [];
  }

  spawn(x, y) {
    let enemy = this.pool.pop();
    if (!enemy) {
      enemy = new this.enemyClass(this.scene, x, y, this.config);
    } else {
      enemy.enableBody(true, x, y, true, true);
      enemy.health = enemy.maxHealth;
      enemy.phase = 1;
      enemy.attackPattern = 'spread';
      enemy.setTint(0x00ff00);
    }
    this.active.push(enemy);
    return enemy;
  }

  despawn(enemy) {
    enemy.disableBody(true, true);
    this.active.splice(this.active.indexOf(enemy), 1);
    this.pool.push(enemy);
  }

  update(time, delta, player) {
    for (const enemy of this.active) {
      enemy.update(time, delta, player);
    }
  }
}

// ============================================================
// Scenes
// ============================================================

/**
 * Boot scene: loads assets and transitions to GameScene.
 */
class BootScene extends Phaser.Scene {  preload() {
    // Generate placeholder textures
    this.textures.generate('player', { data: ['player'], pixelWidth: 32, pixelHeight: 32 });
    this.textures.generate('enemy', { data: ['enemy'], pixelWidth: 32, pixelHeight: 32 });
    this.textures.generate('boss', { data: ['boss'], pixelWidth: 64, pixelHeight: 64 });
    this.textures.generate('coin', { data: ['coin'], pixelWidth: 16, pixelHeight: 16 });
    this.textures.generate('platform', { data: ['platform'], pixelWidth: 64, pixelHeight: 16 });
    this.textures.generate('projectile', { data: ['projectile'], pixelWidth: 8, pixelHeight: 8 });
  }

  create() {
    this.scene.start('GameScene');
  }

  update(_time: number, _delta: number) {
    // Deterministic scaffold (v1.txt §1.2). Replace with per-frame logic.
    // The body MUST do real work — input polling, movement, collision, scoring,
    // or wired helper calls. An empty body is rejected at merge as a dead stub.
  }

  constructor() {
    super('BootScene');
  }

  

  

  
}

/**
 * Main game scene with player, enemies, coins, and hazards.
 */
class GameScene extends Phaser.Scene {  preload() {
    this.load.image('hint_enemy_hazard', 'assets/downloaded/hint_enemy_hazard/nightraiderfixed.png');
    this.load.image('hint_platform_tile', 'assets/downloaded/hint_platform_tile/platform-fortified.png');
    this.load.image('hint_background_sky', 'assets/downloaded/hint_background_sky/tilesetOpenGameBackground_3.png');
  }

  create() {
    // World bounds
    this.physics.world.setBounds(0, 0, 800, 600);

    // Player
    this.player = this.physics.add.sprite(100, 300, 'player');
    this.player.setCollideWorldBounds(true);
    this.player.setBounce(0.2);

    // Cursors
    this.cursors = this.input.keyboard.createCursorKeys();

    // Score and lives
    this.score = 0;
    this.lives = 3;
    this.gameOver = false;

    // Platforms
    this.platforms = this.physics.add.staticGroup();
    this.platforms.create(400, 550, 'platform').setScale(4, 1).refreshBody();
    this.platforms.create(200, 400, 'platform').setScale(2, 1).refreshBody();
    this.platforms.create(600, 400, 'platform').setScale(2, 1).refreshBody();
    this.platforms.create(400, 250, 'platform').setScale(3, 1).refreshBody();

    // Coins
    this.coins = this.physics.add.group();
    for (let i = 0; i < 5; i++) {
      const coin = this.coins.create(150 + i * 120, 200, 'coin');
      coin.setBounceY(Phaser.Math.FloatBetween(0.4, 0.8));
    }

    // Enemies
    this.enemyPool = new EnemyPool(this, PatrolEnemy, {
      patrolDistance: 80,
      patrolSpeed: 60,
      aggroRadius: 120,
      attackDamage: 10,
      attackCooldown: 1000
    });
    this.enemyPool.spawn(300, 500);
    this.enemyPool.spawn(500, 500);

    // Boss
    this.boss = new BossEnemy(this, 700, 200, {
      patrolDistance: 50,
      patrolSpeed: 40,
      aggroRadius: 200,
      attackDamage: 20,
      attackCooldown: 1500,
      maxHealth: 100
    });

    // Projectiles group
    this.projectiles = this.physics.add.group();

    // Colliders
    this.physics.add.collider(this.player, this.platforms);
    this.physics.add.collider(this.enemyPool.active, this.platforms);
    this.physics.add.collider(this.boss, this.platforms);
    this.physics.add.collider(this.coins, this.platforms);

    // Overlaps
    this.physics.add.overlap(this.player, this.coins, this.collectCoin, null, this);
    this.physics.add.overlap(this.player, this.enemyPool.active, this.hitEnemy, null, this);
    this.physics.add.overlap(this.player, this.boss, this.hitBoss, null, this);
    this.physics.add.overlap(this.player, this.projectiles, this.hitProjectile, null, this);

    // UI text
    this.scoreText = this.add.text(16, 16, 'Score: 0', { fontSize: '20px', fill: '#fff' });
    this.livesText = this.add.text(16, 40, 'Lives: 3', { fontSize: '20px', fill: '#fff' });

    // Events
    this.events.on('playerHit', this.takeDamage, this);
    this.events.on('bossDefeated', this.onBossDefeated, this);

    // Camera
    this.cameras.main.setBounds(0, 0, 800, 600);
    this.cameras.main.startFollow(this.player);
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) return;

    // Player movement
    const speed = 200;
    if (this.cursors.left.isDown) {
      this.player.setVelocityX(-speed);
    } else if (this.cursors.right.isDown) {
      this.player.setVelocityX(speed);
    } else {
      this.player.setVelocityX(0);
    }

    if (this.cursors.up.isDown && this.player.body.touching.down) {
      this.player.setVelocityY(-400);
    }

    // Update enemies
    this.enemyPool.update(_time, _delta, this.player);
    if (this.boss.active) {
      this.boss.update(_time, _delta, this.player);
    }

    // Update projectiles
    this.projectiles.children.iterate((proj) => {
      if (proj && proj.active) {
        if (proj.x < 0 || proj.x > 800 || proj.y < 0 || proj.y > 600) {
          proj.destroy();
        }
      }
    });

    // Update UI
    this.scoreText.setText(`Score: ${this.score}`);
    this.livesText.setText(`Lives: ${this.lives}`);
  }

  constructor() {
    super('GameScene');
  }

  

  

  

  collectCoin(player, coin) {
    coin.disableBody(true, true);
    this.score += 10;
  }

  hitEnemy(player, enemy) {
    this.takeDamage(enemy.attackDamage);
    enemy.disableBody(true, true);
    this.enemyPool.despawn(enemy);
  }

  hitBoss(player, boss) {
    this.takeDamage(boss.attackDamage);
  }

  hitProjectile(player, projectile) {
    this.takeDamage(10);
    projectile.destroy();
  }

  takeDamage(amount) {
    this.lives -= amount;
    if (this.lives <= 0) {
      this.lives = 0;
      this.gameOver = true;
      this.physics.pause();
      this.add.text(400, 300, 'GAME OVER', { fontSize: '48px', fill: '#ff0000' }).setOrigin(0.5);
    }
  }

  onBossDefeated() {
    this.score += 500;
    this.add.text(400, 200, 'BOSS DEFEATED!', { fontSize: '32px', fill: '#00ff00' }).setOrigin(0.5);
  }

  fireProjectile(x, y, angle, speed) {
    const proj = this.projectiles.create(x, y, 'projectile');
    proj.setVelocity(Math.cos(angle) * speed, Math.sin(angle) * speed);
    proj.setCollideWorldBounds(true);
    proj.body.onWorldBounds = true;
  }
}

// ============================================================
// Phaser Game Configuration
// ============================================================

const config = {
  type: Phaser.AUTO,
  width: 800,
  height: 600,
  parent: 'game-container',
  physics: {
    default: 'arcade',
    arcade: {
      gravity: { y: 300 },
      debug: false
    }
  },
  scene: [BootScene, GameScene],
  scale: {
    mode: Phaser.Scale.FIT,
    autoCenter: Phaser.Scale.CENTER_BOTH
  }
};

// Initialize the game
new Phaser.Game(config);