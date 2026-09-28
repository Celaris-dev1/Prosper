import type { AddonModule, AddonHost, AddonInstance } from '../host';
import Phaser from 'phaser';

interface BossState {
  sprite: Phaser.Physics.Arcade.Image;
  maxHp: number;
  hp: number;
  phase: number;
  maxPhases: number;
  weakPointHp: number;
  weakPointActive: boolean;
  lastShotAt: number;
  patternTimer: number;
  entranceDone: boolean;
  hpBarBg: Phaser.GameObjects.Graphics;
  hpBarFg: Phaser.GameObjects.Graphics;
  label: Phaser.GameObjects.Text;
  weakPoint: Phaser.GameObjects.Image | null;
  destroyed: boolean;
}

export const addon: AddonModule = {
  id: 'boss',
  needs: ['scene', 'width', 'height', 'enemies', 'combat', 'player', 'enemyProjectiles', 'addScore', 'playerState', 'bosses', 'depths', 'state'],
  install(host: AddonHost, opts: Record<string, any>): AddonInstance {
    const scene = host.cap('scene') as Phaser.Scene;
    const width = host.cap('width') as number;
    const height = host.cap('height') as number;
    const enemies = host.cap('enemies') as any;
    const combat = host.cap('combat') as any;
    const player = host.cap('player') as Phaser.Physics.Arcade.Image;
    const enemyProjectiles = host.cap('enemyProjectiles') as Phaser.Physics.Arcade.Group;
    const addScore = host.cap('addScore') as (n: number) => void;
    const getPlayerState = host.cap('playerState') as () => any;
    const bosses = host.cap('bosses') as Phaser.Physics.Arcade.Group;
    const depths = host.cap('depths') as Record<string, number>;
    const state = host.cap('state') as Record<string, any>;

    const maxHp = opts.maxHp ?? 150;
    const maxPhases = opts.phases ?? 3;
    const weakPointHp = opts.weakPointHp ?? 30;

    let boss: BossState | null = null;
    let bossSpawned = false;
    let bossDefeated = false;

    function createBoss(wave: number) {
      if (bossSpawned || boss) return;
      bossSpawned = true;

      const bx = width / 2;
      const by = 80;
      const sprite = scene.add.image(bx, by, 'enemy_ufo') as Phaser.Physics.Arcade.Image;
      scene.physics.add.existing(sprite);
      sprite.setScale(1.8).setDepth(depths.enemy + 1);
      (sprite.body as Phaser.Physics.Arcade.Body).setSize(sprite.width * 0.6, sprite.height * 0.6, true).setAllowGravity(false);
      sprite.setData('kind', 'boss');
      sprite.setData('health', maxHp);

      const hpBarBg = scene.add.graphics().setDepth(depths.ui);
      const hpBarFg = scene.add.graphics().setDepth(depths.ui + 1);
      const label = scene.add.text(width / 2, 28, 'MOTHERSHIP', {
        fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '18px', color: '#ffcc00',
        stroke: '#0b0820', strokeThickness: 4,
      }).setOrigin(0.5).setDepth(depths.ui + 2).setVisible(false);

      const b: BossState = {
        sprite,
        maxHp,
        hp: maxHp,
        phase: 1,
        maxPhases,
        weakPointHp,
        weakPointActive: false,
        lastShotAt: scene.time.now,
        patternTimer: scene.time.now,
        entranceDone: false,
        hpBarBg,
        hpBarFg,
        label,
        weakPoint: null,
        destroyed: false,
      };

      boss = b;

      scene.tweens.add({
        targets: sprite,
        y: by,
        duration: 1200,
        ease: 'Back.out',
        onComplete: () => {
          b.entranceDone = true;
          b.label.setVisible(true);
          drawHpBar(b);
        }
      });

      bosses.add(sprite);
      host.emit('boss:start', 'mothership', maxHp);
    }

    function drawHpBar(b: BossState) {
      const { hpBarBg, hpBarFg, hp, maxHp } = b;
      const barW = 300;
      const barH = 16;
      const x = width / 2 - barW / 2;
      const y = 52;
      hpBarBg.clear().fillStyle(0x331111).fillRect(x, y, barW, barH);
      const pct = Phaser.Math.Clamp(hp / maxHp, 0, 1);
      hpBarFg.clear().fillStyle(pct > 0.5 ? 0x00cc44 : pct > 0.25 ? 0xffcc00 : 0xff3333).fillRect(x, y, barW * pct, barH);
    }

    function firePattern(b: BossState) {
      if (!b.entranceDone || b.destroyed) return;
      const now = scene.time.now;
      const { sprite, phase } = b;
      const target = player;

      if (!target || !target.active) return;

      const angleToPlayer = Phaser.Math.Angle.Between(sprite.x, sprite.y, target.x, target.y);
      const speed = 400;

      if (phase === 1) {
        for (let i = -2; i <= 2; i++) {
          const a = angleToPlayer + i * 0.15;
          fireBullet(sprite.x, sprite.y, Math.cos(a) * speed, Math.sin(a) * speed);
        }
      } else if (phase === 2) {
        const spiralBase = (now / 200) % (Math.PI * 2);
        for (let i = 0; i < 5; i++) {
          const a = spiralBase + i * (Math.PI * 2 / 5);
          fireBullet(sprite.x, sprite.y, Math.cos(a) * speed * 0.8, Math.sin(a) * speed * 0.8);
        }
      } else if (phase >= 3) {
        const telegraph = scene.add.line(sprite.x, sprite.y, 0, 0, target.x - sprite.x, target.y - sprite.y, 0xff0000).setDepth(depths.effect).setLineWidth(3).setAlpha(0.7);
        scene.tweens.add({ targets: telegraph, alpha: 0, duration: 800, onComplete: () => telegraph.destroy() });
        scene.time.delayedCall(900, () => {
          if (b?.destroyed) return;
          fireBullet(sprite.x, sprite.y, Math.cos(angleToPlayer) * speed * 1.2, Math.sin(angleToPlayer) * speed * 1.2);
        });

        if (phase >= 4) {
          for (let i = -1; i <= 1; i++) {
            const a = angleToPlayer + i * 0.3;
            fireBullet(sprite.x, sprite.y, Math.cos(a) * speed * 0.9, Math.sin(a) * speed * 0.9);
          }
        }
      }
    }

    function fireBullet(x: number, y: number, vx: number, vy: number) {
      const bullet = scene.physics.add.image(x, y, 'laser_enemy') as Phaser.Physics.Arcade.Image;
      bullet.setDepth(depths.bullet).setScale(1.2);
      (bullet.body as Phaser.Physics.Arcade.Body).setAllowGravity(false).setSize(8, 24, true);
      bullet.setVelocity(vx, vy);
      bullet.setRotation(Math.atan2(vy, vx) - Math.PI / 2);
      enemyProjectiles.add(bullet);
    }

    function takeDamage(b: BossState, amount: number) {
      if (b.destroyed) return false;
      b.hp = Math.max(0, b.hp - amount);
      drawHpBar(b);

      b.sprite.setTint(0xff6666);
      scene.time.delayedCall(80, () => { if (b.sprite.active) b.sprite.clearTint(); });

      host.emit('boss:hit', 'mothership', b.hp, b.maxHp);

      const newPhase = Math.min(b.maxPhases, Math.floor((1 - b.hp / b.maxHp) * b.maxPhases) + 1);
      if (newPhase > b.phase) {
        b.phase = newPhase;
        if (b.phase === b.maxPhases && !b.weakPointActive) {
          activateWeakPoint(b);
        }
      }

      if (b.hp <= 0) {
        defeatBoss(b);
        return true;
      }
      return false;
    }

    function activateWeakPoint(b: BossState) {
      b.weakPointActive = true;
      const wp = scene.add.image(b.sprite.x, b.sprite.y + 40, 'laser_hit') as Phaser.GameObjects.Image;
      wp.setScale(1.5).setDepth(depths.effect).setAlpha(0.9).setTint(0xff00ff);
      scene.tweens.add({ targets: wp, alpha: 0.4, yoyo: true, repeat: -1, duration: 400 });
      b.weakPoint = wp;
      host.emit('boss:weak', 'mothership');
    }

    function defeatBoss(b: BossState) {
      b.destroyed = true;
      bossDefeated = true;

      b.hpBarBg.destroy();
      b.hpBarFg.destroy();
      b.label.destroy();
      if (b.weakPoint) b.weakPoint.destroy();

      scene.tweens.add({
        targets: b.sprite,
        scale: 0.1,
        alpha: 0,
        angle: 720,
        duration: 800,
        ease: 'Quad.in',
        onComplete: () => { b.sprite.destroy(); }
      });

      for (let i = 0; i < 12; i++) {
        scene.time.delayedCall(i * 80, () => {
          const fx = scene.add.image(b.sprite.x + Phaser.Math.Between(-60, 60), b.sprite.y + Phaser.Math.Between(-40, 40), 'explosion')
            .setDepth(depths.effect).setScale(Phaser.Math.FloatBetween(0.6, 1.2));
          scene.tweens.add({ targets: fx, scale: 0, alpha: 0, duration: 400, onComplete: () => fx.destroy() });
        });
      }

      addScore(10000);
      host.emit('boss:defeated', 'mothership', 10000);
      host.emit('sector:clear');
    }

    function update(_time: number, _delta: number) {
      if (!boss || boss.destroyed) return;
      const b = boss;
      const now = scene.time.now;

      if (b.weakPoint) {
        b.weakPoint.setPosition(b.sprite.x, b.sprite.y + 40);
      }

      drawHpBar(b);

      if (b.entranceDone && now - b.lastShotAt > 1200) {
        b.lastShotAt = now;
        firePattern(b);
      }

      if (b.sprite.y > height + 100 || b.sprite.x < -100 || b.sprite.x > width + 100) {
        b.sprite.setVelocity(0, 0);
      }
    }

    const onWaveStart = (wave: number, total: number) => {
      if (!state.bossAddonActive) state.bossAddonActive = true;
      if (wave >= total && !bossSpawned) { createBoss(wave); }
    };
    const onEnemyKilled = (enemy: any, kind: string, _points: number) => {
      if (kind === 'boss' && boss && !boss.destroyed) { defeatBoss(boss); }
    };
    const onSectorClear = () => { if (boss && !boss.destroyed) defeatBoss(boss); };
    const onGameOver = () => {
      if (boss && !boss.destroyed) {
        boss.destroyed = true;
        boss.hpBarBg.destroy(); boss.hpBarFg.destroy(); boss.label.destroy();
        if (boss.weakPoint) boss.weakPoint.destroy();
        boss.sprite.destroy();
      }
    };

    host.on('wave:start', onWaveStart);
    host.on('enemy:killed', onEnemyKilled);
    host.on('sector:clear', onSectorClear);
    host.on('game:over', onGameOver);

    state.bossAddonActive = true;

    return {
      update,
      destroy(): void {
        host.off('wave:start', onWaveStart);
        host.off('enemy:killed', onEnemyKilled);
        host.off('sector:clear', onSectorClear);
        host.off('game:over', onGameOver);
        if (boss && !boss.destroyed) {
          boss.hpBarBg.destroy(); boss.hpBarFg.destroy(); boss.label.destroy();
          if (boss.weakPoint) boss.weakPoint.destroy();
          boss.sprite.destroy();
        }
        boss = null;
      },
      report(): Record<string, any> {
        return { bossSpawned, bossDefeated, bossHp: boss?.hp ?? 0, bossMaxHp: boss?.maxHp ?? 0, bossPhase: boss?.phase ?? 0 };
      },
      async selfTest(): Promise<{ ok: boolean; detail: string }> {
        if (!boss) { createBoss(999); }
        const b = boss!;
        b.entranceDone = true;
        b.hp = b.maxHp;
        b.destroyed = false;

        takeDamage(b, b.maxHp);

        if (bossDefeated) {
          return { ok: true, detail: 'boss spawned, damaged to 0, defeat event emitted' };
        }
        return { ok: false, detail: 'boss did not defeat properly' };
      }
    };
  }
};