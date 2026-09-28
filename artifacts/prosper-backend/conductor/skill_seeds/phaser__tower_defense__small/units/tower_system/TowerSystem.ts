import Phaser from 'phaser';

export type TowerType = 'gun' | 'cannon' | 'frost';

export interface TowerOptions {
  range: number;
  fireRate: number;
  damage: number;
  cost: number;
  projectileSpeed: number;
  splash: boolean;
  slow: boolean;
  turretKey: string;
  projectileKey: string;
}

export const TOWER_TYPES: Record<TowerType, TowerOptions & { name: string }> = {
  gun: { name: 'Gun Tower', range: 220, fireRate: 400, damage: 2, cost: 40, projectileSpeed: 280, splash: false, slow: false, turretKey: 'turret_gun', projectileKey: 'projectile_bullet' },
  cannon: { name: 'Cannon', range: 180, fireRate: 900, damage: 4, cost: 75, projectileSpeed: 180, splash: true, slow: false, turretKey: 'turret_cannon', projectileKey: 'projectile_shell' },
  frost: { name: 'Frost Tower', range: 200, fireRate: 600, damage: 1, cost: 60, projectileSpeed: 200, splash: false, slow: true, turretKey: 'turret_frost', projectileKey: 'projectile_rocket' },
};

export interface TowerData {
  type: TowerType;
  level: number;
  x: number;
  y: number;
  gx: number;
  gy: number;
  range: number;
  fireRate: number;
  damage: number;
  projectileSpeed: number;
  splash: boolean;
  slow: boolean;
  lastShot: number;
  cost: number;
  upgradeCost: number;
  sprite: Phaser.Physics.Arcade.Image;
  turret: Phaser.GameObjects.Image;
}

export class TowerSystem {
  readonly scene: Phaser.Scene;
  readonly projectiles: Phaser.Physics.Arcade.Group;
  readonly towers: TowerData[] = [];

  constructor(scene: Phaser.Scene) {
    this.scene = scene;
    this.projectiles = scene.physics.add.group({
      allowGravity: false,
      runChildUpdate: false,
    });
  }

  placeTower(type: TowerType, gx: number, gy: number, x: number, y: number): TowerData | null {
    const config = TOWER_TYPES[type];
    if (!this.scene.textures.exists('tower_base') || !this.scene.textures.exists(config.turretKey)) {
      console.warn('[tower] texture missing for', type);
      return null;
    }
    const sprite = this.scene.physics.add.image(x, y, 'tower_base');
    sprite.setDepth(5);
    sprite.setScale(0.85);
    sprite.setOrigin(0.5);
    const body = sprite.body as Phaser.Physics.Arcade.Body;
    body.setCircle(Math.max(8, sprite.displayWidth * 0.25), 0, 0);

    const turret = this.scene.add.image(x, y, config.turretKey);
    turret.setDepth(6);
    turret.setScale(0.85);
    turret.setOrigin(0.5);

    const tower: TowerData = {
      type, level: 1, x, y, gx, gy,
      range: config.range, fireRate: config.fireRate, damage: config.damage,
      projectileSpeed: config.projectileSpeed, splash: config.splash, slow: config.slow,
      lastShot: 0, cost: config.cost, upgradeCost: Math.round(config.cost * 1.5),
      sprite, turret,
    };
    this.towers.push(tower);
    return tower;
  }

  getTowerAt(gx: number, gy: number): TowerData | null {
    return this.towers.find(t => t.gx === gx && t.gy === gy) ?? null;
  }

  upgradeTower(tower: TowerData): boolean {
    if (tower.level >= 3) return false;
    tower.level += 1;
    tower.damage = Math.round(tower.damage * 1.8);
    tower.range = Math.round(tower.range * 1.15);
    tower.fireRate = Math.round(tower.fireRate * 0.85);
    tower.projectileSpeed = Math.round(tower.projectileSpeed * 1.1);
    tower.upgradeCost = Math.round(tower.upgradeCost * 1.8);
    tower.turret.setTint(0xffffaa);
    return true;
  }

  sellTower(tower: TowerData): number {
    const refund = Math.round(tower.cost + tower.upgradeCost * 0.5 * (tower.level - 1));
    const idx = this.towers.indexOf(tower);
    if (idx >= 0) this.towers.splice(idx, 1);
    try { tower.sprite.destroy(); } catch { }
    try { tower.turret.destroy(); } catch { }
    return refund;
  }

  update(time: number, delta: number): void {
    for (const tower of this.towers) {
      if (!tower.sprite.active) continue;
      if (time < tower.lastShot + tower.fireRate) continue;

      const enemies = this.scene.children.list.filter(o => {
        const key = o && (o as any).texture?.key;
        return key && /enemy|tank|boss/.test(key);
      }) as Phaser.GameObjects.GameObject[];

      if (enemies.length === 0) continue;

      let target: any = null;
      let bestDist = Infinity;
      for (const enemy of enemies) {
        const e = enemy as any;
        if (!e.active || !e.body) continue;
        const dist = Phaser.Math.Distance.Between(tower.x, tower.y, e.x, e.y);
        if (dist < tower.range && dist < bestDist) {
          bestDist = dist;
          target = e;
        }
      }
      if (!target) continue;

      tower.lastShot = time;
      const angle = Math.atan2(target.y - tower.y, target.x - tower.x);
      tower.turret.rotation = angle;
      this.fireProjectile(tower, target);
    }

    this.projectiles.children.iterate((child: any) => {
      if (!child || !child.active) return true;
      const target = child.getData('target');
      if (!target || !target.active) { child.destroy(); return true; }
      const dx = target.x - child.x;
      const dy = target.y - child.y;
      const dist = Math.hypot(dx, dy);
      if (dist < 12) {
        this.onProjectileHit(child);
        return true;
      }
      const speed = child.speed || 250;
      child.body.setVelocity(dx / dist * speed, dy / dist * speed);
      return true;
    });
  }

  private fireProjectile(tower: TowerData, target: any): void {
    const projKey = TOWER_TYPES[tower.type].projectileKey;
    if (!this.scene.textures.exists(projKey)) return;
    const proj = this.scene.physics.add.image(tower.x, tower.y, projKey);
    proj.setDepth(7);
    proj.setScale(0.45);
    proj.setData('tower', tower);
    proj.setData('damage', tower.damage);
    proj.setData('splash', tower.splash);
    proj.setData('slow', tower.slow);
    proj.setData('target', target);
    (proj as any).speed = tower.projectileSpeed;
    this.projectiles.add(proj);
    this.scene.time.delayedCall(2500, () => {
      if (proj.active) proj.destroy();
    });
    if (this.scene.cache.audio.exists('sfx_click')) {
      this.scene.sound.play('sfx_click', { volume: 0.1 });
    }
  }

  private onProjectileHit(proj: any): void {
    const tower: TowerData = proj.getData('tower');
    const target: any = proj.getData('target');
    if (!target || !target.active) { proj.destroy(); return; }
    if (tower.slow) {
      target.setData('slowed', true);
      target.setData('slowFactor', 0.5);
    }
    if (tower.splash) {
      const nearby = this.scene.children.list.filter(o => {
        const key = o && (o as any).texture?.key;
        if (!key || !/enemy|tank|boss/.test(key)) return false;
        const e = o as any;
        return Phaser.Math.Distance.Between(target.x, target.y, e.x, e.y) < 70;
      });
      for (const e of nearby) this.damageEnemy(e as any, tower.damage);
    } else {
      this.damageEnemy(target, tower.damage);
    }
    proj.destroy();
  }

  private damageEnemy(enemy: any, dmg: number): void {
    if (!enemy.active) return;
    const hp = (enemy.getData('hp') || 1) - dmg;
    enemy.setData('hp', hp);
    if (hp <= 0) {
      enemy.setData('hp', 0);
      if (this.scene.anims.exists('explosion')) {
        const fx = this.scene.add.sprite(enemy.x, enemy.y, 'explosion_1').setDepth(20).setScale(0.4);
        fx.play('explosion');
        fx.once('animationcomplete', () => fx.destroy());
      }
      if (this.scene.cache.audio.exists('sfx_explode')) {
        this.scene.sound.play('sfx_explode', { volume: 0.2 });
      }
      this.scene.events.emit('tower:kill', enemy);
      enemy.destroy();
    } else {
      enemy.setTint(0xffaaaa);
      this.scene.time.delayedCall(70, () => {
        if (enemy.active) enemy.clearTint();
      });
    }
  }

  destroy(): void {
    this.towers.forEach(t => {
      try { t.sprite.destroy(); } catch { }
      try { t.turret.destroy(); } catch { }
    });
    this.towers.length = 0;
    this.projectiles.destroy(true);
  }
}
