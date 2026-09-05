import Phaser from 'phaser';

export interface WeaponConfig {
  speed: number;
  damage: number;
  fireRate?: number; // ms between shots
}

export interface ProjectileConfig extends WeaponConfig {
  origin: Phaser.GameObjects.GameObject;
  target?: Phaser.GameObjects.GameObject;
  direction?: Phaser.Math.Vector2;
}

export interface CombatCallbacks {
  onEnemyHit?: (enemy: Phaser.GameObjects.GameObject, damage: number) => void;
  onPlayerHit?: (damage: number) => void;
}

export class CombatSystem {
  private scene: Phaser.Scene;
  private projectiles: Phaser.Physics.Arcade.Group;
  private player: Phaser.GameObjects.GameObject;
  private enemies: Phaser.Physics.Arcade.Group;
  private callbacks: CombatCallbacks;
  private lastFireTime: number = 0;
  private fireRate: number = 200; // default ms

  constructor(scene: Phaser.Scene, config: {
    player: Phaser.GameObjects.GameObject;
    enemies: Phaser.Physics.Arcade.Group;
    callbacks?: CombatCallbacks;
  }) {
    this.scene = scene;
    this.player = config.player;
    this.enemies = config.enemies;
    this.callbacks = config.callbacks || {};

    // Create projectile group
    this.projectiles = this.scene.physics.add.group({
      defaultKey: 'projectile',
      maxSize: 50
    });

    // Add collision between projectiles and enemies
    this.scene.physics.add.overlap(
      this.projectiles,
      this.enemies,
      this.handleProjectileEnemyCollision,
      undefined,
      this
    );

    // Add collision between projectiles and player (for enemy fire later)
    this.scene.physics.add.overlap(
      this.projectiles,
      this.player,
      this.handleProjectilePlayerCollision,
      undefined,
      this
    );
  }

  fireWeapon(source: Phaser.GameObjects.GameObject, config: WeaponConfig): void {
    const now = this.scene.time.now;
    if (now - this.lastFireTime < (config.fireRate ?? this.fireRate)) return;
    this.lastFireTime = now;

    // Determine direction: if source is player, fire toward nearest enemy; else toward player
    let direction: Phaser.Math.Vector2;
    if (source === this.player) {
      const nearestEnemy = this.findNearestEnemy(source);
      if (nearestEnemy) {
        direction = new Phaser.Math.Vector2(
          nearestEnemy.x - (source as any).x,
          nearestEnemy.y - (source as any).y
        ).normalize();
      } else {
        direction = new Phaser.Math.Vector2(1, 0); // default right
      }
    } else {
      // Enemy firing at player
      direction = new Phaser.Math.Vector2(
        (this.player as any).x - (source as any).x,
        (this.player as any).y - (source as any).y
      ).normalize();
    }

    // Create projectile
    const projectile = this.scene.add.rectangle(
      (source as any).x,
      (source as any).y,
      8,
      8,
      0xffff00
    );
    this.scene.physics.add.existing(projectile);
    (projectile.body as Phaser.Physics.Arcade.Body).setVelocity(
      direction.x * config.speed,
      direction.y * config.speed
    );
    (projectile.body as Phaser.Physics.Arcade.Body).setCollideWorldBounds(true);
    (projectile.body as Phaser.Physics.Arcade.Body).onWorldBounds = true;

    // Store damage on projectile
    (projectile as any).damage = config.damage;
    (projectile as any).source = source;

    this.projectiles.add(projectile);

    // Auto-destroy after 2 seconds
    this.scene.time.delayedCall(2000, () => {
      if (projectile.active) projectile.destroy();
    });
  }

  update(time: number, delta: number): void {
    // Additional per-frame logic if needed (e.g., homing, trail effects)
    // For now, projectiles are handled by physics.
  }

  private findNearestEnemy(source: Phaser.GameObjects.GameObject): Phaser.GameObjects.GameObject | null {
    let nearest: Phaser.GameObjects.GameObject | null = null;
    let minDist = Number.MAX_VALUE;
    const sourceX = (source as any).x;
    const sourceY = (source as any).y;

    this.enemies.children.each((enemy: Phaser.GameObjects.GameObject) => {
      const dist = Phaser.Math.Distance.Between(sourceX, sourceY, (enemy as any).x, (enemy as any).y);
      if (dist < minDist) {
        minDist = dist;
        nearest = enemy;
      }
      return true;
    });

    return nearest;
  }

  private handleProjectileEnemyCollision(
    projectile: Phaser.GameObjects.GameObject,
    enemy: Phaser.GameObjects.GameObject
  ): void {
    const damage = (projectile as any).damage || 0;
    projectile.destroy();
    if (this.callbacks.onEnemyHit) {
      this.callbacks.onEnemyHit(enemy, damage);
    }
  }

  private handleProjectilePlayerCollision(
    projectile: Phaser.GameObjects.GameObject,
    player: Phaser.GameObjects.GameObject
  ): void {
    // Only damage player if projectile came from an enemy
    if ((projectile as any).source !== this.player) {
      const damage = (projectile as any).damage || 0;
      projectile.destroy();
      if (this.callbacks.onPlayerHit) {
        this.callbacks.onPlayerHit(damage);
      }
    }
  }
}