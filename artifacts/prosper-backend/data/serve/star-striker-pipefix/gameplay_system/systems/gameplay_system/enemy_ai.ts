import Phaser from 'phaser';

export interface EnemyConfig {
  scene: Phaser.Scene;
  x: number;
  y: number;
  type: 'ship' | 'asteroid';
  speed?: number;
  hp?: number;
  scoreValue?: number;
}

export class Enemy extends Phaser.GameObjects.Container {
  public hp: number;
  public scoreValue: number;
  public type: 'ship' | 'asteroid';
  private sceneRef: Phaser.Scene;
  private enemySprite: Phaser.GameObjects.Rectangle | Phaser.GameObjects.Arc;

  constructor(config: EnemyConfig) {
    super(config.scene, config.x, config.y);
    this.sceneRef = config.scene;
    this.type = config.type;
    this.hp = config.hp ?? (this.type === 'ship' ? 1 : 2);
    this.scoreValue = config.scoreValue ?? (this.type === 'ship' ? 10 : 5);
    this.speed = config.speed ?? (this.type === 'ship' ? 100 : 50);

    if (this.type === 'ship') {
      this.enemySprite = this.sceneRef.add.rectangle(0, 0, 30, 20, 0xff0000);
    } else {
      this.enemySprite = this.sceneRef.add.circle(0, 0, 15, 0x888888);
    }
    this.add(this.enemySprite);

    this.sceneRef.add.existing(this);
    this.sceneRef.physics.add.existing(this);
    const body = this.body as Phaser.Physics.Arcade.Body;
    body.setSize(30, 20);
    body.setOffset(-15, -10);
  }

  update(delta: number) {
    this.y += this.speed * delta;
  }

  takeDamage(amount: number): boolean {
    this.hp -= amount;
    return this.hp <= 0;
  }
}

export class EnemyAI {
  private scene: Phaser.Scene;
  private enemies: Enemy[] = [];
  private spawnTimer: number = 0;
  private spawnInterval: number = 1000;
  private maxEnemies: number = 10;

  constructor(scene: Phaser.Scene) {
    this.scene = scene;
  }

  update(time: number, delta: number) {
    this.spawnTimer += delta;
    if (this.spawnTimer >= this.spawnInterval && this.enemies.length < this.maxEnemies) {
      this.spawnTimer = 0;
      this.spawnEnemy();
    }

    for (let i = this.enemies.length - 1; i >= 0; i--) {
      const enemy = this.enemies[i];
      enemy.update(delta);
      if (enemy.y > this.scene.cameras.main.height + 50) {
        this.removeEnemy(enemy);
      }
    }
  }

  private spawnEnemy() {
    const x = Phaser.Math.Between(20, this.scene.cameras.main.width - 20);
    const y = -20;
    const type: 'ship' | 'asteroid' = Math.random() > 0.5 ? 'ship' : 'asteroid';
    const enemy = new Enemy({
      scene: this.scene,
      x,
      y,
      type,
    });
    this.enemies.push(enemy);
  }

  getEnemies(): Enemy[] {
    return this.enemies;
  }

  removeEnemy(enemy: Enemy) {
    const index = this.enemies.indexOf(enemy);
    if (index !== -1) {
      this.enemies.splice(index, 1);
    }
    enemy.destroy();
  }
}