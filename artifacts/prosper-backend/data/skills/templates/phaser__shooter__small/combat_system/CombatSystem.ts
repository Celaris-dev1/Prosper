import Phaser from 'phaser';

export interface CombatSystemOptions {
  player?: any;
  enemies?: any;
  playerDamage?: number;
  enemyDamage?: number;
  playerFireInterval?: number;
  enemyFireInterval?: number;
  projectileSpeed?: number;
  maxHealth?: number;
  maxShield?: number;
}

export class CombatSystem {
  readonly scene: Phaser.Scene;
  readonly playerProjectiles: Phaser.Physics.Arcade.Group;
  readonly enemyProjectiles: Phaser.Physics.Arcade.Group;
  readonly options: Required<Pick<CombatSystemOptions,
    'playerDamage' | 'enemyDamage' | 'playerFireInterval' | 'enemyFireInterval' | 'projectileSpeed' | 'maxHealth' | 'maxShield'>>;
  player: any;
  enemies: any;
  health: number;
  shield: number;
  private lastPlayerShot = -Infinity;
  private lastEnemyShot = -Infinity;
  private wiredTargets = new WeakSet<object>();

  constructor(scene: Phaser.Scene, options: CombatSystemOptions = {}) {
    this.scene = scene;
    this.player = options.player ?? null;
    this.enemies = options.enemies ?? null;
    this.options = {
      playerDamage: options.playerDamage ?? 1,
      enemyDamage: options.enemyDamage ?? 1,
      playerFireInterval: options.playerFireInterval ?? 180,
      enemyFireInterval: options.enemyFireInterval ?? 700,
      projectileSpeed: options.projectileSpeed ?? 560,
      maxHealth: options.maxHealth ?? 3,
      maxShield: options.maxShield ?? 100,
    };
    this.health = this.options.maxHealth;
    this.shield = this.options.maxShield;
    this.playerProjectiles = scene.physics.add.group({
      allowGravity: false,
      runChildUpdate: false,
    });
    this.enemyProjectiles = scene.physics.add.group({
      allowGravity: false,
      runChildUpdate: false,
    });
    if (this.enemies) this.connectEnemies(this.enemies);
  }

  setPlayer(player: any): void {
    this.player = player;
  }

  setEnemies(enemies: any): void {
    this.enemies = enemies;
    this.connectEnemies(enemies);
  }

  connectEnemies(enemies: any): void {
    if (!enemies || (typeof enemies !== 'object' && typeof enemies !== 'function')) return;
    if (this.wiredTargets.has(enemies)) return;
    this.wiredTargets.add(enemies);

    this.scene.physics.add.overlap(
      this.playerProjectiles,
      enemies,
      (projectile: any, enemy: any) => this.hitEnemy(projectile, enemy),
    );
    if (this.player) {
      this.scene.physics.add.overlap(
        this.enemyProjectiles,
        this.player,
        (projectile: any) => this.hitPlayer(projectile),
      );
    }
  }

  firePlayer(source: any = this.player, targetX?: number, targetY?: number): any | null {
    const now = this.scene.time.now;
    if (!source || now - this.lastPlayerShot < this.options.playerFireInterval) return null;
    this.lastPlayerShot = now;
    const x = Number(source.x);
    const y = Number(source.y) - Math.max(12, Number(source.displayHeight || 32) * 0.45);
    const projectile = this.spawnProjectile(this.playerProjectiles, x, y, 'laser_player', 0, -this.options.projectileSpeed);
    projectile.setData('damage', this.options.playerDamage);
    if (targetX !== undefined && targetY !== undefined) {
      const angle = Phaser.Math.Angle.Between(x, y, targetX, targetY);
      projectile.setVelocity(Math.cos(angle) * this.options.projectileSpeed, Math.sin(angle) * this.options.projectileSpeed);
    }
    return projectile;
  }

  fireEnemy(xOrEnemy: number | any, yOrTarget?: number | any, target?: any): any | null {
    const now = this.scene.time.now;
    if (now - this.lastEnemyShot < this.options.enemyFireInterval) return null;
    this.lastEnemyShot = now;

    let x: number;
    let y: number;
    let aimAt = target;
    if (typeof xOrEnemy === 'number') {
      x = xOrEnemy;
      y = Number(yOrTarget);
    } else {
      x = Number(xOrEnemy?.x);
      y = Number(xOrEnemy?.y);
      aimAt = yOrTarget ?? target ?? this.player;
    }
    if (!Number.isFinite(x) || !Number.isFinite(y)) return null;

    let velocityX = 0;
    let velocityY = this.options.projectileSpeed * 0.62;
    if (aimAt && Number.isFinite(aimAt.x) && Number.isFinite(aimAt.y)) {
      const angle = Phaser.Math.Angle.Between(x, y, aimAt.x, aimAt.y);
      velocityX = Math.cos(angle) * this.options.projectileSpeed * 0.62;
      velocityY = Math.sin(angle) * this.options.projectileSpeed * 0.62;
    }
    const projectile = this.spawnProjectile(this.enemyProjectiles, x, y, 'laser_enemy', velocityX, velocityY);
    projectile.setData('damage', this.options.enemyDamage);
    return projectile;
  }

  update(_time?: number, _delta?: number): void {
    this.removeOutOfBounds(this.playerProjectiles);
    this.removeOutOfBounds(this.enemyProjectiles);
  }

  takeDamage(amount = 1): boolean {
    const damage = Math.max(0, Number.isFinite(amount) ? amount : 0);
    const absorbed = Math.min(this.shield, damage);
    this.shield -= absorbed;
    const remainder = damage - absorbed;
    this.health = Math.max(0, this.health - remainder);
    return this.health <= 0;
  }

  restoreShield(amount: number): void {
    if (Number.isFinite(amount)) this.shield = Phaser.Math.Clamp(this.shield + Math.max(0, amount), 0, this.options.maxShield);
  }

  restoreHealth(amount = 1): void {
    if (Number.isFinite(amount)) this.health = Phaser.Math.Clamp(this.health + Math.max(0, amount), 0, this.options.maxHealth);
  }

  private spawnProjectile(group: Phaser.Physics.Arcade.Group, x: number, y: number, texture: string, vx: number, vy: number): any {
    const projectile = this.scene.physics.add.image(x, y, texture);
    // Add to the group FIRST: Group.add applies the group's body defaults
    // (velocity 0), so velocity set before it is wiped and the shot hangs.
    group.add(projectile);
    projectile.setActive(true).setVisible(true);
    projectile.setDepth(5);
    const body = projectile.body as Phaser.Physics.Arcade.Body;
    body.allowGravity = false;
    body.setAllowRotation(false);
    body.setSize(Math.max(4, projectile.width * 0.55), Math.max(8, projectile.height * 0.8), true);
    projectile.setVelocity(vx, vy);
    projectile.setCollideWorldBounds(false);
    projectile.once(Phaser.GameObjects.Events.DESTROY, () => undefined);
    return projectile;
  }

  private hitEnemy(projectile: any, enemy: any): void {
    if (!projectile?.active || !enemy?.active) return;
    projectile.destroy();
    const damage = Number(projectile.getData('damage')) || this.options.playerDamage;
    if (typeof enemy.takeDamage === 'function') {
      enemy.takeDamage(damage);
      return;
    }

    const remaining = Math.max(0, (Number(enemy.getData?.('health')) || Number(enemy.health) || 1) - damage);
    if (typeof enemy.setData === 'function') enemy.setData('health', remaining);
    enemy.health = remaining;
    if (remaining <= 0) {
      enemy.destroy();
      this.scene.events.emit('combat:enemy-destroyed', enemy);
    }
  }

  private hitPlayer(projectile: any): void {
    if (!projectile?.active) return;
    projectile.destroy();
    const isDead = this.takeDamage(Number(projectile.getData('damage')) || this.options.enemyDamage);
    this.scene.events.emit('combat:player-hit', { health: this.health, shield: this.shield, isDead });
  }

  private removeOutOfBounds(group: Phaser.Physics.Arcade.Group): void {
    const { width, height } = this.scene.scale;
    group.children.iterate((child: any) => {
      if (child && (child.x < -64 || child.x > width + 64 || child.y < -64 || child.y > height + 64)) {
        child.destroy();
      }
      return true;
    });
  }
}