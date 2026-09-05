import * as Phaser from 'phaser';

export type EnemyPattern = 'straight' | 'sine' | 'zigzag';

export interface EnemyConfig {
  pattern: EnemyPattern;
  speed: number;
  health: number;
  aggroRadius: number;
  attackCooldown: number;
  damage: number;
}

export class Enemy {
  public sprite: Phaser.GameObjects.Rectangle;
  public config: EnemyConfig;
  public active: boolean;
  public timeSinceAttack: number;
  private scene: Phaser.Scene;
  private baseY: number;
  private time: number;

  constructor(scene: Phaser.Scene, config: EnemyConfig) {
    this.scene = scene;
    this.config = config;
    this.sprite = scene.add.rectangle(0, 0, 32, 32, 0xff0000);
    this.sprite.setVisible(false);
    this.active = false;
    this.timeSinceAttack = 0;
    this.time = 0;
    this.baseY = 0;
  }

  spawn(x: number, y: number) {
    this.sprite.setPosition(x, y);
    this.sprite.setVisible(true);
    this.active = true;
    this.time = 0;
    this.baseY = y;
    this.timeSinceAttack = 0;
  }

  deactivate() {
    this.active = false;
    this.sprite.setVisible(false);
  }

  update(delta: number, playerX: number, playerY: number) {
    if (!this.active) return;
    this.time += delta / 1000;
    this.timeSinceAttack += delta;

    const speed = this.config.speed;
    let vx = 0;
    let vy = speed;

    switch (this.config.pattern) {
      case 'straight':
        // move straight down
        break;
      case 'sine':
        vx = Math.sin(this.time * 2) * 50;
        break;
      case 'zigzag':
        vx = Math.sin(this.time * 4) * 100;
        break;
    }

    // Aggro: if player within radius, move toward player
    const dx = playerX - this.sprite.x;
    const dy = playerY - this.sprite.y;
    const dist = Math.sqrt(dx*dx + dy*dy);
    if (dist < this.config.aggroRadius) {
      // move toward player
      const angle = Math.atan2(dy, dx);
      vx = Math.cos(angle) * speed * 1.5;
      vy = Math.sin(angle) * speed * 1.5;
    }

    this.sprite.x += vx * delta / 1000;
    this.sprite.y += vy * delta / 1000;

    // Attack pattern: if within aggro and cooldown ready, fire bullet (we'll just log for now)
    if (dist < this.config.aggroRadius && this.timeSinceAttack >= this.config.attackCooldown) {
      this.timeSinceAttack = 0;
      // TODO: fire bullet
    }
  }
}

export class EnemyPool {
  private enemies: Enemy[] = [];
  private scene: Phaser.Scene;
  private config: EnemyConfig;

  constructor(scene: Phaser.Scene, config: EnemyConfig, size: number) {
    this.scene = scene;
    this.config = config;
    for (let i = 0; i < size; i++) {
      this.enemies.push(new Enemy(scene, config));
    }
  }

  setConfig(config: EnemyConfig) {
    this.config = config;
    for (const enemy of this.enemies) {
      enemy.config = config;
    }
  }

  getEnemy(): Enemy | null {
    for (const enemy of this.enemies) {
      if (!enemy.active) return enemy;
    }
    return null;
  }

  update(delta: number, playerX: number, playerY: number) {
    for (const enemy of this.enemies) {
      enemy.update(delta, playerX, playerY);
      // deactivate if off screen
      if (enemy.active && enemy.sprite.y > this.scene.scale.height + 50) {
        enemy.deactivate();
      }
    }
  }

  getActiveEnemies(): Enemy[] {
    return this.enemies.filter(e => e.active);
  }
}

export class EnemyAI {
  private scene: Phaser.Scene;
  private pool: EnemyPool;
  private spawnTimer: number;
  private spawnInterval: number;
  private difficulty: number;
  private maxEnemies: number;
  private elapsed: number;
  private baseConfig: EnemyConfig;

  constructor(scene: Phaser.Scene, baseConfig: EnemyConfig, maxEnemies: number = 20) {
    this.scene = scene;
    this.baseConfig = baseConfig;
    this.pool = new EnemyPool(scene, baseConfig, maxEnemies);
    this.spawnTimer = 0;
    this.spawnInterval = 2000;
    this.difficulty = 1;
    this.maxEnemies = maxEnemies;
    this.elapsed = 0;
  }

  setDifficulty(level: number) {
    this.difficulty = level;
    this.spawnInterval = Math.max(200, 2000 - (level - 1) * 100);
    // Scale speed and health for new enemies
    const speedScale = 1 + (level - 1) * 0.1;
    const healthScale = 1 + (level - 1) * 0.2;
    this.pool.setConfig({
      ...this.baseConfig,
      speed: this.baseConfig.speed * speedScale,
      health: Math.floor(this.baseConfig.health * healthScale)
    });
  }

  update(time: number, delta: number, playerX: number, playerY: number) {
    this.elapsed += delta;
    if (this.elapsed > 10000) {
      this.setDifficulty(this.difficulty + 1);
      this.elapsed = 0;
    }

    this.spawnTimer += delta;
    if (this.spawnTimer >= this.spawnInterval) {
      this.spawnTimer -= this.spawnInterval;
      this.spawnEnemy();
    }

    this.pool.update(delta, playerX, playerY);
  }

  getActiveEnemies(): Enemy[] {
    return this.pool.getActiveEnemies();
  }

  private spawnEnemy() {
    const enemy = this.pool.getEnemy();
    if (!enemy) return;
    const x = Phaser.Math.Between(50, this.scene.scale.width - 50);
    const y = -50;
    enemy.spawn(x, y);
  }
}