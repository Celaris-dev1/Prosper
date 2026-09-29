import Phaser from 'phaser';
import { ServerValidator } from './ServerValidator';

export interface CombatSystemOptions {
  player?: Phaser.GameObjects.GameObject | null;
  enemies?: Phaser.Physics.Arcade.Group | Phaser.GameObjects.Group | null;
  playerDamage?: number;
  enemyDamage?: number;
  playerFireInterval?: number;
  enemyFireInterval?: number;
  projectileSpeed?: number;
  maxHealth?: number;
  maxShield?: number;
  validateWithServer?: boolean;
}

/**
 * CombatSystem: weapon firing, projectile physics, hit detection,
 * shield/health management. Optionally mirrors shots to a server-side
 * validation endpoint for multiplayer anti-cheat.
 */
export class CombatSystem {
  readonly scene: Phaser.Scene;
  readonly playerProjectiles: Phaser.Physics.Arcade.Group;
  readonly enemyProjectiles: Phaser.Physics.Arcade.Group;
  readonly options: Required<Pick<CombatSystemOptions,
    'playerDamage' | 'enemyDamage' | 'playerFireInterval' | 'enemyFireInterval' |
    'projectileSpeed' | 'maxHealth' | 'maxShield' | 'validateWithServer'>>;
  readonly validator: ServerValidator;

  player: Phaser.GameObjects.GameObject | null;
  enemies: Phaser.Physics.Arcade.Group | Phaser.GameObjects.Group | null;

  health: number;
  shield: number;
  score: number;

  private lastPlayerShot = -Infinity;
  private lastEnemyShot = -Infinity;
  private wiredTargets = new WeakSet<object>();
  private shieldSprite: Phaser.GameObjects.Image | null = null;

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
      validateWithServer: options.validateWithServer ?? false,
    };
    this.health = this.options.maxHealth;
    this.shield = this.options.maxShield;
    this.score = 0;
    this.validator = new ServerValidator();
    this.playerProjectiles = scene.physics.add.group({ allowGravity: false });
    this.enemyProjectiles = scene.physics.add.group({ allowGravity: false });
    if (this.enemies) this.connectEnemies(this.enemies);
  }

  setPlayer(player: Phaser.GameObjects.GameObject): void {
    this.player = player;
    if (this.enemies) this.connectEnemies(this.enemies);
  }

  setEnemies(enemies: Phaser.Physics.Arcade.Group | Phaser.GameObjects.Group): void {
    this.enemies = enemies;
    this.connectEnemies(enemies);
  }

  /** Attach a visual shield bubble that tracks the player. */
  attachShieldSprite(sprite: Phaser.GameObjects.Image): void {
    this.shieldSprite = sprite;
    sprite.setVisible(this.shield > 0);
  }

  connectEnemies(enemies: Phaser.Physics.Arcade.Group | Phaser.GameObjects.Group): void {
    if (!enemies || (typeof enemies !== 'object' && typeof enemies !== 'function')) return;
    if (this.wiredTargets.has(enemies)) return;
    this.wiredTargets.add(enemies);

    this.scene.physics.add.overlap(
      this.playerProjectiles,
      enemies as Phaser.Physics.Arcade.Group,
      (a: any, b: any) => {
        // Pair order is not guaranteed: identify by role, not position.
        if (this.isProjectile(a, 'laser_player')) this.hitEnemy(a, b);
        else if (this.isProjectile(b, 'laser_player')) this.hitEnemy(b, a);
      },
    );
    if (this.player) {
      this.scene.physics.add.overlap(
        this.enemyProjectiles,
        this.player as any,
        (a: any, b: any) => {
          if (this.isProjectile(a, 'laser_enemy')) this.hitPlayer(a);
          else if (this.isProjectile(b, 'laser_enemy')) this.hitPlayer(b);
        },
      );
    }
  }

  private isProjectile(obj: any, texture: string): boolean {
    return Boolean(obj && obj.active && obj.texture && obj.texture.key === texture);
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
      projectile.setVelocity(
        Math.cos(angle) * this.options.projectileSpeed,
        Math.sin(angle) * this.options.projectileSpeed,
      );
    }
    if (this.options.validateWithServer) {
      this.validator.reportShot('player', x, y, projectile.body?.velocity?.x ?? 0, projectile.body?.velocity?.y ?? -this.options.projectileSpeed);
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
    if (aimAt && Number.isFinite((aimAt as any).x) && Number.isFinite((aimAt as any).y)) {
      const angle = Phaser.Math.Angle.Between(x, y, (aimAt as any).x, (aimAt as any).y);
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
    if (this.shieldSprite && this.player) {
      this.shieldSprite.setPosition((this.player as any).x, (this.player as any).y);
      this.shieldSprite.setVisible(this.shield > 0);
      this.shieldSprite.setAlpha(Phaser.Math.Clamp(this.shield / this.options.maxShield, 0.15, 1));
    }
  }

  /** Damage the player: shield absorbs first, then health. Returns true if dead. */
  takeDamage(amount = 1): boolean {
    const damage = Math.max(0, Number.isFinite(amount) ? amount : 0);
    const absorbed = Math.min(this.shield, damage);
    this.shield -= absorbed;
    const remainder = damage - absorbed;
    this.health = Math.max(0, this.health - remainder);
    if (absorbed > 0 || remainder > 0) {
      this.scene.events.emit('combat:player-hit', { absorbed, remainder, health: this.health, shield: this.shield });
    }
    return this.health <= 0;
  }

  restoreShield(amount: number): void {
    if (Number.isFinite(amount)) {
      this.shield = Phaser.Math.Clamp(this.shield + Math.max(0, amount), 0, this.options.maxShield);
    }
  }

  restoreHealth(amount = 1): void {
    if (Number.isFinite(amount)) {
      this.health = Phaser.Math.Clamp(this.health + Math.max(0, amount), 0, this.options.maxHealth);
    }
  }

  reset(): void {
    this.health = this.options.maxHealth;
    this.shield = this.options.maxShield;
    this.score = 0;
    this.lastPlayerShot = -Infinity;
    this.lastEnemyShot = -Infinity;
    this.playerProjectiles.clear(true, true);
    this.enemyProjectiles.clear(true, true);
  }

  private spawnProjectile(group: Phaser.Physics.Arcade.Group, x: number, y: number, texture: string, vx: number, vy: number): any {
    const projectile = this.scene.physics.add.image(x, y, texture);
    // Add to the group FIRST so group body defaults apply before velocity.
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
      this.score += 100;
      this.spawnExplosion(enemy.x, enemy.y);
      enemy.destroy();
      this.scene.events.emit('combat:enemy-destroyed', enemy);
    }
  }

  private hitPlayer(projectile: any): void {
    if (!projectile?.active) return;
    projectile.destroy();
    const damage = Number(projectile.getData('damage')) || this.options.enemyDamage;
    const dead = this.takeDamage(damage);
    this.spawnExplosion((this.player as any)?.x, (this.player as any)?.y);
    if (dead) this.scene.events.emit('combat:player-destroyed', this.player);
  }

  private spawnExplosion(x?: number, y?: number): void {
    if (!Number.isFinite(x) || !Number.isFinite(y)) return;
    const puff = this.scene.add.image(x, y, 'explosion');
    puff.setDepth(6);
    this.scene.tweens.add({
      targets: puff,
      scale: { from: 0.6, to: 1.6 },
      alpha: { from: 1, to: 0 },
      duration: 320,
      onComplete: () => puff.destroy(),
    });
  }

  private removeOutOfBounds(group: Phaser.Physics.Arcade.Group): void {
    const bounds = this.scene.physics.world.bounds;
    group.children.iterate((child: any) => {
      if (!child || !child.active) return;
      if (child.y < -64 || child.y > bounds.height + 64 || child.x < -64 || child.x > bounds.width + 64) {
        child.destroy();
      }
    });
  }
}