import Phaser from 'phaser';

export interface EnemyConfig {
  patrolRadius: number;
  aggroRadius: number;
  attackRange: number;
  attackCooldown: number;
  baseSpeed: number;
  baseDamage: number;
  difficultyScale: number;
}

export type EnemyType = 'slime' | 'skeleton' | 'bat';

interface EnemyData {
  type: EnemyType;
  state: 'patrol' | 'chase' | 'attack';
  patrolTarget: Phaser.Math.Vector2;
  lastAttackTime: number;
  speed: number;
  damage: number;
  aggroRadius: number;
  attackRange: number;
  attackCooldown: number;
}

export class EnemyManager {
  private scene: Phaser.Scene;
  private player: Phaser.GameObjects.Rectangle;
  private config: EnemyConfig;
  private enemies: Phaser.GameObjects.Group;
  private enemyDataMap: Map<Phaser.GameObjects.Rectangle, EnemyData> = new Map();

  constructor(scene: Phaser.Scene, player: Phaser.GameObjects.Rectangle, config: EnemyConfig) {
    this.scene = scene;
    this.player = player;
    this.config = config;
    this.enemies = scene.add.group({
      classType: Phaser.GameObjects.Rectangle,
      maxSize: 20,
      runChildUpdate: false
    });
  }

  spawnEnemy(x: number, y: number, type: EnemyType): Phaser.GameObjects.Rectangle | null {
    // Reuse from pool if available
    let enemy = this.enemies.getFirstDead() as Phaser.GameObjects.Rectangle | null;
    if (!enemy) {
      if (this.enemies.getLength() >= this.enemies.maxSize) return null;
      enemy = this.scene.add.rectangle(x, y, 24, 24, 0xff6666);
      this.scene.physics.add.existing(enemy);
      this.enemies.add(enemy);
    } else {
      enemy.setPosition(x, y);
      enemy.setActive(true);
      enemy.setVisible(true);
    }

    // Set texture based on type
    enemy.setTexture(type);

    // Configure physics body
    const body = enemy.body as Phaser.Physics.Arcade.Body;
    body.setCollideWorldBounds(true);
    body.setVelocity(0);

    // Set enemy data
    const data: EnemyData = {
      type,
      state: 'patrol',
      patrolTarget: new Phaser.Math.Vector2(x, y),
      lastAttackTime: 0,
      speed: this.config.baseSpeed * (type === 'bat' ? 1.5 : type === 'skeleton' ? 1.2 : 1) * this.config.difficultyScale,
      damage: this.config.baseDamage * (type === 'skeleton' ? 1.5 : 1) * this.config.difficultyScale,
      aggroRadius: this.config.aggroRadius,
      attackRange: this.config.attackRange,
      attackCooldown: this.config.attackCooldown
    };
    this.enemyDataMap.set(enemy, data);

    // Set initial patrol target
    this.setNewPatrolTarget(enemy, data);

    return enemy;
  }

  update(time: number, delta: number) {
    this.enemies.getChildren().forEach(child => {
      const enemy = child as Phaser.GameObjects.Rectangle;
      if (!enemy.active) return;
      const data = this.enemyDataMap.get(enemy);
      if (!data) return;

      const distToPlayer = Phaser.Math.Distance.Between(
        enemy.x, enemy.y,
        this.player.x, this.player.y
      );

      // State transitions
      if (distToPlayer <= data.aggroRadius) {
        data.state = 'chase';
      } else if (data.state === 'chase' && distToPlayer > data.aggroRadius * 1.5) {
        data.state = 'patrol';
      }

      if (data.state === 'chase' && distToPlayer <= data.attackRange) {
        data.state = 'attack';
      } else if (data.state === 'attack' && distToPlayer > data.attackRange) {
        data.state = 'chase';
      }

      // Behavior
      switch (data.state) {
        case 'patrol':
          this.patrol(enemy, data, delta);
          break;
        case 'chase':
          this.chase(enemy, data, delta);
          break;
        case 'attack':
          this.attack(enemy, data, time);
          break;
      }
    });
  }

  getActiveEnemies(): Phaser.GameObjects.Rectangle[] {
    return this.enemies.getChildren().filter(e => e.active) as Phaser.GameObjects.Rectangle[];
  }

  private patrol(enemy: Phaser.GameObjects.Rectangle, data: EnemyData, delta: number) {
    const body = enemy.body as Phaser.Physics.Arcade.Body;
    const dx = data.patrolTarget.x - enemy.x;
    const dy = data.patrolTarget.y - enemy.y;
    const dist = Math.sqrt(dx * dx + dy * dy);

    if (dist < 5) {
      this.setNewPatrolTarget(enemy, data);
      return;
    }

    const speed = data.speed * 0.5; // slower during patrol
    const vx = (dx / dist) * speed;
    const vy = (dy / dist) * speed;
    body.setVelocity(vx, vy);
  }

  private chase(enemy: Phaser.GameObjects.Rectangle, data: EnemyData, delta: number) {
    const body = enemy.body as Phaser.Physics.Arcade.Body;
    const dx = this.player.x - enemy.x;
    const dy = this.player.y - enemy.y;
    const dist = Math.sqrt(dx * dx + dy * dy);

    if (dist === 0) return;

    const vx = (dx / dist) * data.speed;
    const vy = (dy / dist) * data.speed;
    body.setVelocity(vx, vy);
  }

  private attack(enemy: Phaser.GameObjects.Rectangle, data: EnemyData, time: number) {
    const body = enemy.body as Phaser.Physics.Arcade.Body;
    body.setVelocity(0);

    // Attack cooldown handled in GameScene collision check, but we can also trigger here
    // For now, just stop moving; actual damage is applied in GameScene.
    // Could add attack animation or effect here.
    if (time - data.lastAttackTime > data.attackCooldown) {
      data.lastAttackTime = time;
      // Optional: emit event or visual effect
      this.scene.cameras.main.shake(50, 0.005);
    }
  }

  private setNewPatrolTarget(enemy: Phaser.GameObjects.Rectangle, data: EnemyData) {
    const angle = Phaser.Math.FloatBetween(0, Math.PI * 2);
    const radius = Phaser.Math.Between(20, this.config.patrolRadius);
    data.patrolTarget.set(
      enemy.x + Math.cos(angle) * radius,
      enemy.y + Math.sin(angle) * radius
    );
    // Clamp to world bounds
    data.patrolTarget.x = Phaser.Math.Clamp(data.patrolTarget.x, 20, 780);
    data.patrolTarget.y = Phaser.Math.Clamp(data.patrolTarget.y, 20, 580);
  }
}