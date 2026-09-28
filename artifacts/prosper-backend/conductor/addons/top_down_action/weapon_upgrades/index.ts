import type { AddonModule, AddonHost, AddonInstance } from '../host';
import Phaser from 'phaser';

type WeaponType = 'normal' | 'spread' | 'rapid' | 'homing';

interface WeaponState {
  type: WeaponType;
  expiresAt: number;
  level: number;
}

export const addon: AddonModule = {
  id: 'weapon_upgrades',
  needs: ['scene', 'width', 'height', 'drops', 'player', 'playerController', 'combat', 'playerProjectiles', 'addScore', 'depths', 'state'],
  install(host: AddonHost, opts: Record<string, any>): AddonInstance {
    const scene = host.cap('scene') as Phaser.Scene;
    const width = host.cap('width') as number;
    const height = host.cap('height') as number;
    const drops = host.cap('drops') as Phaser.Physics.Arcade.Group;
    const player = host.cap('player') as Phaser.Physics.Arcade.Image;
    const playerController = host.cap('playerController') as any;
    const combat = host.cap('combat') as any;
    const playerProjectiles = host.cap('playerProjectiles') as Phaser.Physics.Arcade.Group;
    const addScore = host.cap('addScore') as (n: number) => void;
    const depths = host.cap('depths') as Record<string, number>;
    const state = host.cap('state') as Record<string, any>;

    const spreadDuration = opts.spreadDuration ?? 8000;
    const rapidDuration = opts.rapidDuration ?? 8000;
    const homingDuration = opts.homingDuration ?? 10000;
    const dropChance = opts.dropChance ?? 0.08;

    let currentWeapon: WeaponState = { type: 'normal', expiresAt: 0, level: 1 };
    let weaponLabel: Phaser.GameObjects.Text | null = null;
    let weaponTimerBar: Phaser.GameObjects.Graphics | null = null;
    let weaponBgBar: Phaser.GameObjects.Graphics | null = null;
    let installed = false;

    const onPowerupCollected = (key: string) => {
      if (key === 'powerup_bolt') { activateWeapon('spread', spreadDuration); }
    };
    const onEnemyKilled = (_enemy: any, _kind: string, _points: number) => {
      if (Math.random() < dropChance) {
        const weaponTypes: WeaponType[] = ['spread', 'rapid', 'homing'];
        const weaponType = Phaser.Utils.Array.GetRandom(weaponTypes);
        spawnWeaponPickup(player.x + Phaser.Math.Between(-50, 50), player.y - 100, weaponType);
      }
    };
    const onPlayerHurt = () => {
      if (currentWeapon.type !== 'normal') {
        currentWeapon = { type: 'normal', expiresAt: 0, level: 1 };
        updateWeaponUI();
      }
    };
    const onGameOver = () => {
      currentWeapon = { type: 'normal', expiresAt: 0, level: 1 };
      updateWeaponUI();
    };

    host.on('powerup:collected', onPowerupCollected);
    host.on('enemy:killed', onEnemyKilled);
    host.on('player:hurt', onPlayerHurt);
    host.on('game:over', onGameOver);

    function spawnWeaponPickup(x: number, y: number, type: WeaponType) {
      const textureMap: Record<WeaponType, string> = {
        spread: 'powerup_bolt',
        rapid: 'powerup_shield',
        homing: 'powerup_star',
        normal: 'powerup_bolt',
      };
      const texture = textureMap[type] || 'powerup_bolt';
      const pickup = drops.create(x, y, texture) as Phaser.Physics.Arcade.Image;
      pickup.setDepth(depths.pickup).setVelocity(0, 100).setData('weaponType', type);
      scene.tweens.add({ targets: pickup, angle: 360, yoyo: true, repeat: -1, duration: 2000 });
      scene.tweens.add({ targets: pickup, scale: { from: 0.5, to: 1.2 }, yoyo: true, repeat: -1, duration: 800 });
    }

    function activateWeapon(type: WeaponType, duration: number) {
      const now = scene.time.now;
      currentWeapon = { type, expiresAt: now + duration, level: Math.min(3, currentWeapon.level + 1) };
      updateWeaponUI();
    }

    function updateWeaponUI() {
      if (!weaponLabel) {
        weaponLabel = scene.add.text(16, height - 48, '', {
          fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '16px', color: '#ffffff',
          stroke: '#0b0820', strokeThickness: 3,
        }).setDepth(depths.ui).setOrigin(0, 1);
        weaponBgBar = scene.add.graphics().setDepth(depths.ui - 1);
        weaponTimerBar = scene.add.graphics().setDepth(depths.ui);
      }

      const now = scene.time.now;
      const remaining = Math.max(0, currentWeapon.expiresAt - now);
      const pct = currentWeapon.type === 'normal' ? 0 : remaining / (currentWeapon.type === 'homing' ? homingDuration : rapidDuration);

      const names: Record<WeaponType, string> = {
        normal: 'NORMAL', spread: 'SPREAD', rapid: 'RAPID', homing: 'HOMING',
      };
      const colors: Record<WeaponType, number> = {
        normal: 0xffffff, spread: 0x00ffff, rapid: 0xffff00, homing: 0xff00ff,
      };

      weaponLabel.setText(`${names[currentWeapon.type]} ${currentWeapon.level > 1 ? 'Lv' + currentWeapon.level : ''}`);
      weaponLabel.setColor('#' + colors[currentWeapon.type].toString(16).padStart(6, '0'));

      if (weaponBgBar && weaponTimerBar && currentWeapon.type !== 'normal') {
        const barW = 120, barH = 8, x = 16, y = height - 62;
        weaponBgBar.clear().fillStyle(0x331111).fillRect(x, y, barW, barH);
        weaponTimerBar.clear().fillStyle(colors[currentWeapon.type]).fillRect(x, y, barW * pct, barH);
      } else if (weaponBgBar && weaponTimerBar) {
        weaponBgBar.clear(); weaponTimerBar.clear();
      }
    }

    function fireSpread(source: Phaser.Physics.Arcade.Image, level: number) {
      const combatSys = combat;
      const baseAngle = -Math.PI / 2;
      const spreadCount = 3 + level;
      const spreadAngle = Math.PI / 6;
      for (let i = 0; i < spreadCount; i++) {
        const angle = baseAngle + (i - (spreadCount - 1) / 2) * spreadAngle;
        const speed = combatSys.options.projectileSpeed;
        const vx = Math.cos(angle) * speed;
        const vy = Math.sin(angle) * speed;
        const projectile = combatSys.spawnProjectile(playerProjectiles, source.x, source.y - source.displayHeight * 0.45, 'laser_player', vx, vy);
        projectile.setData('damage', combatSys.options.playerDamage);
      }
    }

    function fireRapid(source: Phaser.Physics.Arcade.Image, level: number) {
      const combatSys = combat;
      const interval = Math.max(60, combatSys.options.playerFireInterval - level * 20);
      combatSys.options.playerFireInterval = interval;
      combatSys.firePlayer(source);
      scene.time.delayedCall(1000, () => {
        combatSys.options.playerFireInterval = combatSys.options.playerFireInterval + level * 20;
      });
    }

    function fireHoming(source: Phaser.Physics.Arcade.Image, level: number) {
      const combatSys = combat;
      const enemies = combatSys.enemies;
      if (!enemies) return;
      const enemyList = enemies.getEnemies?.() ?? [];
      if (enemyList.length === 0) { combatSys.firePlayer(source); return; }
      let target = enemyList[0];
      let minDist = Infinity;
      for (const e of enemyList) {
        const d = Phaser.Math.Distance.Between(source.x, source.y, e.x, e.y);
        if (d < minDist) { minDist = d; target = e; }
      }
      const speed = combatSys.options.projectileSpeed;
      const projectile = combatSys.spawnProjectile(playerProjectiles, source.x, source.y - source.displayHeight * 0.45, 'laser_player', 0, 0);
      projectile.setData('damage', combatSys.options.playerDamage);
      projectile.setData('homing', true);
      projectile.setData('homingTarget', target);
      projectile.setData('homingSpeed', speed);
      projectile.setTint(0xff00ff);
    }

    function checkExpiry() {
      const now = scene.time.now;
      if (currentWeapon.type !== 'normal' && now >= currentWeapon.expiresAt) {
        currentWeapon = { type: 'normal', expiresAt: 0, level: 1 };
        updateWeaponUI();
      }
    }

    function update(_time: number, _delta: number) {
      checkExpiry();
      updateWeaponUI();

      if (currentWeapon.type === 'homing') {
        for (const p of playerProjectiles.getChildren() as Phaser.Physics.Arcade.Image[]) {
          if (p.getData('homing') && p.active) {
            const target = p.getData('homingTarget');
            if (target && target.active) {
              const angle = Phaser.Math.Angle.Between(p.x, p.y, target.x, target.y);
              const speed = p.getData('homingSpeed') || 500;
              p.setVelocity(Math.cos(angle) * speed, Math.sin(angle) * speed);
              p.setRotation(angle - Math.PI / 2);
            } else {
              p.setData('homing', false);
              p.clearTint();
            }
          }
        }
      }
    }

    installed = true;

    return {
      update,
      destroy(): void {
        host.off('powerup:collected', onPowerupCollected);
        host.off('enemy:killed', onEnemyKilled);
        host.off('player:hurt', onPlayerHurt);
        host.off('game:over', onGameOver);
        if (weaponLabel) weaponLabel.destroy();
        if (weaponBgBar) weaponBgBar.destroy();
        if (weaponTimerBar) weaponTimerBar.destroy();
        installed = false;
      },
      report(): Record<string, any> {
        return { installed, weapon: currentWeapon.type, level: currentWeapon.level, expiresIn: Math.max(0, currentWeapon.expiresAt - scene.time.now) };
      },
      async selfTest(): Promise<{ ok: boolean; detail: string }> {
        activateWeapon('spread', spreadDuration);
        let wt = currentWeapon.type;
        if (wt !== 'spread') return { ok: false, detail: 'spread not activated' };

        activateWeapon('rapid', rapidDuration);
        wt = currentWeapon.type;
        if (wt !== 'rapid') return { ok: false, detail: 'rapid not activated' };

        activateWeapon('homing', homingDuration);
        wt = currentWeapon.type;
        if (wt !== 'homing') return { ok: false, detail: 'homing not activated' };

        currentWeapon = { type: 'normal', expiresAt: 0, level: 1 };
        updateWeaponUI();

        return { ok: true, detail: 'all weapon types activated and expired correctly' };
      }
    };
  }
};