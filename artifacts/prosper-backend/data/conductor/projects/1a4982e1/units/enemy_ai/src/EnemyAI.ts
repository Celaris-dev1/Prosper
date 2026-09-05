import Phaser from 'phaser';

/**
 * Represents a single enemy in the game.
 * Handles movement, state transitions, and attack patterns.
 */
export class Enemy {
  public sprite: Phaser.GameObjects.Rectangle;
  public health: number;
  public speed: number;
  public state: 'patrol' | 'aggro' | 'attack';
  public patrolPoints: Phaser.Math.Vector2[];
  public currentPatrolIndex: number;
  public aggroRadius: number;
  public attackRange: number;
  public fireRate: number;
  public lastFireTime: number;
  public active: boolean;

  private scene: Phaser.Scene;
  private player: Phaser.GameObjects.Rectangle;
  private attackPattern: 'straight' | 'spread';

  constructor(
    scene: Phaser.Scene,
    x: number,
    y: number,
    player: Phaser.GameObjects.Rectangle,
    config: {
      health?: number;
      speed?: number;
      aggroRadius?: number;
      attackRange?: number;
      fireRate?: number;
      attackPattern?: 'straight' | 'spread';
      patrolPoints?: Phaser.Math.Vector2[];
    } = {}
  ) {
    this.scene = scene;
    this.player = player;
    this.sprite = scene.add.rectangle(x, y, 32, 32, 0xff0000);
    this.health = config.health ?? 1;
    this.speed = config.speed ?? 60;
    this.aggroRadius = config.aggroRadius ?? 200;
    this.attackRange = config.attackRange ?? 150;
    this.fireRate = config.fireRate ?? 1000;
    this.attackPattern = config.attackPattern ?? 'straight';
    this.patrolPoints = config.patrolPoints ?? [
      new Phaser.Math.Vector2(x, y),
      new Phaser.Math.Vector2(x + 100, y),
      new Phaser.Math.Vector2(x + 100, y + 100),
      new Phaser.Math.Vector2(x, y + 100)
    ];
    this.currentPatrolIndex = 0;
    this.state = 'patrol';
    this.lastFireTime = 0;
    this.active = true;
  }

  /**
   * Update enemy logic each frame.
   * @param time Current game time (ms)
   * @param delta Delta time (ms)
   */
  update(time: number, delta: number): void {
    if (!this.active) return;

    const distToPlayer = Phaser.Math.Distance.Between(
      this.sprite.x, this.sprite.y,
      this.player.x, this.player.y
    );

    // State transitions
    if (distToPlayer <= this.aggroRadius) {
      this.state = distToPlayer <= this.attackRange ? 'attack' : 'aggro';
    } else {
      this.state = 'patrol';
    }

    switch (this.state) {
      case 'patrol':
        this.patrolMove(delta);
        break;
      case 'aggro':
        this.moveTowardPlayer(delta);
        break;
      case 'attack':
        this.attack(time);
        break;
    }
  }

  /**
   * Move along patrol points.
   */
  private patrolMove(delta: number): void {
    const target = this.patrolPoints[this.currentPatrolIndex];
    const dx = target.x - this.sprite.x;
    const dy = target.y - this.sprite.y;
    const dist = Math.sqrt(dx * dx + dy * dy);

    if (dist < 2) {
      this.currentPatrolIndex = (this.currentPatrolIndex + 1) % this.patrolPoints.length;
      return;
    }

    const moveX = (dx / dist) * this.speed * (delta / 1000);
    const moveY = (dy / dist) * this.speed * (delta / 1000);
    this.sprite.x += moveX;
    this.sprite.y += moveY;
  }

  /**
   * Move directly toward the player.
   */
  private moveTowardPlayer(delta: number): void {
    const dx = this.player.x - this.sprite.x;
    const dy = this.player.y - this.sprite.y;
    const dist = Math.sqrt(dx * dx + dy * dy);

    if (dist === 0) return;

    const moveX = (dx / dist) * this.speed * (delta / 1000);
    const moveY = (dy / dist) * this.speed * (delta / 1000);
    this.sprite.x += moveX;
    this.sprite.y += moveY;
  }

  /**
   * Fire bullets based on attack pattern.
   */
  private attack(time: number): void {
    if (time - this.lastFireTime < this.fireRate) return;
    this.lastFireTime = time;

    // Emit a custom event that the combat system can listen to.
    // This is a placeholder; actual bullet creation is handled by combat_system.
    this.scene.events.emit('enemy-fire', {
      x: this.sprite.x,
      y: this.sprite.y,
      pattern: this.attackPattern,
      targetX: this.player.x,
      targetY: this.player.y
    });
  }

  /**
   * Apply damage to the enemy.
   * @returns true if enemy is destroyed
   */
  takeDamage(amount: number): boolean {
    this.health -= amount;
    if (this.health <= 0) {
      this.destroy();
      return true;
    }
    return false;
  }

  /**
   * Deactivate and remove from scene.
   */
  destroy(): void {
    this.active = false;
    this.sprite.destroy();
  }
}

/**
 * Manages a pool of enemies, spawning, updating, and scaling difficulty.
 */
export class EnemyAI {
  private scene: Phaser.Scene;
  private player: Phaser.GameObjects.Rectangle;
  private activeEnemies: Enemy[] = [];
  private inactivePool: Enemy[] = [];
  private difficultyLevel: number = 1;

  constructor(scene: Phaser.Scene, player: Phaser.GameObjects.Rectangle) {
    this.scene = scene;
    this.player = player;
  }

  /**
   * Spawn a new enemy from the pool or create a new one.
   */
  spawnEnemy(x: number, y: number, config?: Partial<ConstructorParameters<typeof Enemy>[3]>): Enemy {
    let enemy: Enemy;
    if (this.inactivePool.length > 0) {
      enemy = this.inactivePool.pop()!;
      // Reinitialize
      enemy.sprite.setPosition(x, y);
      enemy.health = config?.health ?? 1;
      enemy.speed = config?.speed ?? 60;
      enemy.aggroRadius = config?.aggroRadius ?? 200;
      enemy.attackRange = config?.attackRange ?? 150;
      enemy.fireRate = config?.fireRate ?? 1000;
      enemy.attackPattern = config?.attackPattern ?? 'straight';
      enemy.patrolPoints = config?.patrolPoints ?? [
        new Phaser.Math.Vector2(x, y),
        new Phaser.Math.Vector2(x + 100, y),
        new Phaser.Math.Vector2(x + 100, y + 100),
        new Phaser.Math.Vector2(x, y + 100)
      ];
      enemy.currentPatrolIndex = 0;
      enemy.state = 'patrol';
      enemy.lastFireTime = 0;
      enemy.active = true;
      enemy.sprite.setVisible(true);
    } else {
      enemy = new Enemy(this.scene, x, y, this.player, config);
    }
    this.activeEnemies.push(enemy);
    return enemy;
  }

  /**
   * Update all active enemies.
   */
  update(time: number, delta: number): void {
    for (let i = this.activeEnemies.length - 1; i >= 0; i--) {
      const enemy = this.activeEnemies[i];
      enemy.update(time, delta);
      if (!enemy.active) {
        // Move to inactive pool
        this.activeEnemies.splice(i, 1);
        this.inactivePool.push(enemy);
      }
    }
  }

  /**
   * Set difficulty level; scales enemy stats.
   */
  setDifficulty(level: number): void {
    this.difficultyLevel = Math.max(1, level);
    // Apply scaling to all active enemies
    const scale = 1 + (this.difficultyLevel - 1) * 0.1;
    for (const enemy of this.activeEnemies) {
      enemy.speed = 60 * scale;
      enemy.health = Math.floor(1 * scale);
      enemy.fireRate = Math.max(200, 1000 / scale);
    }
  }

  /**
   * Get current difficulty level.
   */
  getDifficulty(): number {
    return this.difficultyLevel;
  }

  /**
   * Clear all enemies (e.g., on game over).
   */
  clearAll(): void {
    for (const enemy of this.activeEnemies) {
      enemy.destroy();
      this.inactivePool.push(enemy);
    }
    this.activeEnemies = [];
  }
}