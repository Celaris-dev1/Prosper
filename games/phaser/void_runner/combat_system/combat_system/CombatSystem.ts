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

export interface CombatEventMap {
  'combat:enemy-destroyed': any;
  'combat:player-hit': { damage: number; shield: number; health: number };
  'combat:player-destroyed': void;
  'combat:player-fired': { x: number; y: number };
  'combat:enemy-fired': { x: number; y: number };
}

/**
 * CombatSystem: weapon firing, projectile physics, hit detection,
 * shield/health management. Pure logic service — integration_pass wires
 * it into the game scene; it never creates the Phaser.Game itself.
 */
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
  private destroyed = false;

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
    if (this.enemies) this.connectEnemies(this.enemies);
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
      (a: any, b: any) => {
        // Pair order is not guaranteed: identify by checking which one
        // belongs to the projectile group before damaging.
        const projectile = this.playerProjectiles.contains(a) ? a : b;
        const enemy = projectile === a ? b : a;
        this.hitEnemy(projectile, enemy);
      },
    );
    if (this.player) {
      this.scene.physics.add.overlap(
        this.enemyProjectiles,
        this.player,
        (a: any, b: any) => {
          const projectile = this.enemyProjectiles.contains(a) ? a : b;
          this.hitPlayer(projectile);
        },
      );
    }
  }

  /** Returns the spawned projectile, or null when throttled/unavailable. */
  firePlayer(source: any = this.player, targetX?: number, targetY?: number): any | null {
    if (this.destroyed) return null;
    const now = this.scene.time.now;
    if (!source || now - this.lastPlayerShot < this.options.playerFireInterval) return null;
    this.lastPlayerShot = now;
    const x = Number(source.x);
    const y = Number(source.y) - Math.max(12, Number(source.displayHeight || 32) * 0.45);
    const projectile = this.spawnProjectile(this.playerProjectiles, x, y, 'laser_player', 0, -this.options.projectileSpeed);
    projectile.setData('damage', this.options.playerDamage);
    projectile.setData('owner', 'player');
    if (targetX !== undefined && targetY !== undefined && Number.isFinite(targetX) && Number.isFinite(targetY)) {
      const angle = Phaser.Math.Angle.Between(x, y, targetX, targetY);
      projectile.setVelocity(
        Math.cos(angle) * this.options.projectileSpeed,
        Math.sin(angle) * this.options.projectileSpeed,
      );
    }
    this.scene.events.emit('combat:player-fired', { x, y });
    return projectile;
  }

  fireEnemy(xOrEnemy: number | any, yOrTarget?: number | any, target?: any): any | null {
    if (this.destroyed) return null;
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
    projectile.setData('owner', 'enemy');
    this.scene.events.emit('combat:enemy-fired', { x, y });
    return projectile;
  }

  update(_time?: number, _delta?: number): void {
    this.removeOutOfBounds(this.playerProjectiles);
    this.removeOutOfBounds(this.enemyProjectiles);
  }

  /** Shield absorbs first; overflow hits health. Returns true when health hits 0. */
  takeDamage(amount = 1): boolean {
    const damage = Math.max(0, Number.isFinite(amount) ? amount : 0);
    const absorbed = Math.min(this.shield, damage);
    this.shield -= absorbed;
    const remainder = damage - absorbed;
    this.health = Math.max(0, this.health - remainder);
    this.scene.events.emit('combat:player-hit', { damage, shield: this.shield, health: this.health });
    if (this.health <= 0) {
      this.destroyed = true;
      this.scene.events.emit('combat:player-destroyed');
      return true;
    }
    return false;
  }

  restoreShield(amount: number): void {
    if (Number.isFinite(amount)) {
      this.shield = Phaser.Math.Clamp(this.shield + Math.max(0, amount), 0, this.options.maxShield);
    }
  }

  restoreHealth(amount = 1): void {
    if (Number.isFinite(amount)) {
      this.health = Phaser.Math.Clamp(this.health + Math.max(0, amount), 0, this.options.maxHealth);
      if (this.health > 0) this.destroyed = false;
    }
  }

  reset(): void {
    this.health = this.options.maxHealth;
    this.shield = this.options.maxShield;
    this.destroyed = false;
    this.lastPlayerShot = -Infinity;
    this.lastEnemyShot = -Infinity;
    this.playerProjectiles.clear(true, true);
    this.enemyProjectiles.clear(true, true);
  }

  private spawnProjectile(
    group: Phaser.Physics.Arcade.Group,
    x: number,
    y: number,
    texture: string,
    vx: number,
    vy: number,
  ): any {
    const projectile = this.scene.physics.add.image(x, y, texture);
    // Add to the group FIRST: Group.add applies the group's body defaults,
    // so velocity set before it is wiped and the shot hangs in place.
    group.add(projectile);
    projectile.setActive(true).setVisible(true);
    projectile.setDepth(5);
    const body = projectile.body as Phaser.Physics.Arcade.Body;
    body.allowGravity = false;
    body.setSize(Math.max(4, projectile.width * 0.55), Math.max(8, projectile.height * 0.8), true);
    projectile.setVelocity(vx, vy);
    projectile.setCollideWorldBounds(false);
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
    const damage = Number(projectile.getData('damage')) || this.options.enemyDamage;
    this.takeDamage(damage);
  }

  private removeOutOfBounds(group: Phaser.Physics.Arcade.Group): void {
    const bounds = this.scene.physics.world.bounds;
    group.children.iterate((child: any) => {
      if (!child || !child.active) return;
      if (
        child.y < -64 || child.y > bounds.height + 64 ||
        child.x < -64 || child.x > bounds.width + 64
      ) {
        child.destroy();
      }
      return true;
    });
  }
}